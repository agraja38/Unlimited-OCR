from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

MODEL_ID = "baidu/Unlimited-OCR"
MODEL_REVISION = "27a5997fa0524f9adcf9e2f3d5e7d3f784434fa5"


def _default_model_dir() -> Path:
    configured = os.getenv("UNLIMITED_OCR_MODEL_DIR")
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".cache" / "unlimited-ocr" / "model"


@dataclass(frozen=True)
class Settings:
    model_dir: Path = _default_model_dir()
    device: str = os.getenv("UNLIMITED_OCR_DEVICE", "auto").lower()
    host: str = os.getenv("UNLIMITED_OCR_HOST", "0.0.0.0")
    port: int = int(os.getenv("UNLIMITED_OCR_PORT", "7860"))
    max_file_mb: int = int(os.getenv("UNLIMITED_OCR_MAX_FILE_MB", "200"))
    max_pdf_pages: int = int(os.getenv("UNLIMITED_OCR_MAX_PDF_PAGES", "50"))

    def validate(self) -> None:
        if self.device not in {"auto", "cuda", "mps", "cpu"}:
            raise ValueError("UNLIMITED_OCR_DEVICE must be auto, cuda, mps, or cpu")
        if not 1 <= self.port <= 65535:
            raise ValueError("UNLIMITED_OCR_PORT must be between 1 and 65535")
        if self.max_file_mb < 1:
            raise ValueError("UNLIMITED_OCR_MAX_FILE_MB must be positive")
        if self.max_pdf_pages < 1:
            raise ValueError("UNLIMITED_OCR_MAX_PDF_PAGES must be positive")
