from unlimited_ocr_web.app import build_app
from unlimited_ocr_web.config import Settings


def test_ocr_progress_is_confined_to_run_button() -> None:
    app = build_app(Settings())
    dependency = next(
        item for item in app.config["dependencies"] if item.get("api_name") == "ocr"
    )

    assert dependency["show_progress"] == "minimal"
    assert dependency["show_progress_on"] == [dependency["targets"][0][0]]
