import os
import json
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

def precompute_hashes(data_path: str) -> dict[str, np.ndarray]:
    images = sorted(x for x in os.listdir(data_path) if x.endswith(".png"))
    hashes = {}
    for image in images:
        with Image.open(os.path.join(data_path, image)) as img:
            hashes[image] = hash_image(img)
    return hashes

def find_plagiarised(
    data_path: str,
    index_file: str,
    threshold: int,
    hashes: dict[str, np.ndarray] | None = None,
    index=None,
    image_filenames: list[str] | None = None,
) -> dict[str, list[str]]:
    output = {}
    if index is None:
        index = load_index(index_file)
    if image_filenames is None:
        with open("phash/index_metadata.json", "r") as f:
            image_filenames = json.load(f)
    if hashes is None:
        hashes = precompute_hashes(data_path)

    for image, img_hash in hashes.items():
        D, I = check_duplicate(index, img_hash, threshold)

        if len(I) > 0:
            for i in range(len(I)):
                faiss_id = I[i]
                filename = image_filenames[faiss_id]
                if filename != image:
                    output.setdefault(image, []).append(filename)

    return output

def evaluate_threshold(data_path: str, index_file: str, gt_file: str, thresholds: list[int]) -> dict:
    gt = load_gt(gt_file)
    index = load_index(index_file)
    with open("phash/index_metadata.json", "r") as f:
        image_filenames = json.load(f)

    print("Hashing all images once...")
    hashes = precompute_hashes(data_path)
    results = {}

    print(f"{'Threshold':<10} | {'Precision':<10} | {'Recall':<10} | {'TP':<4} | {'FP':<4} | {'FN':<4}")
    print("-" * 65)

    for thresh in thresholds:
        plagiarised_dict = find_plagiarised(
            data_path, index_file, thresh,
            hashes=hashes, index=index, image_filenames=image_filenames,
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


results = evaluate_threshold("data/Lab 3 Augmented", "phash/faiss_index", "data/Lab 3 Augmented/plagiarisms.txt", list(range(120, -1, -10)))

keys = sorted(results.keys(), reverse=True)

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

# Formatting the chart (invert x-axis: loose 120 on left -> strict 0 on right, matching ViT shape)
plt.title('Precision, Recall, and F1 Score by Parameter (phash)')
plt.xlabel('Hamming Distance Threshold (Loose -> Strict)')
plt.ylabel('Score (0.0 to 1.0)')
plt.xticks(keys) # Ensure all keys show up on the X-axis
plt.gca().invert_xaxis()
plt.ylim(-0.05, 1.05) # Add a little padding to the Y-axis
plt.legend()
plt.grid(True, linestyle='--', alpha=0.7)
plt.tight_layout()

# Display the chart
plt.savefig("benchmark_graphs/Lab 3 Augmented/phash.png")
plt.show()



# print("Using '70' as threshold, identified plagiarisms:")
# plagiarised = find_plagiarised("data/full_data_final", "phash/faiss_index", 70)

# seen_pairs = set()

# for k, v in plagiarised.items():
#     for match in v:
#         pair = tuple(sorted((k, match)))
        
#         if pair not in seen_pairs:
#             seen_pairs.add(pair)
#             print(f"{pair[0]:^15} <---> {pair[1]:^15}")