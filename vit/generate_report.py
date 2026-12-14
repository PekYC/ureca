import os
import json 
import faiss
from PIL import Image
import matplotlib.pyplot as plt
from utils import *

def load_gt(filepath: str) -> set[tuple[str, str]]:
    gt = set()
    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = [p.strip() for p in line.split(",")]
            gt.add(tuple(sorted(parts)))

    return gt

def precompute_vectors(data_path: str, mean_vec: np.ndarray | None = None) -> dict[str, np.ndarray]:
    images = sorted(x for x in os.listdir(data_path) if x.endswith(".png"))
    vectors = {}
    for image in images:
        with Image.open(os.path.join(data_path, image)) as img:
            img_vector = extract_features(img)
            faiss.normalize_L2(img_vector)
            if mean_vec is not None:
                img_vector = (img_vector - mean_vec).astype("float32")
                faiss.normalize_L2(img_vector)
            vectors[image] = img_vector
    return vectors

def find_plagiarised(
    data_path: str,
    index_file: str,
    threshold: float,
    vectors: dict[str, np.ndarray] | None = None,
    index=None,
    image_filenames: list[str] | None = None,
    metadata_file: str = "vit/index_centering_metadata.json",
    mean_vec_file: str | None = "vit/mean_vec.npy",
) -> dict[str, list[str]]:
    output = {}
    if index is None:
        index = load_index(index_file)
    if image_filenames is None:
        with open(metadata_file, "r") as f:
            image_filenames = json.load(f)
    if vectors is None:
        mean_vec = np.load(mean_vec_file) if (mean_vec_file and os.path.exists(mean_vec_file)) else None
        vectors = precompute_vectors(data_path, mean_vec=mean_vec)

    for image, img_vector in vectors.items():
        D, I = check_duplicate(index, img_vector, threshold)

        if len(I) > 0:
            for i in range(len(I)):
                faiss_id = I[i]
                filename = image_filenames[faiss_id]
                if filename != image:
                    output.setdefault(image, []).append(filename)

    return output

def evaluate_threshold(
    data_path: str,
    index_file: str,
    gt_file: str,
    thresholds: list[float],
    metadata_file: str = "vit/index_centering_metadata.json",
    mean_vec_file: str | None = "vit/mean_vec.npy",
) -> dict:
    gt = load_gt(gt_file)
    index = load_index(index_file)
    with open(metadata_file, "r") as f:
        image_filenames = json.load(f)

    mean_vec = np.load(mean_vec_file) if (mean_vec_file and os.path.exists(mean_vec_file)) else None
    print(f"Extracting embeddings once on {device} (centered={mean_vec is not None})...")
    vectors = precompute_vectors(data_path, mean_vec=mean_vec)
    results = {}

    print(f"{'Threshold':<10} | {'Precision':<10} | {'Recall':<10} | {'TP':<4} | {'FP':<4} | {'FN':<4}")
    print("-" * 65)

    for thresh in thresholds:
        plagiarised_dict = find_plagiarised(
            data_path, index_file, thresh,
            vectors=vectors, index=index, image_filenames=image_filenames,
            metadata_file=metadata_file, mean_vec_file=mean_vec_file,
        )

        predicted_pairs = set()
        for key, values in plagiarised_dict.items():
            for value in values:
                predicted_pairs.add(tuple(sorted((key, value))))

        tp = len(predicted_pairs.intersection(gt))
        fp = len(predicted_pairs - gt)
        fn = len(gt - predicted_pairs)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        
        results[thresh] = {
            "Precision": precision,
            "Recall": recall,
            "TP": tp,
            "FP": fp,
            "FN": fn
        }
        
        print(f"{thresh:<10} | {precision:<10.4f} | {recall:<10.4f} | {tp:<4} | {fp:<4} | {fn:<4}")

    return results

results = evaluate_threshold(
    "data/Lab 3 Augmented",
    "vit/faiss_index_centering",
    "data/Lab 3 Augmented/plagiarisms.txt",
    np.round(np.arange(0.50, 0.975, 0.025), 3).tolist(),
    metadata_file="vit/index_centering_metadata.json",
    mean_vec_file="vit/mean_vec.npy",
)

keys = sorted(results.keys())

precision = []
recall = []
f1 = []

for k in keys:
    p = results[k]["Precision"]
    r = results[k]["Recall"]

    precision.append(p)
    recall.append(r)

    if p+r == 0:
        f1.append(0.0)
    else:
        f1.append(2 * (p  *r)/(p+r))

# Create the plot
plt.figure(figsize=(10, 6))

plt.plot(keys, precision, label='Precision', marker='o', color='#1f77b4', linewidth=2)
plt.plot(keys, recall, label='Recall', marker='s', color='#ff7f0e', linewidth=2)
plt.plot(keys, f1, label='F1 Score', marker='^', color='#2ca02c', linewidth=2)

# Formatting the chart
plt.title('Precision, Recall, and F1 Score by Parameter (ViT Centered)')
plt.xlabel('Parameter Key')
plt.ylabel('Score (0.0 to 1.0)')
plt.xticks(keys, rotation=45, ha="right") # Ensure all keys show up cleanly on the X-axis
plt.ylim(-0.05, 1.05) # Add a little padding to the Y-axis
plt.legend()
plt.grid(True, linestyle='--', alpha=0.7)
plt.tight_layout()

# Display the chart
os.makedirs("benchmark_graphs/Lab 3 Augmented", exist_ok=True)
plt.savefig("benchmark_graphs/Lab 3 Augmented/vit_centered.png")
plt.show()


# print("Using '0.925' as threshold, identified plagiarisms:")
# plagiarised = find_plagiarised("data/union", "vit/faiss_index", 0.925)
# for k, v in plagiarised.items():
#     print(f"{k:^15} <---> {v[0]:^15}")