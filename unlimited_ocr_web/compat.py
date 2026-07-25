from __future__ import annotations

from pathlib import Path

CUDA_REPLACEMENTS = {
    "images_seq_mask[idx].unsqueeze(-1).cuda()": (
        "images_seq_mask[idx].unsqueeze(-1).to(inputs_embeds.device)"
    ),
    "input_ids.unsqueeze(0).cuda()": "input_ids.unsqueeze(0).to(self.device)",
    "images_crop.cuda()": "images_crop.to(self.device)",
    "images_ori.cuda()": "images_ori.to(self.device)",
    "images_seq_mask.unsqueeze(0).cuda()": "images_seq_mask.unsqueeze(0).to(self.device)",
    "dummy_crop.cuda()": "dummy_crop.to(self.device)",
    'torch.autocast("cuda", dtype=torch.bfloat16)': (
        "torch.autocast(self.device.type, dtype=torch.bfloat16)"
    ),
}

IMAGE_INJECTION_PATTERNS = (
    (
        "inputs_embeds[idx].masked_scatter_("
        "images_seq_mask[idx].unsqueeze(-1).cuda(), images_in_this_batch)"
    ),
    (
        "inputs_embeds[idx].masked_scatter_("
        "images_seq_mask[idx].unsqueeze(-1).to(inputs_embeds.device), "
        "images_in_this_batch)"
    ),
)

IMAGE_INJECTION_REPLACEMENT = """\
_unlimited_ocr_features = images_in_this_batch.to(
                        device=inputs_embeds.device, dtype=inputs_embeds.dtype
                    )
                    _unlimited_ocr_positions = (
                        images_seq_mask[idx]
                        .to(inputs_embeds.device)
                        .bool()
                        .nonzero(as_tuple=True)[0]
                    )
                    inputs_embeds[idx, _unlimited_ocr_positions] = (
                        _unlimited_ocr_features
                    )"""


def patch_model_for_selected_device(model_dir: Path) -> bool:
    """Make the upstream model device-aware and fix silent MPS image corruption."""
    model_file = model_dir / "modeling_unlimitedocr.py"
    if not model_file.is_file():
        raise FileNotFoundError(f"Model implementation not found: {model_file}")

    original = model_file.read_text(encoding="utf-8")
    patched = original
    if "_unlimited_ocr_positions" not in patched:
        for pattern in IMAGE_INJECTION_PATTERNS:
            if pattern in patched:
                patched = patched.replace(pattern, IMAGE_INJECTION_REPLACEMENT, 1)
                break
    for cuda_code, portable_code in CUDA_REPLACEMENTS.items():
        patched = patched.replace(cuda_code, portable_code)

    if patched == original:
        return False
    model_file.write_text(patched, encoding="utf-8")
    return True
