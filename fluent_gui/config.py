"""
@author: mading
@license: (C) Copyright: LUCULENT Corporation Limited.
@contact: mading@luculent.net
@file: config.py
@time: 2025/9/12 09:38
@desc: 
"""
from pathlib import Path
from qfluentwidgets import ConfigItem, QConfig, OptionsValidator, BoolValidator


class Settings(QConfig):
    """应用配置 —— 适配当前视频理解+文案生成项目"""
    _instance = None

    # ========== [app] section ==========
    project_version = ConfigItem("app", "project_version", "0.7.2")

    strict_model_validation = ConfigItem("app", "strict_model_validation", True, BoolValidator())

    llm_vision_timeout = ConfigItem("app", "llm_vision_timeout", 120)
    llm_text_timeout = ConfigItem("app", "llm_text_timeout", 180)
    llm_max_retries = ConfigItem("app", "llm_max_retries", 3)

    # 视觉模型提供商选择
    vision_llm_provider = ConfigItem(
        "app", "vision_llm_provider", "gemini",
        OptionsValidator(["gemini", "siliconflow", "qwenvl"])
    )
    vision_llm_provider.options = ["gemini", "siliconflow", "qwenvl"]

    # Gemini 视觉
    vision_gemini_api_key = ConfigItem("app", "vision_gemini_api_key", "")
    vision_gemini_model_name = ConfigItem("app", "vision_gemini_model_name", "gemini-2.0-flash-lite")

    # QwenVL 视觉
    vision_qwenvl_api_key = ConfigItem("app", "vision_qwenvl_api_key", "")
    vision_qwenvl_model_name = ConfigItem("app", "vision_qwenvl_model_name", "qwen2.5-vl-32b-instruct")
    vision_qwenvl_base_url = ConfigItem("app", "vision_qwenvl_base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1")

    # SiliconFlow 视觉
    vision_siliconflow_api_key = ConfigItem("app", "vision_siliconflow_api_key", "")
    vision_siliconflow_model_name = ConfigItem("app", "vision_siliconflow_model_name", "Qwen/Qwen2.5-VL-32B-Instruct")
    vision_siliconflow_base_url = ConfigItem("app", "vision_siliconflow_base_url", "https://api.siliconflow.cn/v1")

    # OpenAI 视觉（可选）
    vision_openai_api_key = ConfigItem("app", "vision_openai_api_key", "")
    vision_openai_model_name = ConfigItem("app", "vision_openai_model_name", "gpt-4.1-nano-2025-04-14")
    vision_openai_base_url = ConfigItem("app", "vision_openai_base_url", "https://api.openai.com/v1")

    # NarratoAPI（未发布，保留占位）
    narrato_api_key = ConfigItem("app", "narrato_api_key", "")
    narrato_api_url = ConfigItem("app", "narrato_api_url", "")
    narrato_model = ConfigItem("app", "narrato_model", "narra-1.0-2025-05-09")

    # 文本模型提供商选择
    text_llm_provider = ConfigItem(
        "app", "text_llm_provider", "gemini",
        OptionsValidator(["openai", "siliconflow", "deepseek", "gemini", "qwen", "moonshot"])
    )
    text_llm_provider.options = ["openai", "siliconflow", "deepseek", "gemini", "qwen", "moonshot"]

    # OpenAI 文本
    text_openai_api_key = ConfigItem("app", "text_openai_api_key", "")
    text_openai_base_url = ConfigItem("app", "text_openai_base_url", "https://api.openai.com/v1")
    text_openai_model_name = ConfigItem("app", "text_openai_model_name", "gpt-4.1-mini-2025-04-14")

    # SiliconFlow 文本
    text_siliconflow_api_key = ConfigItem("app", "text_siliconflow_api_key", "")
    text_siliconflow_base_url = ConfigItem("app", "text_siliconflow_base_url", "https://api.siliconflow.cn/v1")
    text_siliconflow_model_name = ConfigItem("app", "text_siliconflow_model_name", "deepseek-ai/DeepSeek-R1")

    # DeepSeek 文本
    text_deepseek_api_key = ConfigItem("app", "text_deepseek_api_key", "")
    text_deepseek_base_url = ConfigItem("app", "text_deepseek_base_url", "https://api.deepseek.com")
    text_deepseek_model_name = ConfigItem("app", "text_deepseek_model_name", "deepseek-chat")

    # Gemini 文本
    text_gemini_api_key = ConfigItem("app", "text_gemini_api_key", "")
    text_gemini_model_name = ConfigItem("app", "text_gemini_model_name", "gemini-2.0-flash")
    text_gemini_base_url = ConfigItem("app", "text_gemini_base_url", "https://generativelanguage.googleapis.com/v1beta")

    # Qwen 文本
    text_qwen_api_key = ConfigItem("app", "text_qwen_api_key", "")
    text_qwen_model_name = ConfigItem("app", "text_qwen_model_name", "qwen-plus-1127")
    text_qwen_base_url = ConfigItem("app", "text_qwen_base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1")

    # Moonshot 文本
    text_moonshot_api_key = ConfigItem("app", "text_moonshot_api_key", "")
    text_moonshot_base_url = ConfigItem("app", "text_moonshot_base_url", "https://api.moonshot.cn/v1")
    text_moonshot_model_name = ConfigItem("app", "text_moonshot_model_name", "moonshot-v1-8k")

    hide_config = ConfigItem("app", "hide_config", True, BoolValidator())

    # ========== [azure] section ==========
    speech_key = ConfigItem("azure", "speech_key", "")
    speech_region = ConfigItem("azure", "speech_region", "")

    # ========== [tencent] section ==========
    secret_id = ConfigItem("tencent", "secret_id", "")
    secret_key = ConfigItem("tencent", "secret_key", "")
    region = ConfigItem("tencent", "region", "ap-beijing")

    # ========== [soulvoice] section ==========
    api_key = ConfigItem("soulvoice", "api_key", "")
    voice_uri = ConfigItem("soulvoice", "voice_uri", "speech:mcg3fdnx:clzkyf4vy00e5qr6hywum4u84:bzznlkuhcjzpbosexitr")
    api_url = ConfigItem("soulvoice", "api_url", "https://tts.scsmtech.cn/tts")
    model = ConfigItem("soulvoice", "model", "FunAudioLLM/CosyVoice2-0.5B")

    # ========== [ui] section ==========
    tts_engine = ConfigItem(
        "ui", "tts_engine", "edge_tts",
        OptionsValidator(["edge_tts", "azure_speech", "soulvoice", "tencent_tts"])
    )
    tts_engine.options = ["edge_tts", "azure_speech", "soulvoice", "tencent_tts"]

    # Edge TTS
    edge_voice_name = ConfigItem("ui", "edge_voice_name", "zh-CN-XiaoyiNeural-Female")
    edge_volume = ConfigItem("ui", "edge_volume", 80)
    edge_rate = ConfigItem("ui", "edge_rate", 1.0)
    edge_pitch = ConfigItem("ui", "edge_pitch", 0)

    # Azure TTS
    azure_voice_name = ConfigItem("ui", "azure_voice_name", "zh-CN-XiaoyiNeural-Female")
    azure_volume = ConfigItem("ui", "azure_volume", 80)
    azure_rate = ConfigItem("ui", "azure_rate", 1.0)
    azure_pitch = ConfigItem("ui", "azure_pitch", 0)

    # ========== [proxy] section ==========
    http = ConfigItem("proxy", "http", "")
    https = ConfigItem("proxy", "https", "")
    enabled = ConfigItem("proxy", "enabled", False, BoolValidator())

    # ========== [frames] section ==========
    frame_interval_input = ConfigItem("frames", "frame_interval_input", 3)
    vision_batch_size = ConfigItem("frames", "vision_batch_size", 10)

    export_dir = ConfigItem("export", "directory", "output")

    # ========== 单例 + 持久化 ==========
    @classmethod
    def get_instance(cls):
        """获取配置实例（单例模式）"""
        if cls._instance is None:
            cls._instance = cls()
            CONFIG_FILE = str(Path.cwd() / "app.config")
            try:
                cls._instance.load(CONFIG_FILE)
            except Exception as e:
                # 首次运行或加载失败，保存默认配置
                cls._instance.save(CONFIG_FILE)
                print(f"✅ 已创建默认配置文件: {CONFIG_FILE}")
        return cls._instance

    @classmethod
    def save_config(cls):
        """保存配置到文件"""
        if cls._instance:
            CONFIG_FILE = str(Path.cwd() / "app.config")
            cls._instance.save(CONFIG_FILE)
            print(f"💾 配置已保存至: {CONFIG_FILE}")