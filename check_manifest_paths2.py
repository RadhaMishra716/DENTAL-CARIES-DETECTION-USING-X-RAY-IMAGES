import csv
import os
import hashlib

manifest_path = r"C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv"
print("Manifest path:", manifest_path)
print()

with open(manifest_path, "r", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for i, r in enumerate(reader):
        if i < 5:
            print("Row", i, ": image_id =", r["image_id"], ", image_path =", r["image_path"])
            # The image_path is like "Dental dataset/Pediatric dental disease detection dataset/Train/images/cate1_000.png"
            # We need to strip the leading "Dental dataset/" to get the relative path from data_base
            rel_img = r["image_path"]
            if rel_img.startswith("Dental dataset/"):
                rel_img_stripped = rel_img[len("Dental dataset/"):]
            else:
                rel_img_stripped = rel_img
            data_base = r"C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset"
            abs_path = os.path.normpath(os.path.join(data_base, rel_img_stripped))
            print("  abs_path =", abs_path)
            print("  exists =", os.path.exists(abs_path))
            
            # Also try the original path (with double Dental dataset)
            abs_path_original = os.path.normpath(os.path.join(dcd_base, "Dental dataset", rel_img))
            print("  abs_path_original =", abs_path_original)
            print("  exists_original =", os.path.exists(abs_path_original))
            
            # Try just the filename from data_base/images
            filename = os.path.basename(rel_img_stripped)
            print("  filename =", filename)
            
            # Check if the file exists directly in the pediatric dataset
            ped_data = r"C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset\Pediatric dental disease detection dataset"
            ped_abs = os.path.join(ped_data, "Train", "images", filename)
            print("  ped Train abs =", ped_abs, "exists =", os.path.exists(ped_abs))
            
            ped_test_abs = os.path.join(ped_data, "Test", "images", filename)
            print("  ped Test abs =", ped_test_abs, "exists =", os.path.exists(ped_test_abs))
            
            if i >= 3:
                break