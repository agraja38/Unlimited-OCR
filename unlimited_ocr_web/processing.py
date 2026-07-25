from __future__ import annotations

import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, PngImagePlugin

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

MINIMUM_TEXT_LAYER_CHARACTERS = 24


@dataclass(frozen=True)
class PDFPage:
    index: int
    existing_text: str
    image_path: Path | None

    @property
    def needs_ocr(self) -> bool:
        return self.image_path is not None


def validate_upload(path: Path, max_file_mb: int) -> None:
    if not path.is_file():
        raise ValueError("Please upload an image or PDF.")
    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        formats = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise ValueError(f"Unsupported file type. Accepted formats: {formats}")
    maximum_bytes = max_file_mb * 1024 * 1024
    if path.stat().st_size > maximum_bytes:
        raise ValueError(f"File is larger than the {max_file_mb} MB limit.")


def _has_usable_text_layer(text: str) -> bool:
    meaningful = sum(character.isalnum() for character in text)
    return meaningful >= MINIMUM_TEXT_LAYER_CHARACTERS


def prepare_pdf_pages(
    pdf_path: Path,
    work_dir: Path,
    dpi: int,
    max_pages: int,
) -> list[PDFPage]:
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
        pages: list[PDFPage] = []
        for index, page in enumerate(document):
            existing_text = page.get_text("text").strip()
            if _has_usable_text_layer(existing_text):
                pages.append(PDFPage(index=index, existing_text=existing_text, image_path=None))
                continue
            page_path = page_dir / f"page_{index + 1:04d}.png"
            page.get_pixmap(matrix=matrix, alpha=False).save(page_path)
            pages.append(PDFPage(index=index, existing_text="", image_path=page_path))
        return pages
    finally:
        document.close()


def pdf_to_images(pdf_path: Path, work_dir: Path, dpi: int, max_pages: int) -> list[str]:
    """Backward-compatible helper that renders only pages requiring OCR."""
    return [
        str(page.image_path)
        for page in prepare_pdf_pages(pdf_path, work_dir, dpi, max_pages)
        if page.image_path is not None
    ]


def new_job_dir() -> Path:
    root = Path(tempfile.mkdtemp(prefix="unlimited_ocr_"))
    (root / "results").mkdir()
    return root


def safe_stem(source_name: str) -> str:
    cleaned = "".join(
        character if character.isalnum() or character in "-_" else "_"
        for character in Path(source_name).stem
    )
    return cleaned or "ocr"


def markdown_to_plain_text(markdown: str) -> str:
    text = re.sub(r"!\[[^\]]*]\([^)]*\)", " ", markdown)
    text = re.sub(r"\[([^\]]+)]\([^)]*\)", r"\1", text)
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"^[ \t]*#{1,6}[ \t]+", "", text, flags=re.MULTILINE)
    text = re.sub(r"[*_`~>|]", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return "".join(
        character
        for character in text.strip()
        if character in "\n\t" or ord(character) >= 32
    )


def _font_for_text(text: str) -> str:
    if any(ord(character) > 255 for character in text):
        return "china-s"
    return "helv"


def create_searchable_pdf(
    source_pdf: Path,
    output_pdf: Path,
    ocr_text_by_page: dict[int, str],
) -> Path:
    import fitz

    document = fitz.open(source_pdf)
    try:
        for page_index, markdown in sorted(ocr_text_by_page.items()):
            plain_text = markdown_to_plain_text(markdown)
            if not plain_text:
                continue
            page = document[page_index]
            inset = max(1.0, min(page.rect.width, page.rect.height) * 0.005)
            text_box = fitz.Rect(
                page.rect.x0 + inset,
                page.rect.y0 + inset,
                page.rect.x1 - inset,
                page.rect.y1 - inset,
            )
            font_name = _font_for_text(plain_text)
            inserted = page.insert_textbox(
                text_box,
                plain_text,
                fontname=font_name,
                fontsize=1,
                lineheight=1,
                render_mode=3,
                overlay=True,
            )
            if inserted < 0:
                compact_text = re.sub(r"\s+", " ", plain_text)
                page.insert_textbox(
                    text_box,
                    compact_text,
                    fontname=font_name,
                    fontsize=0.5,
                    lineheight=1,
                    render_mode=3,
                    overlay=True,
                )
        output_pdf.parent.mkdir(parents=True, exist_ok=True)
        document.save(output_pdf, garbage=4, deflate=True)
        return output_pdf
    finally:
        document.close()


def create_image_output(
    source_image: Path,
    output_path: Path,
    annotated_image: Path | None,
    ocr_markdown: str,
) -> Path:
    selected = annotated_image if annotated_image and annotated_image.is_file() else source_image
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(selected) as image:
        suffix = output_path.suffix.lower()
        save_kwargs: dict[str, object] = {}
        if suffix == ".png":
            metadata = PngImagePlugin.PngInfo()
            metadata.add_text("OCR", markdown_to_plain_text(ocr_markdown))
            save_kwargs["pnginfo"] = metadata
        elif suffix in {".jpg", ".jpeg"}:
            image = image.convert("RGB")
            save_kwargs["quality"] = 95
        elif suffix == ".bmp":
            image = image.convert("RGB")
        image.save(output_path, **save_kwargs)
    return output_path
