"""Unlimited OCR Web."""

import os

# Set Hub behavior before Gradio or Transformers can import huggingface_hub.
# The standard HTTP path is slower than aggressive Xet mode but is resumable
# and substantially more reliable on consumer networks and shared disks.
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "120")
os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "30")

__version__ = "0.0.3"
