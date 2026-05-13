from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    # DingTalk
    dingtalk_app_key: str = ""
    dingtalk_app_secret: str = ""
    dingtalk_corp_id: str = ""
    dingtalk_token: str = ""
    dingtalk_encoding_aes_key: str = ""
    dingtalk_robot_code: str = ""

    # DeepSeek
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # App
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_debug: bool = True
    secret_key: str = "change-me"

    # Database
    database_url: str = "sqlite:///./data/faq_bot.db"

    # Retrieval
    retrieval_top_n: int = 3
    retrieval_threshold: float = 0.70
    embedding_model: str = "shibing624/text2vec-base-chinese"
    chroma_persist_dir: str = "./data/chroma"

    # Answer mode: retrieval | generation
    answer_mode: str = "retrieval"
    require_manual_review: bool = False

    # Session
    session_ttl_hours: int = 24

    model_config = dict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()
