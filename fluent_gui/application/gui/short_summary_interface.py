"""
@author: mading
@license: (C) Copyright: LUCULENT Corporation Limited.
@contact: mading@luculent.net
@file: short_summary_interface.py
@time: 2025/9/23 14:44
@desc:
"""
import json
import os
import re
import traceback
from pathlib import Path
from PyQt5.QtCore import QThreadPool, Qt
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QFileDialog, QHBoxLayout, QApplication
from loguru import logger
from qfluentwidgets import ScrollArea, InfoBar, MessageBox, TextEdit, BodyLabel, TitleLabel, PushButton, FluentIcon, \
    CardWidget, Slider, CaptionLabel, ProgressBar

from fluent_gui.app.services.SDE.short_drama_explanation import generate_narration_script, analyze_subtitle
from fluent_gui.app.services.llm.migration_adapter import SubtitleAnalyzerAdapter
from fluent_gui.application.utils.threading_utils import Worker
from fluent_gui.config import Settings


class ShortDramaInterface(ScrollArea):
    """短剧解说生成界面 —— 使用现有 Worker"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setObjectName("shortDramaInterface")
        self.threadpool = QThreadPool()  # ✅ 初始化线程池

        # --- 根视图与外层垂直布局（保留标题在上方） ---
        self.view = QWidget(self)
        self.setWidget(self.view)
        self.setWidgetResizable(True)

        # 外层布局：垂直（标题 + 主体两栏）
        self.outerLayout = QVBoxLayout(self.view)
        self.outerLayout.setContentsMargins(28, 28, 28, 28)
        self.outerLayout.setSpacing(16)

        # 初始化占位 vbox（会被替换为左列/右列时指向不同 layout）
        self.vBoxLayout = QVBoxLayout()  # 临时占位，实际会在 setup_ui 中设置指向左/右列
        # 初始化数据
        self.video_path = ""
        self.subtitle_path = ""
        self.temperature = 0.7
        self.prompt_template = ""

        self.setup_ui()

    def setup_ui(self):
        # 标题（放在 outerLayout 顶部）
        self.titleLabel = TitleLabel("🎬 短剧解说生成器", self)
        self.titleLabel.setAlignment(Qt.AlignCenter)
        self.outerLayout.addWidget(self.titleLabel)

        # 主体：左右两栏 —— 左侧放输入卡片，右侧放进度与结果
        main_hbox = QHBoxLayout()
        main_hbox.setSpacing(20)
        # 左侧容器（操作区）
        left_widget = QWidget(self.view)
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)
        # 右侧容器（结果区）
        right_widget = QWidget(self.view)
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)

        # 将左右容器添加到主布局，设置权重（左1，右1.4，便于结果区更宽）
        main_hbox.addWidget(left_widget, 1)
        main_hbox.addWidget(right_widget, 2)  # 用 2 代替 1.4

        # 把主_hbox 添加到外层垂直布局
        self.outerLayout.addLayout(main_hbox)

        # -------------------------------------------------------
        # 关键技巧：复用现有 setup_* 方法（它们都使用 self.vBoxLayout）
        # 在调用这些方法前临时把 self.vBoxLayout 指向 left_layout / right_layout
        # 这样我们无需改动其他方法就能把控件放到左右两栏。
        # -------------------------------------------------------

        # 左列：视频、字幕、温度、提示词、生成按钮
        self.vBoxLayout = left_layout
        # 视频选择
        self.setup_video_card()
        # 字幕选择
        self.setup_subtitle_card()
        # 温度设置
        self.setup_temperature_card()
        # 提示词设置
        self.setup_prompt_card()

        # 生成按钮（放在左侧底部并居中）
        self.generateButton = PushButton("开始生成", self, FluentIcon.PLAY)
        self.generateButton.clicked.connect(self.on_generate_clicked)
        self.generateButton.setFixedHeight(46)
        self.generateButton.setMinimumWidth(160)
        left_layout.addWidget(self.generateButton, 0, Qt.AlignHCenter)

        # 左侧拉伸，保持按钮上方卡片靠上
        left_layout.addStretch(1)

        # 右列：进度和结果（progress + result）
        self.vBoxLayout = right_layout
        self.setup_progress_area()
        self.setup_result_area()

        # 恢复 self.vBoxLayout 指向（避免外部意外使用）
        self.vBoxLayout = left_layout

    def setup_video_card(self):
        card = CardWidget(self)
        layout = QHBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        self.videoLabel = BodyLabel("📁 视频文件：未选择", card)
        self.videoButton = PushButton("选择文件", card, FluentIcon.FOLDER)
        self.videoButton.clicked.connect(self.select_video)

        layout.addWidget(self.videoLabel, 1)
        layout.addWidget(self.videoButton, 0)
        self.vBoxLayout.addWidget(card)

    def setup_subtitle_card(self):
        card = CardWidget(self)
        layout = QHBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        self.subtitleLabel = BodyLabel("📁 字幕文件：未选择", card)
        self.subtitleButton = PushButton("选择文件", card, FluentIcon.DOCUMENT)
        self.subtitleButton.clicked.connect(self.select_subtitle)

        layout.addWidget(self.subtitleLabel, 1)
        layout.addWidget(self.subtitleButton, 0)
        self.vBoxLayout.addWidget(card)

    def setup_temperature_card(self):
        card = CardWidget(self)
        layout = QHBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        label = BodyLabel("🌡️ 生成温度：", card)
        self.tempSlider = Slider(Qt.Horizontal, card)
        self.tempSlider.setRange(1, 10)  # 0.1 ~ 1.0 映射为 1~10
        self.tempSlider.setValue(7)
        self.tempValueLabel = CaptionLabel("0.7", card)

        self.tempSlider.valueChanged.connect(self.on_temp_changed)

        layout.addWidget(label)
        layout.addWidget(self.tempSlider, 1)
        layout.addWidget(self.tempValueLabel, 0)
        self.vBoxLayout.addWidget(card)

    def setup_prompt_card(self):
        card = CardWidget(self)
        layout = QHBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        label = BodyLabel("📝 提示词模板：", card)
        self.promptButton = PushButton("编辑", card, FluentIcon.EDIT)
        self.promptButton.clicked.connect(self.edit_prompt)

        # 在提示词卡片中显示一行预览（若有提示词则显示前 40 字）
        self.promptPreview = CaptionLabel("", card)
        self.promptPreview.setFixedWidth(220)
        self.promptPreview.setWordWrap(False)
        self._update_prompt_preview()

        layout.addWidget(label, 0)
        layout.addWidget(self.promptPreview, 1)
        layout.addWidget(self.promptButton, 0)
        self.vBoxLayout.addWidget(card)

    def _update_prompt_preview(self):
        if getattr(self, "prompt_template", None):
            text = self.prompt_template.replace("\n", " ")
            self.promptPreview.setText(text[:40] + ("…" if len(text) > 40 else ""))
        else:
            self.promptPreview.setText("（未设置）")

    def setup_progress_area(self):
        self.progressCard = CardWidget(self)
        layout = QVBoxLayout(self.progressCard)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        self.progressBar = ProgressBar(self.progressCard)
        self.progressBar.setRange(0, 100)
        self.progressBar.setValue(0)
        self.progressBar.setVisible(False)

        self.statusLabel = CaptionLabel("等待生成...", self.progressCard)
        self.statusLabel.setAlignment(Qt.AlignCenter)

        layout.addWidget(self.progressBar)
        layout.addWidget(self.statusLabel)
        self.vBoxLayout.addWidget(self.progressCard)

    def setup_result_area(self):
        self.resultCard = CardWidget(self)
        layout = QVBoxLayout(self.resultCard)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        # 标题
        title = BodyLabel("📋 生成结果", self.resultCard)

        # 文本框
        self.resultEdit = TextEdit(self.resultCard)
        self.resultEdit.setReadOnly(True)
        self.resultEdit.setVisible(False)
        # 设置最小高度，避免初始过小
        self.resultEdit.setMinimumHeight(260)

        # 按钮区域
        btnLayout = QHBoxLayout()
        self.copyButton = PushButton("📋 复制", self.resultCard, FluentIcon.COPY)
        self.exportButton = PushButton("💾 导出 JSON", self.resultCard, FluentIcon.SAVE)
        self.copyButton.clicked.connect(self.copy_result)
        self.exportButton.clicked.connect(self.export_result)
        self.copyButton.setVisible(False)
        self.exportButton.setVisible(False)
        btnLayout.addStretch(1)
        btnLayout.addWidget(self.copyButton)
        btnLayout.addWidget(self.exportButton)

        # 顶部对齐标题
        layout.addWidget(title, alignment=Qt.AlignTop | Qt.AlignHCenter)

        # 结果框占满剩余空间
        layout.addWidget(self.resultEdit, stretch=10)

        # 按钮区域保持在底部
        layout.addLayout(btnLayout)

        self.vBoxLayout.addWidget(self.resultCard)

    def select_video(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择视频文件", "", "视频文件 (*.mp4 *.avi *.mov *.mkv)"
        )
        if path:
            self.video_path = path
            file_name = Path(path).name
            self.videoLabel.setText(self.elide_text(f"📁 视频文件：{file_name}", self.videoLabel))

    def select_subtitle(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择字幕文件", "", "字幕文件 (*.srt *.ass *.txt)"
        )
        if path:
            self.subtitle_path = path
            file_name = Path(path).name
            self.subtitleLabel.setText(self.elide_text(f"📁 字幕文件：{file_name}", self.subtitleLabel))

    def on_temp_changed(self, value):
        self.temperature = value / 10.0
        self.tempValueLabel.setText(f"{self.temperature:.1f}")

    def edit_prompt(self):
        w = MessageBox("编辑提示词模板", "使用 {transcript} 作为转写内容占位符", self)
        w.contentLabel.hide()

        textEdit = TextEdit(w)
        textEdit.setText(self.prompt_template)
        textEdit.setFixedHeight(200)
        textEdit.setFixedWidth(520)

        w.vBoxLayout.insertWidget(1, textEdit, 0, Qt.AlignCenter)
        w.yesButton.setText("保存")
        w.cancelButton.setText("取消")

        if w.exec():
            new_prompt = textEdit.toPlainText().strip()
            self.prompt_template = new_prompt
            self._update_prompt_preview()
            InfoBar.success("提示词已保存", "自定义提示词模板已更新", parent=self, duration=2000)

    def update_progress(self, value):
        """接收 Worker 发来的进度信号"""
        value, message = value
        if isinstance(value, (int, float)):
            self.progressBar.setValue(int(value))
        if isinstance(message, str):
            self.statusLabel.setText(message)

    def on_generate_finished(self, result):
        """接收最终结果"""
        self.generateButton.setEnabled(True)
        self.progressBar.setVisible(False)

        if isinstance(result, dict) and "items" in result:
            try:
                json_str = json.dumps(result, ensure_ascii=False, indent=2)
                self.resultEdit.setText(json_str)
                self.resultEdit.setVisible(True)
                self.copyButton.setVisible(True)
                self.exportButton.setVisible(True)
                InfoBar.success("🎉 生成成功", "解说脚本已生成", parent=self, duration=3000)
            except Exception as e:
                self.on_generate_error(str(e))
        else:
            self.on_generate_error("返回结果格式错误")

    def on_generate_error(self, error_msg):
        self.generateButton.setEnabled(True)
        self.progressBar.setVisible(False)
        InfoBar.error("❌ 生成失败", error_msg, parent=self, duration=5000)
        logger.error(f"生成失败: {error_msg}")

    def copy_result(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.resultEdit.toPlainText())
        InfoBar.success("📋 已复制", "结果已复制到剪贴板", parent=self, duration=2000)

    def export_result(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "导出 JSON 文件", "narration_script.json", "JSON 文件 (*.json)"
        )
        if path:
            try:
                text = self.resultEdit.toPlainText()
                data = json.loads(text)
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                InfoBar.success("💾 导出成功", f"文件已保存至：{Path(path).name}", parent=self, duration=3000)
            except Exception as e:
                InfoBar.error("❌ 导出失败", str(e), parent=self, duration=5000)

    def on_generate_clicked(self):
        """点击生成按钮 —— 改为调用内部核心函数"""
        if not self.video_path:
            InfoBar.error("错误", "请先选择视频文件", parent=self, duration=3000)
            return
        if not self.subtitle_path:
            InfoBar.error("错误", "请先选择字幕文件", parent=self, duration=3000)
            return

        video_theme = Path(self.video_path).stem

        class Params:
            def __init__(self, video_path):
                self.video_origin_path = video_path

        params = Params(self.video_path)

        worker = Worker(
            self.generate_script_core,
            params, self.subtitle_path, video_theme, self.temperature, use_progress_callback=True
        )

        worker.signals.progress.connect(self.update_progress)
        worker.signals.finished.connect(self.on_generate_finished)
        worker.signals.error.connect(self.on_generate_error)

        self.generateButton.setEnabled(False)
        self.progressBar.setVisible(True)
        self.progressBar.setValue(0)
        self.statusLabel.setText("准备中...")

        self.threadpool.start(worker)

    def generate_script_core(self, params, subtitle_path, video_theme, temperature, progress_callback=None):
        """
        核心生成逻辑 —— 不依赖 Streamlit，纯 Python 函数
        可在后台线程安全执行
        """

        def update_progress(progress: int, message: str = ""):
            if progress_callback:
                progress_callback((progress, message))  # ✅ 打包成一个 tuple

        try:
            update_progress(10, "开始生成...")

            if not params.video_origin_path:
                raise ValueError("视频文件路径为空")

            update_progress(30, "正在解析字幕...")

            if not os.path.exists(subtitle_path):
                raise FileNotFoundError("字幕文件不存在")

            # ✅ 从 Settings 读取配置
            cfg = Settings.get_instance()
            text_provider = cfg.text_llm_provider.value.lower()
            text_api_key = getattr(cfg, f"text_{text_provider}_api_key").value
            text_model = getattr(cfg, f"text_{text_provider}_model_name").value
            text_base_url = getattr(cfg, f"text_{text_provider}_base_url").value

            # 读取字幕内容
            with open(subtitle_path, 'r', encoding='utf-8') as f:
                subtitle_content = f.read()

            # 分析字幕
            try:
                logger.info("使用新的LLM服务架构进行字幕分析")
                analyzer = SubtitleAnalyzerAdapter(text_api_key, text_model, text_base_url, text_provider)
                analysis_result = analyzer.analyze_subtitle(subtitle_content)
            except Exception as e:
                logger.warning(f"使用新LLM服务失败，回退到旧实现: {str(e)}")
                analysis_result = analyze_subtitle(
                    subtitle_file_path=subtitle_path,
                    api_key=text_api_key,
                    model=text_model,
                    base_url=text_base_url,
                    save_result=True,
                    temperature=temperature,
                    provider=text_provider
                )

            if analysis_result.get("status") != "success":
                raise RuntimeError(f"字幕分析失败: {analysis_result.get('message', '未知错误')}")

            update_progress(60, "正在生成文案...")

            # 生成解说文案
            try:
                logger.info("使用新的LLM服务架构生成解说文案")
                narration_result = analyzer.generate_narration_script(
                    short_name=video_theme,
                    plot_analysis=analysis_result["analysis"],
                    subtitle_content=subtitle_content,
                    temperature=temperature
                )
            except Exception as e:
                logger.warning(f"使用新LLM服务失败，回退到旧实现: {str(e)}")
                narration_result = generate_narration_script(
                    short_name=video_theme,
                    plot_analysis=analysis_result["analysis"],
                    subtitle_content=subtitle_content,
                    api_key=text_api_key,
                    model=text_model,
                    base_url=text_base_url,
                    save_result=True,
                    temperature=temperature,
                    provider=text_provider
                )

            if narration_result.get("status") != "success":
                raise RuntimeError(f"文案生成失败: {narration_result.get('message', '未知错误')}")

            # 解析 JSON
            narration_script = narration_result["narration_script"]
            narration_dict = self.parse_and_fix_json(narration_script)

            if not narration_dict or 'items' not in narration_dict:
                raise ValueError("生成的解说文案格式错误，缺少 items 字段")

            update_progress(90, "整理输出...")

            # ✅ 返回最终结果（Worker 会发送给 on_generate_finished）
            return narration_dict

        except Exception as e:
            logger.error(f"生成过程中发生错误: {traceback.format_exc()}")
            raise  # 会被 Worker 捕获并发送到 on_generate_error

    def parse_and_fix_json(self, json_string):
        """你的 JSON 修复函数 —— 从原来代码复制过来"""
        if not json_string or not json_string.strip():
            logger.error("JSON字符串为空")
            return None

        json_string = json_string.strip()

        # 尝试直接解析
        try:
            return json.loads(json_string)
        except json.JSONDecodeError:
            pass

        # 修复双大括号
        try:
            fixed = json_string.replace('{{', '{').replace('}}', '}')
            return json.loads(fixed)
        except json.JSONDecodeError:
            pass

        # 提取 ```json 块
        try:
            match = re.search(r'```json\s*(.*?)\s*```', json_string, re.DOTALL)
            if match:
                return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

        # 提取 {...} 内容
        try:
            start = json_string.find('{')
            end = json_string.rfind('}')
            if start != -1 and end != -1 and end > start:
                content = json_string[start:end+1]
                return json.loads(content)
        except json.JSONDecodeError:
            pass

        # 综合修复
        try:
            fixed = json_string.replace('{{', '{').replace('}}', '}')
            start = fixed.find('{')
            end = fixed.rfind('}')
            if start != -1 and end != -1 and end > start:
                fixed = fixed[start:end+1]
            fixed = re.sub(r'[#/].*', '', fixed)  # 移除注释
            fixed = re.sub(r',\s*([}\]])', r'\1', fixed)  # 移除尾随逗号
            fixed = re.sub(r"'([^']*)':", r'"\1":', fixed)  # 修复单引号
            fixed = re.sub(r'(\w+)(\s*):', r'"\1"\2:', fixed)  # 修复无引号键
            return json.loads(fixed)
        except json.JSONDecodeError:
            pass

        # 最后回退方案
        logger.error(f"所有JSON解析方法都失败，原始内容: {json_string[:200]}...")
        return {
            "items": [
                {
                    "_id": 1,
                    "timestamp": "00:00:00,000-00:00:10,000",
                    "picture": "解析失败",
                    "narration": json_string[:100] + "..." if len(json_string) > 100 else json_string,
                    "OST": 0
                }
            ]
        }

    def elide_text(self, text, label):
        metrics = label.fontMetrics()
        return metrics.elidedText(text, Qt.ElideRight, label.width())
