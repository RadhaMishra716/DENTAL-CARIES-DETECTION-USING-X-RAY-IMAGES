import csv
import os

manifest_path = r"C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv"
print("Manifest path:", manifest_path)
print("Exists:", os.path.exists(manifest_path))
print()

with open(manifest_path, "r", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for i, r in enumerate(reader):
        if i < 5:
            print("Row", i, ": image_id =", r["image_id"], ", image_path =", r["image_path"])
            # Try to resolve
            rel_img = r["image_path"]
            dcd_base = r"C:\Users\sonam\OneDrive\Desktop\DCD"
            data_base = r"C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset"
            abs_path = os.path.normpath(os.path.join(data_base, rel_img))
            print("  abs_path =", abs_path)
            print("  exists =", os.path.exists(abs_path))
            if i >= 3:
                break