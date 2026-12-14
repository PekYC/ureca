import os
import json
import numpy as np
import faiss
from PIL import Image
from utils import *

base_path = "data/Lab 3 Augmented"
index_path = "vit/faiss_index_centering"
metadata_path = "vit/index_centering_metadata.json"
mean_vec_path = "vit/mean_vec.npy"

image_folder = sorted(x for x in os.listdir(base_path) if x.endswith(".png"))
image_filenames = []
raw_vectors = []

print(f"Extracting embeddings for {len(image_folder)} images on {device}...")
for image in image_folder:
    full_path = os.path.join(base_path, image)
    with Image.open(full_path) as img:
        img_vector = extract_features(img)
        faiss.normalize_L2(img_vector)
        raw_vectors.append(img_vector)
        image_filenames.append(image)

X = np.vstack(raw_vectors).astype("float32")
mean_vec = X.mean(axis=0, keepdims=True).astype("float32")
X_centered = (X - mean_vec).astype("float32")
faiss.normalize_L2(X_centered)

# Always build a fresh index so re-runs don't append duplicates
index = faiss.IndexFlatIP(X_centered.shape[1])
index.add(X_centered)

save_index(index, index_path)
np.save(mean_vec_path, mean_vec)
with open(metadata_path, "w") as f:
    json.dump(image_filenames, f)

print(f"Total images stored (ntotal): {index.ntotal}")
print(f"Vector dimension (d): {index.d}")
print(f"Saved index to '{index_path}', metadata to '{metadata_path}', mean vector to '{mean_vec_path}'.")
