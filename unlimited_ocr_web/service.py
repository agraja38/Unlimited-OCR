from __future__ import annotations

import gc
import traceback
from pathlib import Path
from typing import Any

from .config import Settings
from .model import ModelManager
from .processing import (
    create_image_output,
    create_searchable_pdf,
    new_job_dir,
    prepare_pdf_pages,
    safe_stem,
    validate_upload,
)


class OCRService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.models = ModelManager(settings)

    def process(
        self,
        uploaded_file: str | None,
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

        try:
            if source.suffix.lower() == ".pdf":
                progress(0.05, desc="Inspecting PDF text layers")
                pages = prepare_pdf_pages(
                    source,
                    job_dir,
                    int(pdf_dpi),
                    self.settings.max_pdf_pages,
                )
                pages_requiring_ocr = [page for page in pages if page.needs_ocr]
                page_markdown: dict[int, str] = {
                    page.index: page.existing_text for page in pages if not page.needs_ocr
                }
                ocr_text_by_page: dict[int, str] = {}
                preview_paths: list[str] = []
                device: Any = "not needed"

                if pages_requiring_ocr:
                    progress(0.12, desc="Preparing OCR model")
                    model, tokenizer, device = self.models.get(
                        lambda value, message: progress(value, desc=message)
                    )
                    total = len(pages_requiring_ocr)
                    for position, page in enumerate(pages_requiring_ocr, start=1):
                        progress_value = 0.3 + (position - 1) / total * 0.58
                        progress(
                            progress_value,
                            desc=f"OCR page {page.index + 1} of {len(pages)}",
                        )
                        page_result_dir = result_dir / f"page_{page.index + 1:04d}"
                        page_result_dir.mkdir(parents=True, exist_ok=True)
                        self._infer_image(
                            model,
                            tokenizer,
                            page.image_path,
                            page_result_dir,
                            int(max_length),
                        )
                        markdown_path = page_result_dir / "result.md"
                        markdown = self._read_markdown(markdown_path)
                        if not markdown:
                            raise RuntimeError(
                                f"No text was detected on PDF page {page.index + 1}. "
                                "Try increasing PDF render quality or use a clearer scan."
                            )
                        page_markdown[page.index] = markdown
                        ocr_text_by_page[page.index] = markdown
                        preview_paths.extend(
                            str(path)
                            for path in sorted(page_result_dir.glob("result_with_boxes*.jpg"))
                            if path.is_file()
                        )
                        self._release_accelerator_cache(device)

                output = "\n\n".join(
                    f"## Page {index + 1}\n\n{text or '_No text was returned._'}"
                    for index, text in sorted(page_markdown.items())
                )
                progress(0.9, desc="Creating searchable PDF")
                output_file = result_dir / f"{safe_stem(source.name)}_searchable.pdf"
                create_searchable_pdf(source, output_file, ocr_text_by_page)
                processed = len(pages_requiring_ocr)
                status = (
                    f"✅ Complete · {processed} of {len(pages)} page(s) OCR’d · "
                    "Original PDF layout preserved."
                )
            else:
                progress(0.05, desc="Preparing OCR model")
                model, tokenizer, device = self.models.get(
                    lambda value, message: progress(value, desc=message)
                )
                progress(0.28, desc=f"Running on {device}")
                progress(0.35, desc="Parsing image. This can take several minutes.")
                self._infer_image(
                    model,
                    tokenizer,
                    source,
                    result_dir,
                    int(max_length),
                )
                result_file = result_dir / "result.md"
                output = self._read_markdown(result_file)
                if not output:
                    raise RuntimeError(
                        "No text was detected. Try a clearer image or higher-resolution scan."
                    )
                previews = sorted(result_dir.glob("result_with_boxes*.jpg"))
                annotated = previews[0] if previews else None
                output_file = result_dir / f"{safe_stem(source.name)}_ocr{source.suffix.lower()}"
                create_image_output(source, output_file, annotated, output)
                preview_paths = [str(path) for path in previews]
                status = f"✅ Complete · Device: `{device}` · OCR image is ready."

            result_file = result_dir / "result.md"
            if not result_file.exists():
                result_file.write_text(output, encoding="utf-8")
            progress(1.0, desc="Complete")
            return status, output or "_No text was returned._", str(output_file), preview_paths
        except Exception as exc:
            detail = "".join(traceback.format_exception_only(type(exc), exc)).strip()
            raise RuntimeError(f"OCR failed: {detail}") from exc

    @staticmethod
    def _release_accelerator_cache(device: Any) -> None:
        gc.collect()
        try:
            import torch

            device_type = getattr(device, "type", str(device))
            if device_type == "cuda":
                torch.cuda.empty_cache()
            elif device_type == "mps" and hasattr(torch, "mps"):
                torch.mps.empty_cache()
        except Exception:
            return

    @staticmethod
    def _read_markdown(path: Path) -> str:
        return path.read_text(encoding="utf-8").strip() if path.exists() else ""

    @staticmethod
    def _infer_image(
        model: Any,
        tokenizer: Any,
        image_path: Path,
        result_dir: Path,
        max_length: int,
    ) -> None:
        model.infer(
            tokenizer,
            prompt="<image>document parsing.",
            image_file=str(image_path),
            output_path=str(result_dir),
            base_size=1024,
            image_size=1024,
            crop_mode=False,
            max_length=max_length,
            no_repeat_ngram_size=35,
            ngram_window=128,
            save_results=True,
        )
