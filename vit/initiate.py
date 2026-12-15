r"""
Extract L2-normalized ViT embeddings for all PNGs in a dataset and save a
fresh FAISS IndexFlatIP + metadata under `vit/indices/<model>/`.

Usage:
    .\.env\Scripts\python.exe vit\initiate.py --model dinov2
    .\.env\Scripts\python.exe vit\initiate.py --model radio --data "data/Lab 3 Augmented"
"""

import argparse
import json
import os

import faiss
from PIL import Image

from vit.models import MODEL_REGISTRY
from vit.utils import device, extract_features, get_index_dir, load_model, save_index


def main():
    parser = argparse.ArgumentParser(description="Build a FAISS index for a registered ViT model.")
    parser.add_argument("--model", required=True, choices=list(MODEL_REGISTRY.keys()), help="Model key from vit/models.py")
    parser.add_argument("--data", default="data/Lab 3 Augmented", help="Directory containing .png diagrams")
    args = parser.parse_args()

    model, transforms, cfg = load_model(args.model)
    index_dir = get_index_dir(args.model)
    index_path = os.path.join(index_dir, "faiss_index")
    metadata_path = os.path.join(index_dir, "index_metadata.json")

    image_files = sorted(x for x in os.listdir(args.data) if x.endswith(".png"))
    index = faiss.IndexFlatIP(cfg["dim"])
    image_filenames = []

    print(f"[{args.model}] Extracting {len(image_files)} embeddings on {device}...")
    for image in image_files:
        full_path = os.path.join(args.data, image)
        with Image.open(full_path) as img:
            vec = extract_features(model, transforms, img, pool=cfg["pool"], backend=cfg["backend"])
            faiss.normalize_L2(vec)
            index.add(vec)
            image_filenames.append(image)

    save_index(index, index_path)
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(image_filenames, f)

    print(f"[{args.model}] Saved {index.ntotal} vectors (d={index.d}) to '{index_path}'.")


if __name__ == "__main__":
    main()
