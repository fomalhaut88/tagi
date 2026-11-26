import sys
from datetime import timedelta
from typing import Literal

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Basic
    log_level: Literal['DEBUG', 'INFO', 'WARNING', 'ERROR'] = Field(
        default='INFO', alias='LOG_LEVEL'
    )
    app_key: str = Field(..., alias='APP_KEY')

    # Telegram
    telegram_bot_token: str = Field(..., alias='TELEGRAM_BOT_TOKEN')
    telegram_concurrent_updates: int = Field(
        default=16, alias='TELEGRAM_CONCURRENT_UPDATES'
    )

    # Ollama
    ollama_root: str = Field(
        default='http://localhost:11434', alias='OLLAMA_ROOT'
    )
    ollama_key: str | None = Field(None, alias='OLLAMA_KEY')
    ollama_model: str = Field(..., alias='OLLAMA_MODEL')
    ollama_think: bool | None = Field(None, alias='OLLAMA_THINK')
    ollama_seed: int | None = Field(None, alias='OLLAMA_SEED')
    ollama_temperature: float = Field(default=0.0, alias='OLLAMA_TEMPERATURE')
    ollama_workers: int = Field(default=1, alias='OLLAMA_WORKERS')
    ollama_context_length: int = Field(
        default=16384, alias='OLLAMA_CONTEXT_LENGTH'
    )

    # External services
    searxng_root: str | None = Field(None, alias='SEARXNG_ROOT')
    web_fetch_timeout: float = 10.0
    web_search_timeout: float = 10.0
    llm_timeout: int = 60

    # Context compression
    compress_interval: timedelta = timedelta(days=1)
    compress_rate: float = 0.5
    tool_compress_max: int = 500

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        # case_sensitive=False,
    )

    @computed_field
    @property
    def db_path(self) -> str:
        if 'unittest' in sys.modules.values() or 'unittest' in sys.modules:
            return "./data/db-test.sqlite"
        return "./data/db.sqlite"


settings = Settings()


# Для обратной совместимости с остальным кодом проекта,
# где используются константы заглавными буквами:
# LOG_LEVEL = settings.log_level
# DB_PATH = settings.db_path
# APP_KEY = settings.app_key
# TELEGRAM_BOT_TOKEN = settings.telegram_bot_token
# TELEGRAM_CONCURRENT_UPDATES = settings.telegram_concurrent_updates
# OLLAMA_ROOT = settings.ollama_root
# OLLAMA_KEY = settings.ollama_key
# OLLAMA_MODEL = settings.ollama_model
# OLLAMA_THINK = settings.ollama_think
# OLLAMA_SEED = settings.ollama_seed
# OLLAMA_TEMPERATURE = settings.ollama_temperature
# OLLAMA_WORKERS = settings.ollama_workers
# OLLAMA_CONTEXT_LENGTH = settings.ollama_context_length
# SEARXNG_ROOT = settings.searxng_root
# WEB_FETCH_TIMEOUT = settings.web_fetch_timeout
# WEB_SEARCH_TIMEOUT = settings.web_search_timeout
# LLM_TIMEOUT = settings.llm_timeout
# COMPRESS_INTERVAL = settings.compress_interval
# COMPRESS_RATE = settings.compress_rate
# TOOL_COMPRESS_MAX = settings.tool_compress_max
