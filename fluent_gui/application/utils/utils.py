"""
@author: mading
@license: (C) Copyright: LUCULENT Corporation Limited.
@contact: mading@luculent.net
@file: utils.py
@time: 2025/4/27 10:03
@desc: 
"""
import json
import os
import pickle
import re
import sys

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtWidgets import QWidget, QHBoxLayout, QDateTimeEdit
from loguru import logger


def parse_and_fix_json(json_string):
    """
    解析并修复JSON字符串

    Args:
        json_string: 待解析的JSON字符串

    Returns:
        dict: 解析后的字典，如果解析失败返回None
    """
    if not json_string or not json_string.strip():
        logger.error("JSON字符串为空")
        return None

    # 清理字符串
    json_string = json_string.strip()

    # 尝试直接解析
    try:
        return json.loads(json_string)
    except json.JSONDecodeError as e:
        logger.warning(f"直接JSON解析失败: {e}")

    # 尝试修复双大括号问题（LLM生成的常见问题）
    try:
        # 将双大括号替换为单大括号
        fixed_braces = json_string.replace('{{', '{').replace('}}', '}')
        logger.info("修复双大括号格式")
        return json.loads(fixed_braces)
    except json.JSONDecodeError:
        pass

    # 尝试提取JSON部分
    try:
        # 查找JSON代码块
        json_match = re.search(r'```json\s*(.*?)\s*```', json_string, re.DOTALL)
        if json_match:
            json_content = json_match.group(1).strip()
            logger.info("从代码块中提取JSON内容")
            return json.loads(json_content)
    except json.JSONDecodeError:
        pass

    # 尝试查找大括号包围的内容
    try:
        # 查找第一个 { 到最后一个 } 的内容
        start_idx = json_string.find('{')
        end_idx = json_string.rfind('}')
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            json_content = json_string[start_idx:end_idx+1]
            logger.info("提取大括号包围的JSON内容")
            return json.loads(json_content)
    except json.JSONDecodeError:
        pass

    # 尝试综合修复JSON格式问题
    try:
        fixed_json = json_string

        # 1. 修复双大括号问题
        fixed_json = fixed_json.replace('{{', '{').replace('}}', '}')

        # 2. 提取JSON内容（如果有其他文本包围）
        start_idx = fixed_json.find('{')
        end_idx = fixed_json.rfind('}')
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            fixed_json = fixed_json[start_idx:end_idx+1]

        # 3. 移除注释
        fixed_json = re.sub(r'#.*', '', fixed_json)
        fixed_json = re.sub(r'//.*', '', fixed_json)

        # 4. 移除多余的逗号
        fixed_json = re.sub(r',\s*}', '}', fixed_json)
        fixed_json = re.sub(r',\s*]', ']', fixed_json)

        # 5. 修复单引号
        fixed_json = re.sub(r"'([^']*)':", r'"\1":', fixed_json)

        # 6. 修复没有引号的属性名
        fixed_json = re.sub(r'(\w+)(\s*):', r'"\1"\2:', fixed_json)

        # 7. 修复重复的引号
        fixed_json = re.sub(r'""([^"]*?)""', r'"\1"', fixed_json)

        logger.info("尝试综合修复JSON格式问题后解析")
        return json.loads(fixed_json)
    except json.JSONDecodeError as e:
        logger.debug(f"综合修复失败: {e}")
        pass

    # 如果所有方法都失败，尝试创建一个基本的结构
    logger.error(f"所有JSON解析方法都失败，原始内容: {json_string[:200]}...")

    # 尝试从文本中提取关键信息创建基本结构
    try:
        # 这是一个简单的回退方案
        return {
            "items": [
                {
                    "_id": 1,
                    "timestamp": "00:00:00,000-00:00:10,000",
                    "picture": "解析失败，使用默认内容",
                    "narration": json_string[:100] + "..." if len(json_string) > 100 else json_string,
                    "OST": 0
                }
            ]
        }
    except Exception:
        return None


def sanitize_path(path):
    # 定义需要替换的非法字符模式（包括常见操作系统不允许的字符）
    illegal_chars = r'[\\/:*?"<>|]'  # 可根据需求扩展字符集
    # 规范化路径并拆分处理每个层级
    normalized = os.path.normpath(path)
    parts = []
    while True:
        head, tail = os.path.split(normalized)
        if tail:
            parts.append(tail)
            normalized = head
        else:
            if head:
                parts.append(head)
            break
    # 反转并清理每个路径部分
    parts.reverse()
    cleaned = [re.sub(illegal_chars, '_', p) for p in parts]
    # 重新组合路径
    return os.path.join(*cleaned) if cleaned else ''


def save_point_cache(data, filename='point_cache.pkl'):
    with open(filename, 'wb') as f:
        pickle.dump(data, f)


