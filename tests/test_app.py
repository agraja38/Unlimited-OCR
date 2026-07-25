from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ocr_progress_is_confined_to_run_button() -> None:
    source = (ROOT / "unlimited_ocr_web" / "app.py").read_text(encoding="utf-8")

    assert "gr.Progress(track_tqdm=False)" in source
    assert 'show_progress="minimal"' in source
    assert "show_progress_on=run_button" in source
