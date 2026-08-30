from enum import Enum


class ProcessingStatus(str, Enum):

    CREATED = "created"

    UPLOADED = "uploaded"

    NORMALIZING = "normalizing"

    NORMALIZED = "normalized"

    OCR_PROCESSING = "ocr_processing"

    OCR_COMPLETED = "ocr_completed"

    EXTRACTING = "extracting"

    EXTRACTED = "extracted"

    FAILED = "failed"