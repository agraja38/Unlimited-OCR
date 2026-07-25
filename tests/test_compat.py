from pathlib import Path

from unlimited_ocr_web.compat import patch_model_for_selected_device


def test_cuda_patch_is_device_aware_and_idempotent(tmp_path: Path) -> None:
    model_file = tmp_path / "modeling_unlimitedocr.py"
    model_file.write_text(
        "\n".join(
            [
                "input_ids.unsqueeze(0).cuda()",
                "images_crop.cuda()",
                "images_ori.cuda()",
                "images_seq_mask.unsqueeze(0).cuda()",
                "dummy_crop.cuda()",
                'torch.autocast("cuda", dtype=torch.bfloat16)',
                (
                    "                    inputs_embeds[idx].masked_scatter_("
                    "images_seq_mask[idx].unsqueeze(-1).cuda(), "
                    "images_in_this_batch)"
                ),
            ]
        ),
        encoding="utf-8",
    )

    assert patch_model_for_selected_device(tmp_path) is True
    patched = model_file.read_text(encoding="utf-8")
    assert ".cuda()" not in patched
    assert "self.device" in patched
    assert "masked_scatter_" not in patched
    assert "_unlimited_ocr_positions" in patched
    assert patch_model_for_selected_device(tmp_path) is False


def test_mps_injection_patch_upgrades_previous_device_only_patch(tmp_path: Path) -> None:
    model_file = tmp_path / "modeling_unlimitedocr.py"
    model_file.write_text(
        "inputs_embeds[idx].masked_scatter_("
        "images_seq_mask[idx].unsqueeze(-1).to(inputs_embeds.device), "
        "images_in_this_batch)",
        encoding="utf-8",
    )
    assert patch_model_for_selected_device(tmp_path) is True
    patched = model_file.read_text(encoding="utf-8")
    assert "masked_scatter_" not in patched
    assert "inputs_embeds[idx, _unlimited_ocr_positions]" in patched
    assert patch_model_for_selected_device(tmp_path) is False
