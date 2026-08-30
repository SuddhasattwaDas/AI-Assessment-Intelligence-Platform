from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):

    # =========================================================
    # APPLICATION
    # =========================================================

    APP_NAME: str = "Veda AI"
    APP_ENV: str = "development"
    DEBUG: bool = True

    API_V1_PREFIX: str = "/api/v1"

    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    MAX_UPLOAD_SIZE_MB: int = 50


    # =========================================================
    # STORAGE
    # =========================================================

    UPLOAD_DIR: str = "storage/uploads"
    ASSESSMENTS_DIR: str = "storage/assessments"
    PROCESSED_DIR: str = "storage/processed"


    # =========================================================
    # OCR
    # =========================================================

    TESSERACT_CMD: str | None = None

    OCR_MIN_CONFIDENCE: int = 50


    # =========================================================
    # PDF
    # =========================================================

    PAGE_RENDER_DPI: int = 200


# =========================================================
    # GROQ LLM (validation, grading) - WORKING
    # =========================================================

    GROQ_API_KEY: str | None = None
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    # =========================================================
    # NVIDIA NEMOTRON VLM (visual element detection)
    # =========================================================

    NVIDIA_API_KEY: str | None = None
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    NVIDIA_VLM_MODEL: str = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"


    # =========================================================
    # PROCESSING
    # =========================================================

    MAX_CONCURRENT_PROCESSING: int = 2

    # AI Validation settings
    AI_VALIDATION_ENABLED: bool = True
    AI_VALIDATION_SKIP_ON_RATE_LIMIT: bool = True
    AI_VALIDATION_MAX_RETRIES: int = 3
    AI_VALIDATION_TIMEOUT: int = 30


    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()