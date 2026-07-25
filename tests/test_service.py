from pathlib import Path

import fitz
from PIL import Image

from unlimited_ocr_web.config import Settings
from unlimited_ocr_web.service import OCRService


class FakeModel:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def infer(self, _tokenizer: object, **kwargs: object) -> None:
        assert kwargs["crop_mode"] is False
        self.calls.append(str(kwargs["image_file"]))
        output_dir = Path(str(kwargs["output_path"]))
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "result.md").write_text(
            "Recognized scanned page invoice 98765",
            encoding="utf-8",
        )
        with Image.open(Path(str(kwargs["image_file"]))) as image:
            image.convert("RGB").save(output_dir / "result_with_boxes.jpg")


class FakeModels:
    def __init__(self, model: FakeModel) -> None:
        self.model = model

    def get(self, _progress: object) -> tuple[FakeModel, object, str]:
        return self.model, object(), "cpu"


def _mixed_pdf(tmp_path: Path) -> Path:
    scan_path = tmp_path / "scan.png"
    Image.new("RGB", (300, 180), "white").save(scan_path)

    pdf_path = tmp_path / "mixed.pdf"
    document = fitz.open()
    text_page = document.new_page(width=300, height=180)
    text_page.insert_text(
        (20, 40),
        "This page already contains a complete searchable text layer.",
    )
    scan_page = document.new_page(width=300, height=180)
    scan_page.insert_image(scan_page.rect, filename=str(scan_path))
    document.save(pdf_path)
    document.close()
    return pdf_path


def test_pdf_service_ocr_is_page_by_page_and_returns_pdf(tmp_path: Path) -> None:
    model = FakeModel()
    service = OCRService(
        Settings(model_dir=tmp_path / "model", max_file_mb=10, max_pdf_pages=10)
    )
    service.models = FakeModels(model)  # type: ignore[assignment]
    progress_events: list[tuple[float, str]] = []

    status, markdown, output, previews = service.process(
        str(_mixed_pdf(tmp_path)),
        pdf_dpi=144,
        max_length=4096,
        progress=lambda value, desc: progress_events.append((value, desc)),
    )

    assert output is not None
    assert Path(output).suffix == ".pdf"
    assert not output.endswith(".zip")
    assert len(model.calls) == 1
    assert "1 of 2 page(s) OCR" in status
    assert "Recognized scanned page" in markdown
    assert len(previews) == 1

    document = fitz.open(output)
    try:
        assert "complete searchable text" in document[0].get_text()
        assert "invoice 98765" in document[1].get_text()
    finally:
        document.close()
