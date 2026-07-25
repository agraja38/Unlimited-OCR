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


def test_macos_desktop_app_starts_installed_launcher() -> None:
    bundle = ROOT / "desktop" / "macos" / "Unlimited OCR.app" / "Contents"
    launcher = (bundle / "MacOS" / "Unlimited OCR").read_text(encoding="utf-8")
    plist = (bundle / "Info.plist").read_text(encoding="utf-8")
    installer = (ROOT / "scripts" / "install-macos.sh").read_text(encoding="utf-8")

    assert "run-web.command" in launcher
    assert "Unlimited-OCR" in plist
    assert "Unlimited-OCR.icns" in installer
    assert "Unlimited OCR.app" in installer


def test_windows_installer_creates_icon_shortcut() -> None:
    installer = (ROOT / "scripts" / "install-windows.ps1").read_text(encoding="utf-8")
    assert "Unlimited OCR.lnk" in installer
    assert "run-web.cmd" in installer
    assert "Unlimited-OCR.ico" in installer
