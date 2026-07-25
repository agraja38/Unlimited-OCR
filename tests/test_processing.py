from pathlib import Path

import fitz
import pytest
from PIL import Image, ImageDraw

from unlimited_ocr_web.processing import (
    create_image_output,
    create_searchable_pdf,
    prepare_pdf_pages,
    validate_upload,
)


def test_validate_upload_accepts_supported_image(tmp_path: Path) -> None:
    image = tmp_path / "document.png"
    image.write_bytes(b"small")
    validate_upload(image, max_file_mb=1)


def test_validate_upload_rejects_unknown_extension(tmp_path: Path) -> None:
    executable = tmp_path / "document.exe"
    executable.write_bytes(b"small")
    with pytest.raises(ValueError, match="Unsupported file type"):
        validate_upload(executable, max_file_mb=1)


def test_validate_upload_rejects_oversized_file(tmp_path: Path) -> None:
    image = tmp_path / "document.png"
    image.write_bytes(b"x" * 1025)
    with pytest.raises(ValueError, match="larger"):
        validate_upload(image, max_file_mb=0)


def _make_scanned_pdf(tmp_path: Path) -> Path:
    image_path = tmp_path / "scan.png"
    image = Image.new("RGB", (640, 400), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 620, 380), outline="#ff7a18", width=8)
    draw.text((80, 170), "SCANNED INVOICE 12345", fill="black")
    image.save(image_path)

    pdf_path = tmp_path / "scan.pdf"
    document = fitz.open()
    page = document.new_page(width=640, height=400)
    page.insert_image(page.rect, filename=str(image_path))
    document.save(pdf_path)
    document.close()
    return pdf_path


def test_prepare_pdf_pages_renders_only_pages_without_text(tmp_path: Path) -> None:
    pdf_path = _make_scanned_pdf(tmp_path)
    pages = prepare_pdf_pages(pdf_path, tmp_path / "job", dpi=144, max_pages=10)
    assert len(pages) == 1
    assert pages[0].needs_ocr
    assert pages[0].image_path is not None
    assert pages[0].image_path.is_file()

    text_pdf = tmp_path / "text.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "This page already has a complete searchable text layer.")
    document.save(text_pdf)
    document.close()
    text_pages = prepare_pdf_pages(text_pdf, tmp_path / "text-job", dpi=144, max_pages=10)
    assert not text_pages[0].needs_ocr


def test_searchable_pdf_preserves_visible_page_and_adds_text(tmp_path: Path) -> None:
    source = _make_scanned_pdf(tmp_path)
    output = tmp_path / "searchable.pdf"
    create_searchable_pdf(source, output, {0: "# Invoice\n\nInvoice number 12345"})

    source_document = fitz.open(source)
    output_document = fitz.open(output)
    try:
        assert "Invoice number 12345" in output_document[0].get_text()
        source_pixels = source_document[0].get_pixmap(alpha=False).samples
        output_pixels = output_document[0].get_pixmap(alpha=False).samples
        assert source_pixels == output_pixels
    finally:
        source_document.close()
        output_document.close()


def test_png_output_is_direct_png_with_ocr_metadata(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    Image.new("RGB", (80, 40), "white").save(source)
    output = tmp_path / "source_ocr.png"
    create_image_output(source, output, annotated_image=None, ocr_markdown="Hello OCR")
    assert output.suffix == ".png"
    with Image.open(output) as image:
        assert image.info["OCR"] == "Hello OCR"
