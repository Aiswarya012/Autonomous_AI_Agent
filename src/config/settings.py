import os
from pathlib import Path

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class LLMConfig(BaseModel):
    base_url: str = "http://localhost:11434"
    model: str = "mistral"
    temperature: float = 0.3
    timeout: int = 120


class ServerConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000


class LoggingConfig(BaseModel):
    level: str = "INFO"
    log_dir: str = "logs"
    log_file: str = "app.log"
    analysis_log_file: str = "analysis.jsonl"


class Settings(BaseSettings):
    llm: LLMConfig = LLMConfig()
    server: ServerConfig = ServerConfig()
    logging: LoggingConfig = LoggingConfig()

    @classmethod
    def from_yaml(cls, path: Path | None = None) -> "Settings":
        config_path = path or PROJECT_ROOT / "configs" / "config.yaml"
        yaml_data: dict = {}
        if config_path.exists():
            yaml_data = yaml.safe_load(config_path.read_text()) or {}

        instance = cls(**yaml_data)

        if ollama_url := os.environ.get("OLLAMA_BASE_URL"):
            instance.llm.base_url = ollama_url
        if model := os.environ.get("LLM_MODEL"):
            instance.llm.model = model
        if log_level := os.environ.get("LOG_LEVEL"):
            instance.logging.level = log_level

        return instance


settings = Settings.from_yaml()
