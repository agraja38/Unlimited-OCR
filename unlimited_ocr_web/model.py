from __future__ import annotations

import os
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

from .compat import patch_model_for_selected_device
from .config import MODEL_ID, MODEL_REVISION, Settings

ProgressCallback = Callable[[float, str], None]


class ModelManager:
    """Download and lazily load one model instance for the process."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model: Any = None
        self._tokenizer: Any = None
        self._device: Any = None
        self._lock = threading.Lock()

    @staticmethod
    def _report(progress: ProgressCallback | None, value: float, message: str) -> None:
        if progress is not None:
            progress(value, message)

    def _download(self, progress: ProgressCallback | None = None) -> Path:
        from huggingface_hub import snapshot_download

        self.settings.model_dir.mkdir(parents=True, exist_ok=True)
        weights_ready = any(self.settings.model_dir.glob("*.safetensors"))
        if weights_ready:
            message = "Checking cached model files"
        else:
            message = (
                "Downloading the 6.7 GB model (first run only). "
                "Interrupted downloads resume automatically."
            )
        self._report(progress, 0.08, message)

        last_error: Exception | None = None
        for attempt in range(2):
            try:
                snapshot_download(
                    repo_id=MODEL_ID,
                    revision=MODEL_REVISION,
                    local_dir=self.settings.model_dir,
                    ignore_patterns=["assets/*", "wheel/*", "Unlimited-OCR.pdf"],
                    max_workers=2,
                    etag_timeout=30,
                )
                last_error = None
                break
            except Exception as exc:
                last_error = exc
                if attempt == 0:
                    self._report(
                        progress,
                        0.1,
                        "The download was interrupted. Retrying from the saved partial file…",
                    )
        if last_error is not None:
            raise RuntimeError(
                "Model download failed after two attempts. Check the internet connection "
                "and run OCR again; the partial download has been preserved."
            ) from last_error

        self._report(progress, 0.14, "Model download verified")
        patch_model_for_selected_device(self.settings.model_dir)
        return self.settings.model_dir

    def _choose_device(self, torch: Any) -> Any:
        requested = self.settings.device
        if requested == "cuda":
            if not torch.cuda.is_available():
                raise RuntimeError("CUDA was requested but is not available")
            return torch.device("cuda")
        if requested == "mps":
            if not torch.backends.mps.is_available():
                raise RuntimeError("Apple MPS was requested but is not available")
            return torch.device("mps")
        if requested == "cpu":
            return torch.device("cpu")
        if torch.cuda.is_available():
            return torch.device("cuda")
        if torch.backends.mps.is_available():
            return torch.device("mps")
        return torch.device("cpu")

    def get(
        self,
        progress: ProgressCallback | None = None,
    ) -> tuple[Any, Any, Any]:
        if self._model is not None:
            return self._model, self._tokenizer, self._device

        with self._lock:
            if self._model is not None:
                return self._model, self._tokenizer, self._device

            import torch
            from transformers import AutoModel, AutoTokenizer

            model_dir = self._download(progress)
            device = self._choose_device(torch)
            dtype = torch.bfloat16

            self._report(progress, 0.17, "Loading tokenizer")
            tokenizer = AutoTokenizer.from_pretrained(
                model_dir,
                trust_remote_code=True,
                local_files_only=True,
            )
            self._report(progress, 0.2, "Loading model weights into memory")
            model = AutoModel.from_pretrained(
                model_dir,
                trust_remote_code=True,
                local_files_only=True,
                use_safetensors=True,
                dtype=dtype,
            )
            self._report(progress, 0.23, f"Preparing model on {device}")
            model = model.eval().to(device)

            self._model = model
            self._tokenizer = tokenizer
            self._device = device
            self._report(progress, 0.25, "Model ready")
            return model, tokenizer, device
