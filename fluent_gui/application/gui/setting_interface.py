"""
@author: mading
@license: (C) Copyright: LUCULENT Corporation Limited.
@contact: mading@luculent.net
@file: setting_interface.py
@time: 2025/9/11 14:31
@desc: 设置界面 —— 修复配置修改后界面不刷新的问题
"""
import os
from pathlib import Path

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QVBoxLayout, QWidget, QFileDialog
from qfluentwidgets import (
    ScrollArea, SettingCardGroup, PushSettingCard, SwitchSettingCard,
    LineEdit, FluentIcon, InfoBar, MessageBox, TextEdit,
    OptionsSettingCard
)

from fluent_gui.config import Settings


class SettingInterface(ScrollArea):
    """设置界面 —— 适配视频理解+文案生成项目"""
    configChanged = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent

        # ✅ 初始化配置实例
        self.cfg = Settings.get_instance()

        self.view = QWidget(self)
        self.setWidget(self.view)
        self.setWidgetResizable(True)
        self.setObjectName("settingInterface")

        self.vBoxLayout = QVBoxLayout(self.view)
        self.vBoxLayout.setContentsMargins(40, 40, 40, 40)
        self.vBoxLayout.setSpacing(20)

        # ========== 设置分组 ==========
        self.setup_vision_model_settings()   # 视觉模型设置
        self.setup_text_model_settings()     # 文本模型设置
        self.setup_tts_settings()            # TTS 设置
        self.setup_proxy_settings()          # 代理设置
        self.setup_frames_settings()         # 帧处理设置
        self.setup_export_settings()         # 导出设置

        self.vBoxLayout.addStretch(1)

    # ========== 视觉模型设置 ==========
    def setup_vision_model_settings(self):
        """视觉模型设置"""
        self.visionGroup = SettingCardGroup("🖼️ 视觉模型设置", self.view)

        # 模型提供商选择
        self.visionProviderCard = OptionsSettingCard(
            self.cfg.vision_llm_provider,
            FluentIcon.PHOTO,
            "视觉模型提供商",
            "选择用于视频理解的大模型提供商",
            texts=["gemini", "siliconflow", "qwenvl"],
            parent=self.visionGroup
        )
        self.visionProviderCard.optionChanged.connect(self.onVisionProviderChanged)

        self.visionGroup.addSettingCard(self.visionProviderCard)

        # ✅ 初始化固定卡片
        self.visionApiKeyCard = PushSettingCard(
            "修改", FluentIcon.TAG, "API 密钥", "未设置", parent=self.visionGroup
        )
        self.visionModelCard = PushSettingCard(
            "修改", FluentIcon.ROBOT, "模型名称", "未设置", parent=self.visionGroup
        )
        self.visionBaseUrlCard = PushSettingCard(
            "修改", FluentIcon.LINK, "API 地址", "未设置", parent=self.visionGroup
        )

        self.visionGroup.addSettingCard(self.visionApiKeyCard)
        self.visionGroup.addSettingCard(self.visionModelCard)
        self.visionGroup.addSettingCard(self.visionBaseUrlCard)

        self.vBoxLayout.addWidget(self.visionGroup)

        self.updateVisionCards()  # 初始化内容

    def onVisionProviderChanged(self):
        """视觉模型提供商切换时更新下方卡片"""
        self.updateVisionCards()
        self.configChanged.emit()

    def updateVisionCards(self):
        """更新视觉模型卡片内容"""
        provider = self.cfg.vision_llm_provider.value
        prefix = f"vision_{provider}"

        api_key_item = getattr(self.cfg, f"{prefix}_api_key")
        model_item = getattr(self.cfg, f"{prefix}_model_name")
        base_url_item = getattr(self.cfg, f"{prefix}_base_url", None)

        # 更新 API Key
        self.visionApiKeyCard.titleLabel.setText(f"{provider.upper()} API 密钥")
        current_key = api_key_item.value
        display_text = "****************" if current_key else "未设置"
        self.visionApiKeyCard.setContent(display_text)
        try:
            self.visionApiKeyCard.clicked.disconnect()
        except:
            pass  # 如果没有连接过，忽略
        self.visionApiKeyCard.clicked.connect(
            lambda checked=False,
                   p=provider,
                   item=api_key_item,
                   card=self.visionApiKeyCard:
            self.showLineEditDialog(
                f"{p.upper()} API 密钥",
                item.value,  # ✅ 每次点击都读最新值
                lambda x: self.cfg.set(item, x),
                card,
                is_secret=True
            )
        )

        # 更新 Model
        self.visionModelCard.titleLabel.setText(f"{provider.upper()} 模型名称")
        self.visionModelCard.setContent(model_item.value)
        try:
            self.visionModelCard.clicked.disconnect()
        except:
            pass  # 如果没有连接过，忽略
        # Model
        self.visionModelCard.clicked.connect(
            lambda checked=False,
                   p=provider,
                   item=model_item,
                   card=self.visionModelCard:
            self.showLineEditDialog(
                f"{p.upper()} 模型名称",
                item.value,
                lambda x: self.cfg.set(item, x),
                card,
                is_secret=False
            )
        )

        # 更新 Base URL
        if base_url_item:
            self.visionBaseUrlCard.titleLabel.setText(f"{provider.upper()} API 地址")
            self.visionBaseUrlCard.setContent(base_url_item.value)
            self.visionBaseUrlCard.show()
            try:
                self.visionBaseUrlCard.clicked.disconnect()
            except:
                pass

            self.visionBaseUrlCard.clicked.connect(
                lambda checked=False,
                       p=provider,
                       item=base_url_item,
                       card=self.visionBaseUrlCard:
                self.showLineEditDialog(
                    f"{p.upper()} API 地址",
                    item.value,
                    lambda x: self.cfg.set(item, x),
                    card,
                    is_secret=False
                )
            )
        else:
            self.visionBaseUrlCard.hide()

    # ========== 文本模型设置 ==========
    def setup_text_model_settings(self):
        """文本模型设置"""
        self.textGroup = SettingCardGroup("📝 文本模型设置", self.view)

        # 模型提供商选择
        self.textProviderCard = OptionsSettingCard(
            self.cfg.text_llm_provider,
            FluentIcon.DOCUMENT,
            "文本模型提供商",
            "选择用于生成文案的大模型提供商",
            texts=["openai", "siliconflow", "deepseek", "gemini", "qwen", "moonshot"],
            parent=self.textGroup
        )
        self.textProviderCard.optionChanged.connect(self.onTextProviderChanged)

        self.textGroup.addSettingCard(self.textProviderCard)

        # ✅ 初始化固定卡片（只创建一次！）
        self.textApiKeyCard = PushSettingCard(
            "修改", FluentIcon.TAG, "API 密钥", "未设置", parent=self.textGroup
        )
        self.textModelCard = PushSettingCard(
            "修改", FluentIcon.ROBOT, "模型名称", "未设置", parent=self.textGroup
        )
        self.textBaseUrlCard = PushSettingCard(
            "修改", FluentIcon.LINK, "API 地址", "未设置", parent=self.textGroup
        )

        # 先添加到界面
        self.textGroup.addSettingCard(self.textApiKeyCard)
        self.textGroup.addSettingCard(self.textModelCard)
        self.textGroup.addSettingCard(self.textBaseUrlCard)

        self.vBoxLayout.addWidget(self.textGroup)

        # 初始化内容
        self.updateTextCards()

    def onTextProviderChanged(self):
        """文本模型提供商切换时更新下方卡片"""
        self.updateTextCards()
        self.configChanged.emit()

    def updateTextCards(self):
        """根据当前文本模型提供商，更新卡片显示内容和绑定逻辑"""
        provider = self.cfg.text_llm_provider.value
        prefix = f"text_{provider}"

        # 获取配置项
        api_key_item = getattr(self.cfg, f"{prefix}_api_key")
        model_item = getattr(self.cfg, f"{prefix}_model_name")
        base_url_item = getattr(self.cfg, f"{prefix}_base_url", None)

        # 更新 API Key 卡片
        self.textApiKeyCard.titleLabel.setText(f"{provider.upper()} API 密钥")
        current_key = api_key_item.value
        display_text = "****************" if current_key else "未设置"
        self.textApiKeyCard.setContent(display_text)

        # 重新绑定点击事件（关键！）
        try:
            self.textApiKeyCard.clicked.disconnect()
        except:
            pass  # 如果没有连接过，忽略
        self.textApiKeyCard.clicked.connect(
            lambda checked=False,
                   p=provider,
                   item=api_key_item,
                   card=self.textApiKeyCard:
            self.showLineEditDialog(
                f"{p.upper()} API 密钥",
                item.value,  # ✅ 点击时才读取最新值！
                lambda x: self.cfg.set(item, x),
                card,
                is_secret=True
            )
        )

        # 更新 Model 卡片
        self.textModelCard.titleLabel.setText(f"{provider.upper()} 模型名称")
        self.textModelCard.setContent(model_item.value)
        try:
            self.textModelCard.clicked.disconnect()
        except:
            pass  # 如果没有连接过，忽略

        self.textModelCard.clicked.connect(
            lambda checked=False,
                   p=provider,
                   item=model_item,
                   card=self.textModelCard:
            self.showLineEditDialog(
                f"{p.upper()} 模型名称",
                item.value,  # ✅ 动态获取
                lambda x: self.cfg.set(item, x),
                card,
                is_secret=False
            )
        )

        # 更新 Base URL 卡片（如果存在）
        if base_url_item:
            self.textBaseUrlCard.titleLabel.setText(f"{provider.upper()} API 地址")
            self.textBaseUrlCard.setContent(base_url_item.value)
            self.textBaseUrlCard.show()  # 确保显示
            try:
                self.textBaseUrlCard.clicked.disconnect()
            except:
                pass  # 如果没有连接过，忽略
            self.textBaseUrlCard.clicked.connect(
                lambda checked=False,
                       p=provider,
                       item=base_url_item,
                       card=self.textBaseUrlCard:
                self.showLineEditDialog(
                    f"{p.upper()} API 地址",
                    item.value,  # ✅ 动态获取
                    lambda x: self.cfg.set(item, x),
                    card,
                    is_secret=False
                )
            )
        else:
            self.textBaseUrlCard.hide()  # 隐藏不需要的卡片

    # ========== TTS 设置 ==========
    def setup_tts_settings(self):
        """TTS 设置"""
        self.ttsGroup = SettingCardGroup("🔊 TTS 语音合成设置", self.view)

        # 引擎选择
        self.ttsEngineCard = OptionsSettingCard(
            self.cfg.tts_engine,
            FluentIcon.MICROPHONE,
            "TTS 引擎",
            "选择语音合成引擎",
            texts=["edge_tts", "azure_speech", "soulvoice", "tencent_tts"],
            parent=self.ttsGroup
        )

        # Azure 设置
        self.azureKeyCard = PushSettingCard(
            "修改",
            FluentIcon.TAG,
            "Azure Speech Key",
            "****************" if self.cfg.speech_key.value else "未设置",
            parent=self.ttsGroup
        )
        self.azureKeyCard.clicked.connect(
            lambda: self.showLineEditDialog(
                "Azure Speech Key",
                self.cfg.speech_key.value,
                lambda x: self.cfg.set(self.cfg.speech_key, x),
                self.azureKeyCard,
                is_secret=True
            )
        )

        self.ttsGroup.addSettingCard(self.ttsEngineCard)
        self.ttsGroup.addSettingCard(self.azureKeyCard)
        self.vBoxLayout.addWidget(self.ttsGroup)

    # ========== 代理设置 ==========
    def setup_proxy_settings(self):
        """代理设置"""
        self.proxyGroup = SettingCardGroup("🌐 代理设置", self.view)

        self.proxySwitchCard = SwitchSettingCard(
            FluentIcon.GLOBE,
            "启用代理",
            "需要科学上网时开启",
            self.cfg.enabled,
            parent=self.proxyGroup
        )

        self.httpCard = PushSettingCard(
            "修改",
            FluentIcon.LINK,
            "HTTP 代理",
            self.cfg.http.value or "未设置",
            parent=self.proxyGroup
        )
        self.httpCard.clicked.connect(
            lambda: self.showLineEditDialog(
                "HTTP 代理地址",
                self.cfg.http.value,
                lambda x: self.cfg.set(self.cfg.http, x),
                self.httpCard,
                is_secret=False
            )
        )

        self.httpsCard = PushSettingCard(
            "修改",
            FluentIcon.LINK,
            "HTTPS 代理",
            self.cfg.https.value or "未设置",
            parent=self.proxyGroup
        )
        self.httpsCard.clicked.connect(
            lambda: self.showLineEditDialog(
                "HTTPS 代理地址",
                self.cfg.https.value,
                lambda x: self.cfg.set(self.cfg.https, x),
                self.httpsCard,
                is_secret=False
            )
        )

        self.proxyGroup.addSettingCard(self.proxySwitchCard)
        self.proxyGroup.addSettingCard(self.httpCard)
        self.proxyGroup.addSettingCard(self.httpsCard)
        self.vBoxLayout.addWidget(self.proxyGroup)

    # ========== 帧处理设置 ==========
    def setup_frames_settings(self):
        """帧处理设置"""
        self.framesGroup = SettingCardGroup("🎞️ 帧处理设置", self.view)

        self.frameIntervalCard = PushSettingCard(
            "修改",
            FluentIcon.PHOTO,
            "关键帧间隔（秒）",
            str(self.cfg.frame_interval_input.value),
            parent=self.framesGroup
        )
        self.frameIntervalCard.clicked.connect(
            lambda: self.showLineEditDialog(
                "关键帧间隔（秒）",
                str(self.cfg.frame_interval_input.value),
                lambda x: self.cfg.set(self.cfg.frame_interval_input, int(x) if x.isdigit() else 3),
                self.frameIntervalCard,
                is_secret=False
            )
        )

        self.batchSizeCard = PushSettingCard(
            "修改",
            FluentIcon.INFO,
            "单次处理帧数",
            str(self.cfg.vision_batch_size.value),
            parent=self.framesGroup
        )
        self.batchSizeCard.clicked.connect(
            lambda: self.showLineEditDialog(
                "单次处理帧数",
                str(self.cfg.vision_batch_size.value),
                lambda x: self.cfg.set(self.cfg.vision_batch_size, int(x) if x.isdigit() else 10),
                self.batchSizeCard,
                is_secret=False
            )
        )

        self.framesGroup.addSettingCard(self.frameIntervalCard)
        self.framesGroup.addSettingCard(self.batchSizeCard)
        self.vBoxLayout.addWidget(self.framesGroup)

    # ========== 导出设置 ==========
    def setup_export_settings(self):
        """导出设置"""
        self.exportGroup = SettingCardGroup("📂 导出设置", self.view)

        self.exportDirCard = PushSettingCard(
            "修改",
            FluentIcon.FOLDER,
            "导出目录",
            self.cfg.export_dir.value,
            parent=self.exportGroup
        )
        self.exportDirCard.clicked.connect(self.onExportDirClicked)

        self.exportGroup.addSettingCard(self.exportDirCard)
        self.vBoxLayout.addWidget(self.exportGroup)

    # ========== 通用方法 ==========
    def onExportDirClicked(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "选择导出目录",
            self.cfg.export_dir.value
        )
        if folder:
            self.cfg.set(self.cfg.export_dir, folder)
            self.exportDirCard.setContent(folder)
            Path(folder).mkdir(parents=True, exist_ok=True)
            self.configChanged.emit()
            InfoBar.success("设置已保存", f"导出目录已更新为 {folder}", parent=self)

    def showLineEditDialog(self, title: str, current_value: str, callback, content_card=None, is_secret=False):
        """显示文本输入对话框（支持自动刷新卡片内容）"""
        w = MessageBox(title, "", self)
        w.contentLabel.hide()

        lineEdit = LineEdit(w)
        lineEdit.setText(current_value)
        lineEdit.setFixedWidth(300)

        w.vBoxLayout.insertWidget(1, lineEdit, 0, Qt.AlignCenter)
        w.yesButton.setText("保存")
        w.cancelButton.setText("取消")

        if w.exec():
            new_value = lineEdit.text().strip()
            if new_value:
                callback(new_value)
                # ✅ 关键：刷新卡片显示内容
                if content_card:
                    if is_secret:
                        display_text = "****************" if new_value else "未设置"
                    else:
                        display_text = new_value
                    content_card.setContent(display_text)
                InfoBar.success("设置已保存", f"{title} 已更新", parent=self)
            else:
                InfoBar.warning("输入无效", f"{title} 不能为空", parent=self)