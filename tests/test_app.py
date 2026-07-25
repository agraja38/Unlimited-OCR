from pathlib import Path
from types import SimpleNamespace

import pytest

from unlimited_ocr_web.app import _request_is_local, quit_service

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


def test_quit_is_restricted_to_loopback(monkeypatch: pytest.MonkeyPatch) -> None:
    timers: list[object] = []

    class FakeTimer:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            timers.append(self)

        def start(self) -> None:
            return None

    monkeypatch.setattr("unlimited_ocr_web.app.threading.Timer", FakeTimer)
    local = _request("127.0.0.1", "127.0.0.1:7860")
    assert _request_is_local(local)
    assert "Stopping" in quit_service(local)
    assert len(timers) == 1

    remote = _request("192.168.1.25", "192.168.1.10:7860")
    assert not _request_is_local(remote)
    with pytest.raises(Exception, match="only available"):
        quit_service(remote)


def test_ui_has_direct_download_and_quit_button() -> None:
    source = (ROOT / "unlimited_ocr_web" / "app.py").read_text(encoding="utf-8")
    assert "Download OCR document" in source
    assert "Download results (.zip)" not in source
    assert '"Quit service"' in source
