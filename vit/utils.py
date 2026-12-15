import os
import torch
import timm
import faiss
import numpy as np
from PIL import Image
from faiss import IndexFlatIP

from vit.models import MODEL_REGISTRY

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def get_index_dir(model_name: str) -> str:
    return os.path.join("vit", "indices", model_name)


def load_model(model_name: str):
    """Load a registered timm ViT model and its inference transforms onto `device`."""
    if model_name not in MODEL_REGISTRY:
        raise ValueError(f"Unknown model '{model_name}'. Available: {list(MODEL_REGISTRY.keys())}")

    cfg = MODEL_REGISTRY[model_name]
    model = timm.create_model(cfg["timm_id"], pretrained=True).eval().to(device)
    data_config = timm.data.resolve_model_data_config(model)
    transforms = timm.data.create_transform(**data_config, is_training=False)
    return model, transforms, cfg


def extract_features(model, transforms, im: Image.Image, pool: str = "cls") -> np.ndarray:
    im = im.convert("RGB")
    x = transforms(im).unsqueeze(0).to(device)

    with torch.inference_mode(), torch.amp.autocast(device.type, dtype=torch.bfloat16, enabled=device.type == "cuda"):
        tokens = model.forward_features(x)
        if pool == "radio_summary":
            embedding = tokens[:, [0, 1, 2]].flatten(1)
        elif pool == "cls":
            embedding = model.forward_head(tokens, pre_logits=True)
        else:
            raise ValueError(f"Unknown pooling mode: '{pool}'")

    return embedding.float().cpu().numpy().astype("float32")


def load_index(filename: str, dim: int) -> IndexFlatIP:
    try:
        return faiss.read_index(filename)
    except RuntimeError:
        return IndexFlatIP(dim)


def save_index(index: IndexFlatIP, filename: str) -> None:
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    faiss.write_index(index, filename)


def check_duplicate(index: IndexFlatIP, img_vec: np.ndarray, thresh: float) -> tuple[np.ndarray, np.ndarray]:
    (lims, D, I) = index.range_search(img_vec, thresh)
    return (D, I)
