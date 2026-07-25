from __future__ import annotations

import argparse
import ipaddress
import os
import threading
from typing import Any

import gradio as gr

from .config import Settings
from .service import OCRService

CSS = """
.gradio-container { max-width: 1040px !important; margin: 0 auto !important; }
.hero { text-align: center; margin: 1.5rem 0 1rem; }
.hero h1 { font-size: 2.2rem; margin-bottom: .35rem; }
.hero p { color: var(--body-text-color-subdued); margin: 0; }
.run-button { min-height: 48px; }
.status-card { min-height: 42px; }
.footer-actions { align-items: center; }
.quit-button { max-width: 160px; }
"""


def _request_is_local(request: Any) -> bool:
    raw_request = getattr(request, "request", request)
    client = getattr(raw_request, "client", None)
    client_host = getattr(client, "host", None)
    if client_host is None and isinstance(client, tuple | list) and client:
        client_host = client[0]
    headers = getattr(raw_request, "headers", {})
    host_header = str(headers.get("host", "")).rsplit(":", 1)[0].strip("[]").lower()
    if host_header not in {"127.0.0.1", "localhost", "::1"}:
        return False
    try:
        return ipaddress.ip_address(str(client_host)).is_loopback
    except ValueError:
        return str(client_host).lower() == "localhost"


def _terminate_process() -> None:
    os._exit(0)


def quit_service(request: gr.Request) -> str:
    if not _request_is_local(request):
        raise gr.Error("Quit is only available from this computer.")
    threading.Timer(0.8, _terminate_process).start()
    return "🛑 Stopping Unlimited OCR. You can close this browser tab."


def build_app(settings: Settings) -> gr.Blocks:
    service = OCRService(settings)

    def run_ocr(
        uploaded_file: str | None,
        pdf_dpi: int,
        max_length: int,
        progress: gr.Progress = gr.Progress(track_tqdm=False),
    ) -> tuple[str, str, dict, dict]:
        try:
            status_text, markdown, output_file, preview_images = service.process(
                uploaded_file,
                pdf_dpi,
                max_length,
                progress,
            )
            return (
                status_text,
                markdown,
                gr.update(value=output_file, visible=True),
                gr.update(value=preview_images, visible=bool(preview_images)),
            )
        except Exception as exc:
            raise gr.Error(str(exc)) from exc

    with gr.Blocks(title="Unlimited OCR", css=CSS) as demo:
        gr.HTML(
            """
            <div class="hero">
              <h1>Unlimited OCR</h1>
              <p>Upload a document. Get a searchable PDF or OCR image.</p>
            </div>
            """
        )
        with gr.Row():
            with gr.Column(scale=5):
                upload = gr.File(
                    label="Document",
                    file_types=[
                        ".pdf",
                        ".png",
                        ".jpg",
                        ".jpeg",
                        ".webp",
                        ".bmp",
                        ".tif",
                        ".tiff",
                    ],
                    type="filepath",
                    height=210,
                )
                run_button = gr.Button(
                    "Run OCR",
                    variant="primary",
                    elem_classes=["run-button"],
                )
                with gr.Accordion("Options", open=False):
                    pdf_dpi = gr.Slider(
                        100,
                        300,
                        value=200,
                        step=25,
                        label="PDF render quality (DPI)",
                    )
                    max_length = gr.Slider(
                        16384,
                        32768,
                        value=32768,
                        step=1024,
                        label="Model context per page",
                        info="32K is recommended; PDFs are still processed one page at a time.",
                    )
            with gr.Column(scale=7):
                status = gr.Markdown(
                    "Upload an image or PDF to begin.",
                    elem_classes=["status-card"],
                )
                result = gr.Markdown(
                    label="OCR result",
                    value="_The extracted Markdown will appear here._",
                    height=300,
                )

        with gr.Row():
            download = gr.File(
                label="Download OCR document",
                interactive=False,
                visible=False,
            )
            previews = gr.Gallery(
                label="Detected layout",
                columns=2,
                height=280,
                preview=True,
                visible=False,
            )

        event = run_button.click(
            fn=run_ocr,
            inputs=[upload, pdf_dpi, max_length],
            outputs=[status, result, download, previews],
            api_name="ocr",
            concurrency_limit=1,
            concurrency_id="model",
            show_progress="minimal",
            show_progress_on=run_button,
        )
        upload.clear(
            fn=lambda: (
                "Upload an image or PDF to begin.",
                "_The extracted Markdown will appear here._",
                gr.update(value=None, visible=False),
                gr.update(value=[], visible=False),
            ),
            outputs=[status, result, download, previews],
            queue=False,
        )
        gr.ClearButton(
            [upload, status, result, download, previews],
            value="Clear",
        )
        del event

        with gr.Row(elem_classes=["footer-actions"]):
            gr.Markdown(
                "Runs locally on the host machine. "
                "The first request downloads about 6.7 GB of model weights."
            )
            quit_button = gr.Button(
                "Quit service",
                variant="stop",
                size="sm",
                elem_classes=["quit-button"],
            )
        quit_button.click(
            fn=quit_service,
            outputs=status,
            queue=False,
            api_name=False,
            show_progress="hidden",
        )
    return demo


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Launch Unlimited OCR Web.")
    parser.add_argument("--share", action="store_true", help="Create a temporary public Gradio URL")
    parser.add_argument("--host", help="Override UNLIMITED_OCR_HOST")
    parser.add_argument("--port", type=int, help="Override UNLIMITED_OCR_PORT")
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open the app in the default web browser",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = Settings(
        host=args.host or os.getenv("UNLIMITED_OCR_HOST", "0.0.0.0"),
        port=args.port or int(os.getenv("UNLIMITED_OCR_PORT", "7860")),
    )
    settings.validate()
    demo = build_app(settings)

    username = os.getenv("OCR_USERNAME")
    password = os.getenv("OCR_PASSWORD")
    if bool(username) != bool(password):
        raise ValueError("Set both OCR_USERNAME and OCR_PASSWORD, or neither")
    auth = (username, password) if username and password else None

    demo.queue(default_concurrency_limit=1, max_size=8).launch(
        server_name=settings.host,
        server_port=settings.port,
        share=args.share,
        auth=auth,
        show_error=True,
        inbrowser=not args.no_browser,
    )


if __name__ == "__main__":
    main()
