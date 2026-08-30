from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # Application
    app_name: str = "Veda AI"
    app_version: str = "0.1.0"
    app_env: str = "development"
    debug: bool = True

    # API
    api_v1_prefix: str = "/api/v1"

    # CORS
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # Storage
    upload_dir: str = str(BASE_DIR / "storage" / "uploads")
    assessments_dir: str = str(BASE_DIR / "storage" / "assessments")

    # Tesseract OCR
    tesseract_cmd: str = (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )

    # NVIDIA API
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_vlm_model: str = (
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"
    )
    nvidia_llm_model: str = (
        "nvidia/nemotron-3-nano-30b-a3b"
    )

    # Processing
    max_concurrent_processing: int = 2
    page_render_dpi: int = 200
    ocr_min_confidence: int = 50

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()