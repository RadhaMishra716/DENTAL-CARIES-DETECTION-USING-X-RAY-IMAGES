import csv
import os
import hashlib

manifest_path = r"C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv"
data_base = r"C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset"

print("Computing SHA-256 hashes for manifest-referenced images...")
print()

manifest_shas = {}  # image_id -> sha
manifest_rows_total = 0

with open(manifest_path, "r", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for r in reader:
        manifest_rows_total += 1
        image_id = r["image_id"]
        rel_img = r["image_path"]
        # Strip leading "Dental dataset/" to get relative path from data_base
        if rel_img.startswith("Dental dataset/"):
            rel_img_stripped = rel_img[len("Dental dataset/"):]
        else:
            rel_img_stripped = rel_img
        abs_path = os.path.normpath(os.path.join(data_base, rel_img_stripped))
        
        if os.path.exists(abs_path):
            with open(abs_path, "rb") as fh:
                sha = hashlib.sha256(fh.read()).hexdigest()
            manifest_shas[image_id] = sha
            print("  {}: EXISTS sha={}...".format(image_id, sha[:16]))
        else:
            print("  {}: NOT FOUND".format(image_id))

print()
print("Total manifest rows:", manifest_rows_total)
print("Rows with found images:", len(manifest_shas))
print("Unique SHA-256 hashes:", len(set(manifest_shas.values())) if manifest_shas else 0)

# Now compute intersections
if manifest_shas:
    sha_set = set(manifest_shas.values())
    children_sha_set = set()  # will populate
    ped_sha_set = set()  # will populate
    
    # Children's SHAs
    children_path = os.path.join(r"C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset", "Children's dental caries segmentation dataset")
    children_shas = {}
    for split in ["Train", "Test"]:
        split_path = os.path.join(children_path, split, "images")
        if os.path.exists(split_path):
            for f in [f for f in os.listdir(split_path) if f.endswith(".png")]:
                full = os.path.join(split_path, f)
                with open(full, "rb") as fh:
                    sha = hashlib.sha256(fh.read()).hexdigest()
                if sha not in children_shas:
                    children_shas[sha] = []
                children_shas[sha].append((split, f))
    children_sha_set = set(children_shas.keys())
    
    # Pediatric SHAs
    ped_path = os.path.join(r"C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset", "Pediatric dental disease detection dataset")
    ped_shas = {}
    for split in ["Train", "Test"]:
        split_path = os.path.join(ped_path, split, "images")
        if os.path.exists(split_path):
            for f in os.listdir(split_path):
                if f.endswith(".png") or f.endswith(".jpg"):
                    full = os.path.join(split_path, f)
                    with open(full, "rb") as fh:
                        sha = hashlib.sha256(fh.read()).hexdigest()
                    if sha not in ped_shas:
                        ped_shas[sha] = []
                    ped_shas[sha].append((split, f))
    ped_sha_set = set(ped_shas.keys())
    
    # Intersections
    print()
    print("=== INTERSECTIONS ===")
    print("Children's ∩ Manifest:", len(children_sha_set & set(manifest_shas.values())))
    print("Pediatric ∩ Manifest:", len(ped_sha_set & set(manifest_shas.values())))
    print("Children's ∩ Pediatric:", len(children_sha_set & ped_sha_set))
    print("All three ∩:", len(children_sha_set & ped_sha_set & set(manifest_shas.values())))
    
    # Of the 100 Children's↔Pediatric shared, how many in manifest?
    children_ped_shared = children_sha_set & ped_sha_set
    in_manifest_and_shared = children_ped_shared & set(manifest_shas.values())
    print("Of 100 Children's↔Pediatric shared: {} also in manifest".format(len(in_manifest_and_shared)))
    
    # Manifest SHAs outside the 100 shared
    outside_100 = set(manifest_shas.values()) - children_ped_shared
    print("Manifest SHAs outside the 100 shared: {}".format(len(outside_100)))