"""
Registry of Vision Transformer backbones for ERD plagiarism detection.
To add a new model, add a single entry to MODEL_REGISTRY below.
"""

import numpy as np

MODEL_REGISTRY = {
    "radio": {
        "backend": "timm",
        "model_id": "hf-hub:timm/vit_base_patch16_radio_v3.c_radio",
        "dim": 2304,
        "pool": "radio_summary",  # tokens[:, [0, 1, 2]].flatten(1)
        "raw_thresholds": np.round(np.arange(0.890, 1.001, 0.005), 3).tolist(),
        "centered_thresholds": np.round(np.arange(0.500, 0.975, 0.025), 3).tolist(),
    },
    "dinov2": {
        "backend": "timm",
        "model_id": "hf-hub:timm/vit_base_patch14_dinov2.lvd142m",
        "dim": 768,
        "pool": "cls",  # model.forward_head(tokens, pre_logits=True)
        "raw_thresholds": np.round(np.arange(0.900, 1.001, 0.005), 3).tolist(),
        "centered_thresholds": np.round(np.arange(0.450, 0.975, 0.025), 3).tolist(),
    },
    "dit": {
        "backend": "hf",
        "model_id": "microsoft/dit-base",
        "dim": 768,
        "pool": "mean",  # BEiT/DiT standard: mean of patch tokens (last_hidden_state[:, 1:].mean(dim=1))
        "raw_thresholds": np.round(np.arange(0.900, 1.001, 0.005), 3).tolist(),
        "centered_thresholds": np.round(np.arange(0.450, 0.975, 0.025), 3).tolist(),
    },
}
