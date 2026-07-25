from pathlib import Path
from types import SimpleNamespace

from unlimited_ocr_web.lifecycle import request_is_local, schedule_shutdown

ROOT = Path(__file__).resolve().parents[1]


def test_ocr_progress_is_confined_to_run_button() -> None:
    source = (ROOT / "unlimited_ocr_web" / "app.py").read_text(encoding="utf-8")

    assert "gr.Progress(track_tqdm=False)" in source
    assert 'show_progress="minimal"' in source
    assert "show_progress_on=run_button" in source


def _request(client_host: str, host_header: str) -> SimpleNamespace:
    return SimpleNamespace(
        request=SimpleNamespace(
            client=SimpleNamespace(host=client_host),
            headers={"host": host_header},
        )
    )


def test_quit_is_restricted_to_loopback() -> None:
    local = _request("127.0.0.1", "127.0.0.1:7860")
    assert request_is_local(local)

    remote = _request("192.168.1.25", "192.168.1.10:7860")
    assert not request_is_local(remote)


def test_shutdown_is_scheduled_without_blocking() -> None:
    calls: list[str] = []
    assert "Stopping" in schedule_shutdown(lambda: calls.append("stopped"))
    for _ in range(20):
        if calls:
            break
        import time

        time.sleep(0.05)
    assert calls == ["stopped"]


def test_ui_has_direct_download_and_quit_button() -> None:
    source = (ROOT / "unlimited_ocr_web" / "app.py").read_text(encoding="utf-8")
    assert "Download OCR document" in source
    assert "Download results (.zip)" not in source
    assert '"Quit service"' in source
