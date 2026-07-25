# Unlimited OCR Web

A simple, cross-platform web interface for
[Baidu Unlimited-OCR](https://github.com/baidu/Unlimited-OCR). Upload an image
or PDF, run OCR locally, preview the Markdown result, and download every
generated artifact as a ZIP file.

## One-line install

### macOS

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/agraja38/Unlimited-OCR/main/scripts/install-macos.sh)"
```

### Windows

```powershell
powershell -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/agraja38/Unlimited-OCR/main/scripts/install-windows.ps1 | iex"
```

The installer prints the launch command when it finishes. On first OCR, the
app downloads the pinned model weights (about 6.7 GB) from Hugging Face.

## Launch

macOS:

```bash
~/Applications/Unlimited-OCR-Web/run-web.sh
```

Windows:

```powershell
& "$env:LOCALAPPDATA\Unlimited-OCR-Web\run-web.ps1"
```

Then open [http://localhost:7860](http://localhost:7860). Other devices on the
same network can use the address printed in the terminal.

To create a temporary public Gradio link:

```bash
python app.py --share
```

Only use public sharing for documents you are comfortable sending through a
publicly reachable endpoint. OCR computation still runs on the host machine.

## Manual installation

Requires Python 3.10–3.13 and Git:

```bash
git clone https://github.com/agraja38/Unlimited-OCR.git
cd Unlimited-OCR
python -m venv .venv
```

Activate the environment, then run:

```bash
python -m pip install -U pip
python -m pip install -e .
python app.py
```

## Supported systems

- macOS Apple Silicon: Apple Metal (`mps`) with CPU fallback
- Windows: NVIDIA CUDA when available; CPU fallback otherwise
- Linux: NVIDIA CUDA when available; CPU fallback otherwise

The model is large. A GPU or Apple Silicon Mac with at least 16 GB memory is
recommended. CPU inference is available as a compatibility fallback but can be
very slow.

## Configuration

Environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `UNLIMITED_OCR_MODEL_DIR` | user cache directory | Model storage location |
| `UNLIMITED_OCR_DEVICE` | `auto` | `auto`, `cuda`, `mps`, or `cpu` |
| `UNLIMITED_OCR_HOST` | `0.0.0.0` | Web server bind address |
| `UNLIMITED_OCR_PORT` | `7860` | Web server port |
| `UNLIMITED_OCR_MAX_FILE_MB` | `200` | Upload size limit |
| `UNLIMITED_OCR_MAX_PDF_PAGES` | `50` | PDF page limit |
| `OCR_USERNAME` / `OCR_PASSWORD` | unset | Optional web login |

## Development

```bash
python -m pip install -e ".[dev]"
pytest
```

The model weights are never committed to Git. The backend pins the model
revision and applies a small, idempotent device-compatibility patch to replace
upstream CUDA-only tensor moves with the selected runtime device.

## License

MIT. Unlimited-OCR model and upstream code remain subject to Baidu's license
and attribution.
