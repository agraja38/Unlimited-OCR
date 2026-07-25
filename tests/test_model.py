import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from unlimited_ocr_web.config import Settings
from unlimited_ocr_web.model import ModelManager


def install_fake_hub(
    monkeypatch: pytest.MonkeyPatch,
    snapshot_download: Any,
) -> None:
    module = ModuleType("huggingface_hub")
    module.snapshot_download = snapshot_download
    monkeypatch.setitem(sys.modules, "huggingface_hub", module)


def test_download_uses_reliable_resumable_settings(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, Any]] = []
    updates: list[tuple[float, str]] = []

    def fake_download(**kwargs: Any) -> str:
        calls.append(kwargs)
        (tmp_path / "modeling_unlimitedocr.py").write_text(
            "input_ids.unsqueeze(0).cuda()",
            encoding="utf-8",
        )
        return str(tmp_path)

    install_fake_hub(monkeypatch, fake_download)
    manager = ModelManager(Settings(model_dir=tmp_path))

    result = manager._download(lambda value, message: updates.append((value, message)))

    assert result == tmp_path
    assert calls[0]["max_workers"] == 2
    assert calls[0]["etag_timeout"] == 30
    assert any("resume automatically" in message for _, message in updates)


def test_download_retries_once_and_preserves_actionable_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attempts = 0

    def failing_download(**_kwargs: Any) -> str:
        nonlocal attempts
        attempts += 1
        raise TimeoutError("network stopped")

    install_fake_hub(monkeypatch, failing_download)
    manager = ModelManager(Settings(model_dir=tmp_path))

    with pytest.raises(RuntimeError, match="partial download has been preserved"):
        manager._download()

    assert attempts == 2
