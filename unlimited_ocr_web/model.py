from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
os.environ.setdefault("HF_XET_HIGH_PERFORMANCE", "1")

from .compat import patch_model_for_selected_device
from .config import MODEL_ID, MODEL_REVISION, Settings


class ModelManager:
    """Download and lazily load one model instance for the process."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model: Any = None
        self._tokenizer: Any = None
        self._device: Any = None
        self._lock = threading.Lock()

    def _download(self) -> Path:
        from huggingface_hub import snapshot_download

        self.settings.model_dir.mkdir(parents=True, exist_ok=True)
        snapshot_download(
            repo_id=MODEL_ID,
            revision=MODEL_REVISION,
            local_dir=self.settings.model_dir,
            ignore_patterns=["assets/*", "wheel/*", "Unlimited-OCR.pdf"],
        )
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

    def get(self) -> tuple[Any, Any, Any]:
        if self._model is not None:
            return self._model, self._tokenizer, self._device

        with self._lock:
            if self._model is not None:
                return self._model, self._tokenizer, self._device

            import torch
            from transformers import AutoModel, AutoTokenizer

            model_dir = self._download()
            device = self._choose_device(torch)
            dtype = torch.bfloat16

            tokenizer = AutoTokenizer.from_pretrained(
                model_dir,
                trust_remote_code=True,
                local_files_only=True,
            )
            model = AutoModel.from_pretrained(
                model_dir,
                trust_remote_code=True,
                local_files_only=True,
                use_safetensors=True,
                dtype=dtype,
            )
            model = model.eval().to(device)

            self._model = model
            self._tokenizer = tokenizer
            self._device = device
            return model, tokenizer, device
