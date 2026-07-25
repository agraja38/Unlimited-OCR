# Unlimited OCR Web

**Version 0.0.3**

A simple, cross-platform web interface for
[Baidu Unlimited-OCR](https://github.com/baidu/Unlimited-OCR). Upload an image
or PDF and run OCR locally. PDFs download as searchable PDFs with their
original visible pages preserved. Images download directly in their original
image format—never as ZIP files.

## One-line install

### macOS

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/agraja38/Unlimited-OCR/main/scripts/install-macos.sh)"
```

### Windows

```powershell
powershell -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/agraja38/Unlimited-OCR/main/scripts/install-windows.ps1 | iex"
```

On first OCR, the app downloads the pinned model weights (about 6.7 GB) from
Hugging Face. The download is resumable: if the connection is interrupted,
run OCR again and it continues from the saved partial file.

## Desktop app

The installer adds an **Unlimited OCR** app icon to your Desktop:

- **macOS:** `Unlimited OCR.app`
- **Windows:** `Unlimited OCR.lnk`

Double-click it to start the local OCR service and open the web app in your
default browser. Use **Quit service** in the web app to stop it. The quit
control only accepts requests from the same computer.

The installer also keeps `Unlimited-OCR.html` as a lightweight browser
launcher. The original platform scripts remain available inside the install
directory.

Terminal launch commands remain available:

```text
macOS:  ~/Applications/Unlimited-OCR-Web/run-web.command
Windows: %LOCALAPPDATA%\Unlimited-OCR-Web\run-web.cmd
```

Other devices on the same network can use the address printed in the terminal.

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

`python app.py` opens the default browser automatically. Use
`python app.py --no-browser` when running on a headless machine.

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
| `HF_HUB_DISABLE_XET` | `1` | Set to `0` to opt into Hugging Face Xet downloads |

## PDF-first processing

PDFs are inspected before the model loads. Pages that already have a usable
text layer remain untouched. Image-only pages are processed one at a time and
receive an invisible, searchable OCR text layer. This preserves the original
page images, page size, layout, and visible appearance while avoiding the
memory spikes caused by whole-document inference.

## Version 0.0.3

- Returns searchable PDF files for PDF uploads and same-format image files for
  image uploads—no ZIP downloads.
- Processes scanned PDFs page by page, skips pages that already contain text,
  and releases accelerator memory between pages.
- Keeps the model’s required 32K context but applies it to one PDF page at a
  time, preventing whole-document memory spikes and stalled generations.
- Uses the stable full-page mode for image files; the upstream crop mode was
  removed because it can enter long malformed-token loops.
- Fixes the upstream Apple MPS image-embedding scatter bug that silently
  produced empty OCR output on Apple Silicon.
- Adds native desktop icons on macOS and Windows.
- Adds a local-only **Quit service** button.

## Version 0.0.2

- Keeps progress inside the Run OCR button so it cannot cover result text.
- Uses a resumable, lower-concurrency model download with timeout and retry.
- Shows clear download, model-loading, and inference stages for long jobs.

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
