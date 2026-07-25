from __future__ import annotations

import traceback
from pathlib import Path
from typing import Any

from .config import Settings
from .model import ModelManager
from .processing import archive_results, new_job_dir, pdf_to_images, validate_upload


class OCRService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.models = ModelManager(settings)

    def process(
        self,
        uploaded_file: str | None,
        image_mode: str,
        pdf_dpi: int,
        max_length: int,
        progress: Any,
    ) -> tuple[str, str, str | None, list[str]]:
        if not uploaded_file:
            raise ValueError("Upload an image or PDF before starting OCR.")

        source = Path(uploaded_file)
        validate_upload(source, self.settings.max_file_mb)
        job_dir = new_job_dir()
        result_dir = job_dir / "results"

        progress(0.05, desc="Preparing model")
        model, tokenizer, device = self.models.get(
            lambda value, message: progress(value, desc=message)
        )
        progress(0.28, desc=f"Running on {device}")

        try:
            if source.suffix.lower() == ".pdf":
                pages = pdf_to_images(
                    source,
                    job_dir,
                    int(pdf_dpi),
                    self.settings.max_pdf_pages,
                )
                progress(
                    0.35,
                    desc=f"Parsing {len(pages)} PDF page(s). This can take several minutes.",
                )
                output, _ = model.infer_multi(
                    tokenizer,
                    prompt="<image>Multi page parsing.",
                    image_files=pages,
                    output_path=str(result_dir),
                    image_size=1024,
                    max_length=int(max_length),
                    no_repeat_ngram_size=35,
                    ngram_window=1024,
                    save_results=True,
                )
            else:
                crop_mode = image_mode == "Detailed"
                progress(0.35, desc="Parsing image. This can take several minutes.")
                model.infer(
                    tokenizer,
                    prompt="<image>document parsing.",
                    image_file=str(source),
                    output_path=str(result_dir),
                    base_size=1024,
                    image_size=640 if crop_mode else 1024,
                    crop_mode=crop_mode,
                    max_length=int(max_length),
                    no_repeat_ngram_size=35,
                    ngram_window=128,
                    save_results=True,
                )
                result_file = result_dir / "result.md"
                output = result_file.read_text(encoding="utf-8") if result_file.exists() else ""

            progress(0.9, desc="Packaging results")
            result_file = result_dir / "result.md"
            if not result_file.exists():
                result_file.write_text(output, encoding="utf-8")
            archive = archive_results(job_dir, source.name)
            previews = sorted(
                str(path)
                for path in result_dir.glob("result_with_boxes*.jpg")
                if path.is_file()
            )
            progress(1.0, desc="Complete")
            status = f"✅ Complete · Device: `{device}` · Results are ready to download."
            return status, output or "_No text was returned._", str(archive), previews
        except Exception as exc:
            detail = "".join(traceback.format_exception_only(type(exc), exc)).strip()
            raise RuntimeError(f"OCR failed: {detail}") from exc
