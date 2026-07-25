from pathlib import Path

from unlimited_ocr_web import __version__


def test_package_versions_match() -> None:
    pyproject = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(
        encoding="utf-8"
    )

    assert __version__ == "0.0.2"
    assert 'version = "0.0.2"' in pyproject
