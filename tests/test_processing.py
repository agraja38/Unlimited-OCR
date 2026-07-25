from pathlib import Path

import pytest

from unlimited_ocr_web.processing import archive_results, validate_upload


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


def test_archive_results_creates_zip(tmp_path: Path) -> None:
    result_dir = tmp_path / "results"
    result_dir.mkdir()
    (result_dir / "result.md").write_text("hello", encoding="utf-8")
    archive = archive_results(tmp_path, "My Document.pdf")
    assert archive.is_file()
    assert archive.name == "My_Document_results.zip"
