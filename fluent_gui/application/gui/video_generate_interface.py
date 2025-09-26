import os
import uuid
from datetime import datetime

from PyQt5.QtCore import Qt, QUrl, QThreadPool
from PyQt5.QtGui import QFont, QDesktopServices
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QLabel,
    QGroupBox, QLineEdit,
    QFileDialog, QProgressBar,
    QStackedLayout
)

from qfluentwidgets import (
    PrimaryPushButton, PushButton, ComboBox, LineEdit, TextEdit, Slider, SpinBox,
    InfoBar, InfoBarPosition,
    CardWidget, SwitchButton, BodyLabel, SubtitleLabel,
    ExpandGroupSettingCard, # 导入可折叠设置卡
    SettingCardGroup,        # 导入设置卡组
)

from app.models.schema import AudioVolumeDefaults, VideoAspect, VideoClipParams
from app.utils import utils
from fluent_gui.application.utils.threading_utils import Worker


class VideoNarrationInterface(QWidget):
    """视频解说界面 - 使用qfluentwidgets风格"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("VideoNarrationInterface")
        self.parent = parent
        # self.config = config # 假设这是你的全局配置
        self.current_task_id = None
        self.generated_video_files = []
        self.video_generation_worker = None # 保存当前的Worker实例，以便取消
        self.init_ui()
        self.load_config() # 加载配置

    def init_ui(self):
        """初始化UI界面"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # 标题
        title_label = SubtitleLabel("🎬 视频解说生成", self)
        title_label.setFont(QFont("Microsoft YaHei", 16, QFont.Bold))
        main_layout.addWidget(title_label)

        # 主分割器，左右布局
        main_splitter = QSplitter(Qt.Horizontal)
        main_splitter.setHandleWidth(5)
        main_splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #e0e0e0;
            }
        """)

        # 左侧：脚本和设置区域
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setSpacing(15)

        # 1. 解说脚本区域
        script_group = CardWidget()
        script_layout = QVBoxLayout(script_group)
        script_layout.setContentsMargins(15, 15, 15, 15)

        script_title = BodyLabel("📝 解说脚本", self)
        script_title.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        script_layout.addWidget(script_title)

        self.script_text_edit = TextEdit()
        self.script_text_edit.setPlaceholderText("请输入或粘贴你的解说脚本...")
        self.script_text_edit.setMaximumHeight(200) # 限制高度，后续可滚动
        script_layout.addWidget(self.script_text_edit)

        # 脚本操作按钮
        script_btn_layout = QHBoxLayout()
        self.load_script_btn = PushButton("📁 加载脚本", self)
        self.load_script_btn.clicked.connect(self.load_script)
        self.save_script_btn = PushButton("💾 保存脚本", self)
        self.save_script_btn.clicked.connect(self.save_script)
        script_btn_layout.addWidget(self.load_script_btn)
        script_btn_layout.addWidget(self.save_script_btn)
        script_btn_layout.addStretch()
        script_layout.addLayout(script_btn_layout)

        left_layout.addWidget(script_group)

        # 2. 可折叠设置卡区域
        settings_group = SettingCardGroup("⚙️ 配置选项", self)
        left_layout.addWidget(settings_group)

        # --- TTS设置卡 ---
        self.tts_setting_card = ExpandGroupSettingCard(
            icon=None, # 可以设置图标，如 FIF.MUSIC
            title="🔊 TTS 设置",
            content=None # 内容将通过 addWidget 添加
        )
        # TTS引擎选择
        engine_layout = QHBoxLayout()
        engine_layout.addWidget(QLabel("TTS 引擎:"))
        self.tts_engine_combo = ComboBox()
        self.tts_engine_combo.addItems(list(self.get_tts_engine_options().values()))
        self.tts_engine_combo.currentTextChanged.connect(self.on_tts_engine_changed)
        engine_layout.addWidget(self.tts_engine_combo)
        engine_layout.addStretch()
        self.tts_setting_card.add_widget(QWidget())
        self.tts_setting_card.widgetLayout().addLayout(engine_layout)

        # TTS设置详情区域 (使用堆叠布局切换不同引擎的设置)
        self.tts_setting_stack = QStackedLayout()
        self.create_tts_settings() # 创建各个引擎的设置界面
        self.tts_setting_card.add_widget(QWidget())
        self.tts_setting_card.widgetLayout().addLayout(self.tts_setting_stack)

        # 试听按钮
        self.preview_btn = PrimaryPushButton("🎵 试听", self)
        self.preview_btn.clicked.connect(self.preview_voice)
        preview_layout = QHBoxLayout()
        preview_layout.addStretch()
        preview_layout.addWidget(self.preview_btn)
        self.tts_setting_card.add_widget(QWidget())
        self.tts_setting_card.widgetLayout().addLayout(preview_layout)

        settings_group.addSettingCard(self.tts_setting_card)

        # --- 视频配置卡 ---
        self.video_setting_card = ExpandGroupSettingCard(
            icon=None, # FIF.VIDEO
            title="🎥 视频配置",
            content=None
        )
        # 视频比例
        aspect_layout = QHBoxLayout()
        aspect_layout.addWidget(QLabel("视频比例:"))
        self.video_aspect_combo = ComboBox()
        self.video_aspect_combo.addItems(["竖屏 (9:16)", "横屏 (16:9)"])
        aspect_layout.addWidget(self.video_aspect_combo)
        aspect_layout.addStretch()
        self.video_setting_card.add_widget(QWidget())
        self.video_setting_card.widgetLayout().addLayout(aspect_layout)

        # 视频画质
        quality_layout = QHBoxLayout()
        quality_layout.addWidget(QLabel("视频画质:"))
        self.video_quality_combo = ComboBox()
        self.video_quality_combo.addItems(["4K (2160p)", "2K (1440p)", "Full HD (1080p)", "HD (720p)", "SD (480p)"])
        self.video_quality_combo.setCurrentText("Full HD (1080p)")
        quality_layout.addWidget(self.video_quality_combo)
        quality_layout.addStretch()
        self.video_setting_card.add_widget(QWidget())
        self.video_setting_card.widgetLayout().addLayout(quality_layout)

        # 原声音量
        original_vol_layout = QHBoxLayout()
        original_vol_layout.addWidget(QLabel("原声音量:"))
        self.original_volume_slider = Slider(Qt.Horizontal)
        self.original_volume_slider.setRange(0, 100)
        self.original_volume_slider.setValue(int(AudioVolumeDefaults.ORIGINAL_VOLUME * 100)) # 默认值
        original_vol_layout.addWidget(self.original_volume_slider)
        self.original_volume_label = QLabel(f"{int(AudioVolumeDefaults.ORIGINAL_VOLUME * 100)}%")
        original_vol_layout.addWidget(self.original_volume_label)
        self.original_volume_slider.valueChanged.connect(
            lambda v: self.original_volume_label.setText(f"{v}%")
        )
        self.video_setting_card.add_widget(QWidget())
        self.video_setting_card.widgetLayout().addLayout(original_vol_layout)

        # 语音音量 (TTS)
        voice_vol_layout = QHBoxLayout()
        voice_vol_layout.addWidget(QLabel("语音音量:"))
        self.voice_volume_slider = Slider(Qt.Horizontal)
        self.voice_volume_slider.setRange(0, 100)
        self.voice_volume_slider.setValue(int(AudioVolumeDefaults.VOICE_VOLUME * 100)) # 默认值
        voice_vol_layout.addWidget(self.voice_volume_slider)
        self.voice_volume_label = QLabel(f"{int(AudioVolumeDefaults.VOICE_VOLUME * 100)}%")
        voice_vol_layout.addWidget(self.voice_volume_label)
        self.voice_volume_slider.valueChanged.connect(
            lambda v: self.voice_volume_label.setText(f"{v}%")
        )
        self.video_setting_card.add_widget(QWidget())
        self.video_setting_card.widgetLayout().addLayout(voice_vol_layout)

        # 背景音乐音量
        bgm_vol_layout = QHBoxLayout()
        bgm_vol_layout.addWidget(QLabel("BGM音量:"))
        self.bgm_volume_slider = Slider(Qt.Horizontal)
        self.bgm_volume_slider.setRange(0, 100)
        self.bgm_volume_slider.setValue(int(AudioVolumeDefaults.BGM_VOLUME * 100)) # 默认值
        bgm_vol_layout.addWidget(self.bgm_volume_slider)
        self.bgm_volume_label = QLabel(f"{int(AudioVolumeDefaults.BGM_VOLUME * 100)}%")
        bgm_vol_layout.addWidget(self.bgm_volume_label)
        self.bgm_volume_slider.valueChanged.connect(
            lambda v: self.bgm_volume_label.setText(f"{v}%")
        )
        self.video_setting_card.add_widget(QWidget())
        self.video_setting_card.widgetLayout().addLayout(bgm_vol_layout)

        settings_group.addSettingCard(self.video_setting_card)

        # --- 字幕配置卡 ---
        self.subtitle_setting_card = ExpandGroupSettingCard(
            icon=None, # FIF.FONT
            title="💬 字幕配置",
            content=None
        )
        # 字幕开关
        self.subtitle_enabled_switch = SwitchButton("启用字幕")
        self.subtitle_enabled_switch.setChecked(True)
        subtitle_switch_layout = QHBoxLayout()
        subtitle_switch_layout.addWidget(self.subtitle_enabled_switch)
        subtitle_switch_layout.addStretch()
        self.subtitle_setting_card.add_widget(QWidget())
        self.subtitle_setting_card.widgetLayout().addLayout(subtitle_switch_layout)

        # 字幕位置
        position_layout = QHBoxLayout()
        position_layout.addWidget(QLabel("字幕位置:"))
        self.subtitle_position_combo = ComboBox()
        self.subtitle_position_combo.addItems(["底部", "顶部", "居中"])
        self.subtitle_position_combo.setCurrentText("底部")
        position_layout.addWidget(self.subtitle_position_combo)
        position_layout.addStretch()
        self.subtitle_setting_card.add_widget(QWidget())
        self.subtitle_setting_card.widgetLayout().addLayout(position_layout)

        # 字体大小
        font_size_layout = QHBoxLayout()
        font_size_layout.addWidget(QLabel("字体大小:"))
        self.font_size_spinbox = SpinBox()
        self.font_size_spinbox.setRange(10, 100)
        self.font_size_spinbox.setValue(36)
        font_size_layout.addWidget(self.font_size_spinbox)
        font_size_layout.addStretch()
        self.subtitle_setting_card.add_widget(QWidget())
        self.subtitle_setting_card.widgetLayout().addLayout(font_size_layout)

        settings_group.addSettingCard(self.subtitle_setting_card)

        # 3. 生成按钮区域
        generate_group = CardWidget()
        generate_layout = QHBoxLayout(generate_group)
        generate_layout.setContentsMargins(15, 15, 15, 15)

        self.generate_btn = PrimaryPushButton("🎬 生成视频", self)
        self.generate_btn.clicked.connect(self.generate_video)
        generate_layout.addWidget(self.generate_btn)

        self.cancel_btn = PushButton("❌ 取消", self)
        self.cancel_btn.clicked.connect(self.cancel_generation)
        self.cancel_btn.setVisible(False) # 初始隐藏
        generate_layout.addWidget(self.cancel_btn)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        generate_layout.addWidget(self.progress_bar)

        left_layout.addWidget(generate_group)

        left_layout.addStretch() # 底部留白
        main_splitter.addWidget(left_widget)

        # 右侧：生成的视频/日志区域
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setSpacing(15)

        # 视频展示区域
        video_display_group = CardWidget()
        video_display_layout = QVBoxLayout(video_display_group)
        video_display_layout.setContentsMargins(15, 15, 15, 15)

        video_display_title = BodyLabel("🎬 生成的视频", self)
        video_display_title.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        video_display_layout.addWidget(video_display_title)

        # 这里可以是一个视频播放器组件，或者一个显示视频路径的标签
        # 暂时用一个TextEdit来模拟显示生成的视频列表或路径
        self.video_display_area = TextEdit()
        self.video_display_area.setPlaceholderText("生成的视频将显示在这里...")
        self.video_display_area.setReadOnly(True)
        video_display_layout.addWidget(self.video_display_area)

        # 播放按钮
        self.play_video_btn = PushButton("▶️ 播放视频", self)
        self.play_video_btn.setEnabled(False) # 初始禁用
        self.play_video_btn.clicked.connect(self.play_generated_video)
        video_display_layout.addWidget(self.play_video_btn)

        right_layout.addWidget(video_display_group)

        # 日志区域
        log_group = CardWidget()
        log_layout = QVBoxLayout(log_group)
        log_layout.setContentsMargins(15, 15, 15, 15)

        log_title = BodyLabel("📋 日志", self)
        log_title.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        log_layout.addWidget(log_title)

        self.log_text_edit = TextEdit()
        self.log_text_edit.setReadOnly(True)
        self.log_text_edit.setMaximumHeight(150)
        log_layout.addWidget(self.log_text_edit)

        right_layout.addWidget(log_group)

        main_splitter.addWidget(right_widget)

        # 设置分割器比例
        main_splitter.setSizes([int(self.width() * 0.6), int(self.width() * 0.4)])

        main_layout.addWidget(main_splitter)

    def get_tts_engine_options(self):
        """获取TTS引擎选项 - 对应你提供的webui代码"""
        return {
            "edge_tts": "Edge TTS",
            "azure_speech": "Azure Speech Services",
            "soulvoice": "SoulVoice",
            "tencent_tts": "腾讯云 TTS"
        }

    def get_tts_engine_descriptions(self):
        """获取TTS引擎详细描述 - 对应你提供的webui代码"""
        return {
            "edge_tts": {
                "title": "Edge TTS",
                "features": "完全免费，但服务稳定性一般，不支持语音克隆功能",
                "use_case": "测试和轻量级使用",
                "registration": None
            },
            "azure_speech": {
                "title": "Azure Speech Services",
                "features": "提供一定免费额度，超出后按量付费，需要绑定海外信用卡",
                "use_case": "企业级应用，需要稳定服务",
                "registration": "https://portal.azure.com/#view/Microsoft_Azure_ProjectOxford/CognitiveServicesHub/~/SpeechServices"
            },
            "soulvoice": {
                "title": "SoulVoice",
                "features": "提供免费额度，支持语音克隆，支持微信购买额度，无需信用卡，性价比极高",
                "use_case": "个人用户和中小企业，需要语音克隆功能",
                "registration": "  https://soulvoice.scsmtech.cn/  "
            },
            "tencent_tts": {
                "title": "腾讯云 TTS",
                "features": "提供免费额度，音质优秀，支持多种音色，国内访问速度快",
                "use_case": "个人和企业用户，需要稳定的中文语音合成",
                "registration": "https://console.cloud.tencent.com/tts  "
            }
        }

    def create_tts_settings(self):
        """为每个TTS引擎创建设置界面并添加到堆叠布局"""
        engines = self.get_tts_engine_options()
        descriptions = self.get_tts_engine_descriptions()

        for engine_key, engine_name in engines.items():
            settings_widget = QWidget()
            settings_layout = QVBoxLayout(settings_widget)
            settings_layout.setSpacing(10)

            # 显示引擎描述
            desc = descriptions.get(engine_key, {})
            if desc:
                desc_group = QGroupBox(f"{desc.get('title', engine_name)} 说明")
                desc_layout = QVBoxLayout(desc_group)
                desc_text = f"特点：{desc.get('features', '')}\n适用场景：{desc.get('use_case', '')}"
                if desc.get('registration'):
                    desc_text += f"\n注册地址：{desc['registration']}"
                desc_label = QLabel(desc_text)
                desc_label.setWordWrap(True)
                desc_layout.addWidget(desc_label)
                settings_layout.addWidget(desc_group)

            # 根据引擎类型创建具体设置
            if engine_key == "edge_tts":
                self.create_edge_tts_settings(settings_layout)
            elif engine_key == "azure_speech":
                self.create_azure_speech_settings(settings_layout)
            elif engine_key == "soulvoice":
                self.create_soulvoice_settings(settings_layout)
            elif engine_key == "tencent_tts":
                self.create_tencent_tts_settings(settings_layout)

            # 将设置界面添加到堆叠布局
            self.tts_setting_stack.addWidget(settings_widget)

    def create_edge_tts_settings(self, layout):
        """创建Edge TTS设置界面"""
        # 音色选择
        voice_layout = QHBoxLayout()
        voice_layout.addWidget(QLabel("音色:"))
        self.edge_voice_combo = ComboBox()
        # 这里应该从你的voice模块获取音色列表
        # all_voices = voice.get_all_azure_voices(filter_locals=["zh-CN", "en-US"])
        # edge_voices = [v for v in all_voices if "-V2" not in v]
        # self.edge_voice_combo.addItems(edge_voices)
        self.edge_voice_combo.addItems(["zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural", "en-US-AvaNeural"]) # 示例
        voice_layout.addWidget(self.edge_voice_combo)
        voice_layout.addStretch()
        layout.addLayout(voice_layout)

        # 语速
        rate_layout = QHBoxLayout()
        rate_layout.addWidget(QLabel("语速:"))
        self.edge_rate_slider = Slider(Qt.Horizontal)
        self.edge_rate_slider.setRange(50, 200) # 对应0.5-2.0
        self.edge_rate_slider.setValue(100) # 对应1.0
        rate_layout.addWidget(self.edge_rate_slider)
        self.edge_rate_label = QLabel("1.0x")
        rate_layout.addWidget(self.edge_rate_label)
        self.edge_rate_slider.valueChanged.connect(
            lambda v: self.edge_rate_label.setText(f"{v/100:.1f}x")
        )
        layout.addLayout(rate_layout)

        # 语调
        pitch_layout = QHBoxLayout()
        pitch_layout.addWidget(QLabel("语调:"))
        self.edge_pitch_slider = Slider(Qt.Horizontal)
        self.edge_pitch_slider.setRange(-50, 50)
        self.edge_pitch_slider.setValue(0)
        pitch_layout.addWidget(self.edge_pitch_slider)
        self.edge_pitch_label = QLabel("0%")
        pitch_layout.addWidget(self.edge_pitch_label)
        self.edge_pitch_slider.valueChanged.connect(
            lambda v: self.edge_pitch_label.setText(f"{v}%")
        )
        layout.addLayout(pitch_layout)

    def create_azure_speech_settings(self, layout):
        """创建Azure Speech Services设置界面"""
        # API Key
        api_key_layout = QHBoxLayout()
        api_key_layout.addWidget(QLabel("API Key:"))
        self.azure_api_key_edit = LineEdit()
        self.azure_api_key_edit.setEchoMode(QLineEdit.Password)
        api_key_layout.addWidget(self.azure_api_key_edit)
        layout.addLayout(api_key_layout)

        # 服务区域
        region_layout = QHBoxLayout()
        region_layout.addWidget(QLabel("服务区域:"))
        self.azure_region_edit = LineEdit()
        self.azure_region_edit.setPlaceholderText("例如：eastus")
        region_layout.addWidget(self.azure_region_edit)
        layout.addLayout(region_layout)

        # 音色名称
        voice_layout = QHBoxLayout()
        voice_layout.addWidget(QLabel("音色名称:"))
        self.azure_voice_edit = LineEdit()
        self.azure_voice_edit.setPlaceholderText("zh-CN-YunzeNeural")
        voice_layout.addWidget(self.azure_voice_edit)
        layout.addLayout(voice_layout)

        # 语速
        rate_layout = QHBoxLayout()
        rate_layout.addWidget(QLabel("语速:"))
        self.azure_rate_slider = Slider(Qt.Horizontal)
        self.azure_rate_slider.setRange(50, 200)
        self.azure_rate_slider.setValue(100)
        rate_layout.addWidget(self.azure_rate_slider)
        self.azure_rate_label = QLabel("1.0x")
        rate_layout.addWidget(self.azure_rate_label)
        self.azure_rate_slider.valueChanged.connect(
            lambda v: self.azure_rate_label.setText(f"{v/100:.1f}x")
        )
        layout.addLayout(rate_layout)

        # 语调
        pitch_layout = QHBoxLayout()
        pitch_layout.addWidget(QLabel("语调:"))
        self.azure_pitch_slider = Slider(Qt.Horizontal)
        self.azure_pitch_slider.setRange(-50, 50)
        self.azure_pitch_slider.setValue(0)
        pitch_layout.addWidget(self.azure_pitch_slider)
        self.azure_pitch_label = QLabel("0%")
        pitch_layout.addWidget(self.azure_pitch_label)
        self.azure_pitch_slider.valueChanged.connect(
            lambda v: self.azure_pitch_label.setText(f"{v}%")
        )
        layout.addLayout(pitch_layout)

    def create_soulvoice_settings(self, layout):
        """创建SoulVoice设置界面"""
        # API Key
        api_key_layout = QHBoxLayout()
        api_key_layout.addWidget(QLabel("API Key:"))
        self.soulvoice_api_key_edit = LineEdit()
        self.soulvoice_api_key_edit.setEchoMode(QLineEdit.Password)
        api_key_layout.addWidget(self.soulvoice_api_key_edit)
        layout.addLayout(api_key_layout)

        # 音色URI
        uri_layout = QHBoxLayout()
        uri_layout.addWidget(QLabel("音色URI:"))
        self.soulvoice_uri_edit = LineEdit()
        self.soulvoice_uri_edit.setPlaceholderText("speech:...")
        uri_layout.addWidget(self.soulvoice_uri_edit)
        layout.addLayout(uri_layout)

        # 模型
        model_layout = QHBoxLayout()
        model_layout.addWidget(QLabel("模型:"))
        self.soulvoice_model_combo = ComboBox()
        self.soulvoice_model_combo.addItems(["FunAudioLLM/CosyVoice2-0.5B"])
        model_layout.addWidget(self.soulvoice_model_combo)
        model_layout.addStretch()
        layout.addLayout(model_layout)

    def create_tencent_tts_settings(self, layout):
        """创建腾讯云TTS设置界面"""
        # Secret ID
        secret_id_layout = QHBoxLayout()
        secret_id_layout.addWidget(QLabel("Secret ID:"))
        self.tencent_secret_id_edit = LineEdit()
        secret_id_layout.addWidget(self.tencent_secret_id_edit)
        layout.addLayout(secret_id_layout)

        # Secret Key
        secret_key_layout = QHBoxLayout()
        secret_key_layout.addWidget(QLabel("Secret Key:"))
        self.tencent_secret_key_edit = LineEdit()
        self.tencent_secret_key_edit.setEchoMode(QLineEdit.Password)
        secret_key_layout.addWidget(self.tencent_secret_key_edit)
        layout.addLayout(secret_key_layout)

        # 地域
        region_layout = QHBoxLayout()
        region_layout.addWidget(QLabel("地域:"))
        self.tencent_region_combo = ComboBox()
        self.tencent_region_combo.addItems([
            "ap-beijing", "ap-shanghai", "ap-guangzhou",
            "ap-chengdu", "ap-nanjing", "ap-singapore", "ap-hongkong"
        ])
        region_layout.addWidget(self.tencent_region_combo)
        region_layout.addStretch()
        layout.addLayout(region_layout)

        # 音色
        voice_layout = QHBoxLayout()
        voice_layout.addWidget(QLabel("音色:"))
        self.tencent_voice_combo = ComboBox()
        # 示例音色
        voice_options = {
            "101001": "智瑜 - 女声（推荐）",
            "101002": "智聆 - 女声",
            "101003": "智美 - 女声",
            "101004": "智云 - 男声",
        }
        for k, v in voice_options.items():
            self.tencent_voice_combo.addItem(v, k)
        voice_layout.addWidget(self.tencent_voice_combo)
        voice_layout.addStretch()
        layout.addLayout(voice_layout)

        # 语速
        rate_layout = QHBoxLayout()
        rate_layout.addWidget(QLabel("语速:"))
        self.tencent_rate_slider = Slider(Qt.Horizontal)
        self.tencent_rate_slider.setRange(50, 200)
        self.tencent_rate_slider.setValue(100)
        rate_layout.addWidget(self.tencent_rate_slider)
        self.tencent_rate_label = QLabel("1.0x")
        rate_layout.addWidget(self.tencent_rate_label)
        self.tencent_rate_slider.valueChanged.connect(
            lambda v: self.tencent_rate_label.setText(f"{v/100:.1f}x")
        )
        layout.addLayout(rate_layout)

    def on_tts_engine_changed(self, engine_name):
        """TTS引擎选择变化时切换设置界面"""
        engine_key = [k for k, v in self.get_tts_engine_options().items() if v == engine_name][0]
        self.tts_setting_stack.setCurrentIndex(list(self.get_tts_engine_options().keys()).index(engine_key))

    def load_config(self):
        """从配置文件加载设置 - 你需要根据你的config结构实现"""
        # 示例：
        # self.tts_engine_combo.setCurrentText(self.config.ui.get("tts_engine", "edge_tts"))
        # self.edge_voice_combo.setCurrentText(self.config.ui.get("edge_voice_name", "zh-CN-XiaoxiaoNeural"))
        # self.edge_volume_slider.setValue(int(self.config.ui.get("edge_volume", 80)))
        # ... 其他设置
        pass

    def save_config(self):
        """保存设置到配置文件 - 你需要根据你的config结构实现"""
        # 示例：
        # self.config.ui["tts_engine"] = self.get_current_tts_engine_key()
        # self.config.ui["edge_voice_name"] = self.edge_voice_combo.currentText()
        # self.config.ui["edge_volume"] = self.edge_volume_slider.value()
        # ... 其他设置
        # self.config.save() # 假设你的config有save方法
        pass

    def load_script(self):
        """加载解说脚本文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "加载脚本", "", "Json Files (*.json);;All Files (*)"
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    self.script_text_edit.setPlainText(content)
                    self.append_log(f"已加载脚本: {file_path}")
            except Exception as e:
                self.show_error(f"加载脚本失败: {e}")

    def save_script(self):
        """保存解说脚本到文件"""
        content = self.script_text_edit.toPlainText()
        if not content.strip():
            self.show_warning("脚本内容为空，无法保存")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存脚本", "script.txt", "Text Files (*.txt);;All Files (*)"
        )
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.append_log(f"已保存脚本: {file_path}")
            except Exception as e:
                self.show_error(f"保存脚本失败: {e}")

    def preview_voice(self):
        """试听语音合成"""
        script = self.script_text_edit.toPlainText()
        if not script.strip():
            self.show_warning("请先输入解说脚本")
            return

        # 获取当前TTS设置
        engine_key = self.get_current_tts_engine_key()
        voice_params = self.get_current_voice_params()

        self.append_log(f"开始试听语音合成 (引擎: {engine_key})...")
        # 这里调用你的语音合成函数
        # 示例：
        temp_dir = utils.storage_dir("temp", create=True)
        audio_file = os.path.join(temp_dir, f"tmp-voice-{str(uuid.uuid4())}.mp3")
        from app.services import voice
        success = voice.tts(
            text=script,
            voice_name=voice_params['voice_name'],
            voice_rate=voice_params['voice_rate'],
            voice_pitch=voice_params['voice_pitch'],
            voice_file=audio_file,
            tts_engine=engine_key
        )
        if success and os.path.exists(audio_file):
            # 播放音频 (需要一个音频播放组件)
            self.append_log("试听成功")
            # os.remove(audio_file) # 播放后清理
        else:
            self.show_error("试听失败，请检查配置")
            self.append_log("试听失败")

        # 模拟操作
        self.append_log("试听功能待实现...")

    def get_current_tts_engine_key(self):
        """获取当前选中的TTS引擎键"""
        engine_name = self.tts_engine_combo.currentText()
        return [k for k, v in self.get_tts_engine_options().items() if v == engine_name][0]

    def get_current_voice_params(self):
        """获取当前的语音参数"""
        engine_key = self.get_current_tts_engine_key()
        params = {}

        if engine_key == "edge_tts":
            params = {
                "voice_name": self.edge_voice_combo.currentText(),
                "voice_rate": self.edge_rate_slider.value() / 100.0,
                "voice_pitch": 1.0 + (self.edge_pitch_slider.value() / 100.0)
            }
        elif engine_key == "azure_speech":
            params = {
                "voice_name": self.azure_voice_edit.text(),
                "voice_rate": self.azure_rate_slider.value() / 100.0,
                "voice_pitch": 1.0 + (self.azure_pitch_slider.value() / 100.0)
            }
        elif engine_key == "soulvoice":
            params = {
                "voice_name": f"soulvoice:{self.soulvoice_uri_edit.text()}",
                "voice_rate": 1.0,
                "voice_pitch": 1.0
            }
        elif engine_key == "tencent_tts":
            voice_id = self.tencent_voice_combo.currentData()
            params = {
                "voice_name": f"tencent:{voice_id}",
                "voice_rate": self.tencent_rate_slider.value() / 100.0,
                "voice_pitch": 1.0
            }

        return params

    def generate_video(self):
        """生成视频"""
        from app.services import task as tm
        script = self.script_text_edit.toPlainText()
        if not script.strip():
            self.show_warning("请先输入解说脚本")
            return

        # 检查必要配置
        # 假设你需要这些全局状态
        # if not st.session_state.get('video_clip_json_path'):
        #     self.show_error("脚本文件不能为空")
        #     return
        # if not st.session_state.get('video_origin_path'):
        #     self.show_error("视频文件不能为空")
        #     return

        # 获取所有参数并构建VideoClipParams对象
        script_params = self.get_script_params(script)
        video_params = self.get_video_params()
        audio_params = self.get_audio_params()
        subtitle_params = self.get_subtitle_params()

        # 合并所有参数
        all_params = {**script_params, **video_params, **audio_params, **subtitle_params}

        # 创建VideoClipParams对象
        try:
            params = VideoClipParams(**all_params)
        except Exception as e:
            self.show_error(f"参数构建失败: {e}")
            return

        # 生成一个新的task_id用于本次处理
        self.current_task_id = str(uuid.uuid4())
        self.append_log(f"开始生成视频 (任务ID: {self.current_task_id})...")

        # 创建Worker
        self.video_generation_worker = Worker(
            fn=tm.start_subclip_unified,
            task_id=self.current_task_id,
            params=params
        )

        # 连接Worker信号
        self.video_generation_worker.signals.finished.connect(self.on_generation_finished)
        self.video_generation_worker.signals.error.connect(self.on_generation_error)
        # 如果你的函数支持进度回调，也可以连接 progress 信号
        # self.video_generation_worker.signals.progress.connect(self.on_generation_progress)

        # 更新UI状态
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0) # 无限循环
        self.generate_btn.setEnabled(False)
        self.cancel_btn.setVisible(True)

        # 启动Worker
        QThreadPool.globalInstance().start(self.video_generation_worker)

    def cancel_generation(self):
        """取消视频生成 (如果Worker支持的话)"""
        # 注意：你的Worker类本身没有提供取消机制
        # 你可能需要在你的Worker类中添加一个标志位和检查逻辑
        # 或者在被调用的函数内部实现取消逻辑
        # 这里只是一个示例，实际效果取决于tm.start_subclip_unified是否可取消
        self.append_log("正在尝试取消视频生成...")
        # self.video_generation_worker.cancel() # 如果Worker有此方法
        # 或者设置一个标志位让主函数检查
        # self._cancellation_requested = True
        # 并在你的生成函数中检查这个标志位

        # 暂时只更新UI
        self.generate_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)
        self.progress_bar.setVisible(False)
        self.append_log("视频生成已取消。")

    def on_generation_finished(self, result):
        """视频生成完成回调"""
        # result 是 tm.start_subclip_unified 的返回值
        self.append_log("视频生成完成。")
        self.generated_video_files = result.get("videos", [])

        if self.generated_video_files:
            self.append_log(f"生成了 {len(self.generated_video_files)} 个视频文件。")
            for video_path in self.generated_video_files:
                self.video_display_area.append(f"• {video_path}")
            self.play_video_btn.setEnabled(True)
        else:
            self.append_log("警告：视频生成完成，但没有找到视频文件。")
            self.show_warning("视频生成完成，但没有找到视频文件。")

        # 更新UI状态
        self.progress_bar.setVisible(False)
        self.generate_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)

        # 清空Worker引用
        self.video_generation_worker = None

    def on_generation_error(self, error_message):
        """视频生成出错回调"""
        self.append_log(f"视频生成失败: {error_message}")
        self.show_error(f"视频生成失败: {error_message.splitlines()[0]}") # 显示第一行错误

        # 更新UI状态
        self.progress_bar.setVisible(False)
        self.generate_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)

        # 清空Worker引用
        self.video_generation_worker = None

    def get_script_params(self, script_text):
        """获取脚本参数 (模拟从脚本生成json路径等)"""
        # 这里需要根据你的实际逻辑来处理脚本文本
        # 例如，将其保存到临时文件，并返回路径
        # 或者直接解析成json结构
        # 为了简化，这里只返回一个空的json列表和一个模拟路径
        import json
        import tempfile
        # 创建临时json文件
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json', encoding='utf-8') as f:
            json.dump(json.loads(script_text)["items"], f, ensure_ascii=False, indent=2)
            temp_json_path = f.name

        return {
            "video_clip_json": [{"text": script_text}], # 假设解析后的结构
            "video_clip_json_path": temp_json_path,
            'video_origin_path': r'D:\work\NarratoAI\resource\videos\new.mp4',
            'video_name': '【AI賺錢教學】用DeepSeek日產100+條短片，0基礎快速上手！',
            "video_language": "zh-CN" # 可以根据UI选择
        }

    def get_video_params(self):
        """获取视频参数"""
        aspect_text = self.video_aspect_combo.currentText()
        aspect_value = VideoAspect.portrait.value if "竖屏" in aspect_text else VideoAspect.landscape.value

        quality_text = self.video_quality_combo.currentText()
        quality_value = quality_text.split('(')[1].split(')')[0] if '(' in quality_text else "1080p"

        return {
            "video_aspect": aspect_value,
            "video_quality": quality_value, # 注意：VideoClipParams中没有video_quality字段，这个值可能需要在其他地方使用
            "original_volume": self.original_volume_slider.value() / 100.0,
            "n_threads": 16 # 可以添加一个线程数设置
        }

    def get_audio_params(self):
        """获取音频参数"""
        engine_key = self.get_current_tts_engine_key()
        voice_params = self.get_current_voice_params()

        return {
            "voice_name": voice_params["voice_name"],
            "voice_volume": self.voice_volume_slider.value() / 100.0,
            "voice_rate": voice_params.get("voice_rate", 1.0),
            "voice_pitch": voice_params.get("voice_pitch", 1.0),
            "tts_engine": engine_key,
            "tts_volume": self.voice_volume_slider.value() / 100.0, # 可能是后处理音量
            "bgm_volume": self.bgm_volume_slider.value() / 100.0,
            "bgm_type": "random", # 可以添加BGM选择UI
            "bgm_file": "" # 如果选择了自定义BGM
        }

    def get_subtitle_params(self):
        """获取字幕参数"""
        position_map = {"底部": "bottom", "顶部": "top", "居中": "center"}
        position_value = position_map.get(self.subtitle_position_combo.currentText(), "bottom")

        return {
            'font_name': "simhei.ttf",
            "subtitle_enabled": self.subtitle_enabled_switch.isChecked(),
            "font_size": self.font_size_spinbox.value(),
            "subtitle_position": position_value,
            "custom_position": 70.0 # 如果position是custom，可以添加一个输入框
        }

    def play_generated_video(self):
        """播放生成的视频"""
        if not self.generated_video_files:
            self.show_warning("没有可播放的视频")
            return

        # 播放最后一个生成的视频
        video_path = self.generated_video_files[-1]
        if os.path.exists(video_path):
            # 使用系统默认播放器打开
            QDesktopServices.openUrl(QUrl.fromLocalFile(video_path))
        else:
            self.show_error(f"视频文件不存在: {video_path}")

    def append_log(self, message):
        """向日志区域添加消息"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text_edit.append(f"[{timestamp}] {message}")

    def show_info(self, message):
        """显示信息提示"""
        InfoBar.info(
            title='信息',
            content=message,
            orient=Qt.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=2000,
            parent=self
        )

    def show_warning(self, message):
        """显示警告提示"""
        InfoBar.warning(
            title='警告',
            content=message,
            orient=Qt.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=3000,
            parent=self
        )

    def show_error(self, message):
        """显示错误提示"""
        InfoBar.error(
            title='错误',
            content=message,
            orient=Qt.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=-1, # 持久显示
            parent=self
        )