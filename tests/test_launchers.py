from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_html_launcher_targets_local_app() -> None:
    launcher = (ROOT / "Unlimited-OCR.html").read_text(encoding="utf-8")

    assert "http://127.0.0.1:7860/" in launcher
    assert "run-web.command" in launcher
    assert "run-web.cmd" in launcher


def test_platform_launchers_delegate_to_existing_scripts() -> None:
    macos = (ROOT / "run-web.command").read_text(encoding="utf-8")
    windows = (ROOT / "run-web.cmd").read_text(encoding="utf-8")

    assert "run-web.sh" in macos
    assert "run-web.ps1" in windows
