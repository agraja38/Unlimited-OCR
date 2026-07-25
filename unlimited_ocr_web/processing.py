from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

ALLOWED_EXTENSIONS = {
    ".bmp",
    ".jpeg",
    ".jpg",
    ".pdf",
    ".png",
    ".tif",
    ".tiff",
    ".webp",
}


def validate_upload(path: Path, max_file_mb: int) -> None:
    if not path.is_file():
        raise ValueError("Please upload an image or PDF.")
    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        formats = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise ValueError(f"Unsupported file type. Accepted formats: {formats}")
    maximum_bytes = max_file_mb * 1024 * 1024
    if path.stat().st_size > maximum_bytes:
        raise ValueError(f"File is larger than the {max_file_mb} MB limit.")


def pdf_to_images(pdf_path: Path, work_dir: Path, dpi: int, max_pages: int) -> list[str]:
    import fitz

    document = fitz.open(pdf_path)
    try:
        if document.page_count == 0:
            raise ValueError("The PDF contains no pages.")
        if document.page_count > max_pages:
            raise ValueError(
                f"The PDF has {document.page_count} pages; the configured limit is {max_pages}."
            )
        page_dir = work_dir / "pages"
        page_dir.mkdir(parents=True, exist_ok=True)
        matrix = fitz.Matrix(dpi / 72, dpi / 72)
        paths: list[str] = []
        for index, page in enumerate(document):
            page_path = page_dir / f"page_{index + 1:04d}.png"
            page.get_pixmap(matrix=matrix, alpha=False).save(page_path)
            paths.append(str(page_path))
        return paths
    finally:
        document.close()


def new_job_dir() -> Path:
    root = Path(tempfile.mkdtemp(prefix="unlimited_ocr_"))
    (root / "results").mkdir()
    return root


def archive_results(job_dir: Path, source_name: str) -> Path:
    safe_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in Path(source_name).stem)
    archive_base = job_dir / f"{safe_stem or 'ocr'}_results"
    archive_path = shutil.make_archive(
        str(archive_base),
        "zip",
        root_dir=job_dir / "results",
    )
    return Path(archive_path)
