"""
@author: mading
@license: (C) Copyright: LUCULENT Corporation Limited.
@contact: mading@luculent.net
@file: main_window.py
@time: 2025/7/16 17:05
@desc: 
"""
from qfluentwidgets import FluentWindow, FluentIcon, InfoBar, NavigationItemPosition

from fluent_gui.application.gui.setting_interface import SettingInterface
from fluent_gui.application.gui.short_summary_interface import ShortDramaInterface
from fluent_gui.application.gui.video_generate_interface import VideoNarrationInterface
from fluent_gui.application.utils.utils import get_icon


class NarratoGUI(FluentWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Narrato AI")
        self.resize(1100, 750)
        self.settingInterface = SettingInterface(self)
        self.summary_drama = ShortDramaInterface(self)
        self.video_generate = VideoNarrationInterface(self)
        self.initNavigation()
        self.initWindow()

        # 连接设置更改信号
        # self.settingInterface.configChanged.connect(self.onConfigChanged)

    def initNavigation(self):
        # 添加转写界面
        self.addSubInterface(
            self.summary_drama,
            FluentIcon.MOVIE,
            "短剧提炼",
            position=NavigationItemPosition.TOP
        )
        self.addSubInterface(
            self.video_generate,
            FluentIcon.MOVIE,
            "视频生成",
            position=NavigationItemPosition.TOP
        )

        # 添加设置界面
        self.addSubInterface(
            self.settingInterface,
            FluentIcon.SETTING,
            "设置",
            position=NavigationItemPosition.BOTTOM
        )

        # 默认显示转写界面
        self.navigationInterface.setCurrentItem(self.summary_drama.objectName())

    def initWindow(self):
        desktop = self.screen().availableGeometry()
        w, h = desktop.width(), desktop.height()
        self.move(w//2 - self.width()//2, h//2 - self.height()//2)

    def onConfigChanged(self):
        InfoBar.info(
            "提示",
            "部分设置将在下次录音时生效",
            duration=2000,
            parent=self.transcriptionInterface
        )