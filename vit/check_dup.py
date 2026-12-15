"""
Query a single diagram image against a registered ViT FAISS index (raw or centered).

Usage:
    .\.env\Scripts\python.exe vit\check_dup.py --model dinov2 --image "data/Lab 3 Augmented/71-4-48.png" --thresh 0.8 --centered
"""

import argparse
import json
import os

import faiss
import numpy as np
from PIL import Image

from vit.models import MODEL_REGISTRY
from vit.utils import check_duplicate, extract_features, get_index_dir, load_model


def main():
    parser = argparse.ArgumentParser(description="Find near-duplicates for a single PNG diagram.")
    parser.add_argument("--model", required=True, choices=list(MODEL_REGISTRY.keys()))
    parser.add_argument("--image", required=True, help="Path to query .png")
    parser.add_argument("--thresh", type=float, default=0.80, help="Cosine similarity threshold")
    parser.add_argument("--centered", action="store_true", help="Apply mean-centering using the index's mean vector")
    args = parser.parse_args()

    model, transforms, cfg = load_model(args.model)
    index_dir = get_index_dir(args.model)
    index = faiss.read_index(os.path.join(index_dir, "faiss_index"))
    with open(os.path.join(index_dir, "index_metadata.json"), "r", encoding="utf-8") as f:
        image_filenames = json.load(f)

    with Image.open(args.image) as img:
        query_vec = extract_features(model, transforms, img, pool=cfg["pool"], backend=cfg["backend"])
        faiss.normalize_L2(query_vec)

    if args.centered:
        X = index.reconstruct_n(0, index.ntotal).astype("float32")
        mean_vec = X.mean(axis=0, keepdims=True).astype("float32")
        Xc = (X - mean_vec).astype("float32")
        faiss.normalize_L2(Xc)
        index = faiss.IndexFlatIP(Xc.shape[1])
        index.add(Xc)

        query_vec = (query_vec - mean_vec).astype("float32")
        faiss.normalize_L2(query_vec)

    D, I = check_duplicate(index, query_vec, args.thresh)
    matches = sorted(zip(D, I), key=lambda x: x[0], reverse=True)
    print(f"Found {len(matches)} matches (model={args.model}, centered={args.centered}, thresh={args.thresh}):")
    for score, fid in matches:
        print(f"  {image_filenames[fid]}: {score:.4f}")


if __name__ == "__main__":
    main()