def load_point_cache(filename='point_cache.pkl'):
    try:
        with open(filename, 'rb') as f:
            return pickle.load(f)
    except FileNotFoundError:
        return {}


def error_catcher_decorator(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            import traceback
            logger.error(f"Error in {func.__name__}: {traceback.format_exc()}")

    return wrapper


def get_file_name(path: str):
    return ".".join(os.path.basename(path).split(".")[:-1])


# 日期控件设置
def styled_dt(dt_edit: QDateTimeEdit) -> QDateTimeEdit:
    dt_edit.setCalendarPopup(True)
    dt_edit.setDisplayFormat("yyyy-MM-dd HH:mm")
    dt_edit.setFont(QFont("Segoe UI", 10))
    dt_edit.setMinimumWidth(180)

    dt_edit.setStyleSheet("""
        QDateTimeEdit {
            padding: 6px 10px;
            border: 1px solid #ccc;
            border-radius: 8px;
            background-color: #f5f5f5;
        }
        QDateTimeEdit:hover {
            border-color: #888;
        }
        QDateTimeEdit:focus {
            border-color: #007ACC;
            background-color: #ffffff;
        }
        QToolButton {
            color: black;
            border-radius: 4px;
            padding: 2px 6px;
            background-color: transparent;
        }
        QToolButton:hover {
            background-color: #e0e0e0;
        }
        QToolButton:pressed {
            background-color: #c0c0c0;
        }
    """)

    calendar = dt_edit.calendarWidget()
    calendar.setAttribute(Qt.WA_Hover, True)  # 关键：启用 hover 事件
    calendar.setFixedSize(300, 250)
    calendar.setStyleSheet("""
        QCalendarWidget {
            border: 1px solid #aaa;
            border-radius: 10px;
            background-color: white;
        }
        QCalendarWidget QWidget {
            color: black;
            background-color: white;
            font-family: "Segoe UI";
            font-size: 10pt;
        }
        QCalendarWidget::day-button {
            padding: 6px;
            border-radius: 6px;
            font-size: 10pt;
        }
        QCalendarWidget::day-button:hover {
            background-color: #e0e0e0;
            color: #000;
            border: 1px solid #ccc;
        }
        QCalendarWidget::day-button:selected {
            background-color: #007ACC;
            color: white;
            font-weight: bold;
            border: 1px solid #005FA3;
        }
    """)

    return dt_edit


def resource_path(relative_path):
    """获取打包后资源文件的绝对路径"""
    if hasattr(sys, '_MEIPASS'):
        # 如果是打包后的环境
        base_path = sys._MEIPASS
    else:
        # 开发环境，直接使用当前路径
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)



def get_unique_name(base_name, existing_names):
    if base_name not in existing_names:
        return base_name
    i = 1
    while f"{base_name}_{i}" in existing_names:
        i += 1
    return f"{base_name}_{i}"


def get_icon(icon_name):
    icons = {}
    relative_path = "icons"
    for name in os.listdir(resource_path(relative_path)):
        if name.endswith(".png"):
            icons[name[:-4]] = os.path.join(resource_path(relative_path), name)

    return QIcon(icons.get(icon_name, "icons/icon_unknown.png"))


def get_button_style_sheet(bg_color=None):
    bg_color = bg_color if bg_color else "#e9ecef"
    return f"""
            QPushButton {{
                background-color: {bg_color};
                border: none;
                border-radius: 6px;
                color: #495057;
                font-size: 15px;
                padding: 10px 10px;
                margin: 0px;
            }}
            QPushButton:hover {{
                background-color: #adb5bd;
                color: white;
            }}
            QPushButton:pressed {{
                background-color: #868e96;
            }}
            QPushButton:focus {{
                outline: none;
                border: none;
            }}
        """


def seed_everything(seed: int = 1):
    import random
    import os
    import numpy as np
    random.seed(seed)
    os.environ['PYTHONHASHSEED'] = str(seed)
    np.random.seed(seed)


def wrap_widget(widget, stretch=True):
    container = QWidget()
    layout = QHBoxLayout(container)
    layout.addWidget(widget)
    layout.setAlignment(Qt.AlignCenter)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)
    if stretch:
        layout.addStretch()
    container.setLayout(layout)
    container.setAttribute(Qt.WA_TranslucentBackground)  # 启用透明背景支持
    container.setStyleSheet("background-color: transparent;")  # 关键：设置背景透明
    return container


def generate_uuid():
    # 生成一个随机 UUID
    new_uuid = __import__('uuid').uuid4()

    # 将 UUID 转换为字符串
    return str(new_uuid)


def get_subtitle_params():
    """获取字幕参数"""
    return {
        'subtitle_enabled': True,
        'font_name': '',
        'font_size': 60,
        'text_fore_color': '#FFFFFF',
        'subtitle_position': 'bottom',
        'custom_position': 70.0,
        'stroke_color': '#000000',
        'stroke_width': 1.5,
    }
