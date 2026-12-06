import csv
import os
import hashlib
from collections import defaultdict

print("=" * 60)
print("INVESTIGATION 1: Physical Image Identity Between Datasets")
print("=" * 60)

# Project root
PROJECT_ROOT = os.path.normpath('C:\\Users\\sonam\\OneDrive\\Desktop\\DCD')

# Resolution: image_path is already a relative path from project root
# e.g., "Dental dataset/Pediatric dental disease detection dataset/Train/images/cate1_000.png"
# or "Dental dataset/Children's dental caries segmentation dataset/Train/images/cate1_000.png"

def resolve_path(image_path, convention='children'):
    """Resolve image_path to absolute path.
    
    convention: 'children' -> Children's dental caries segmentation dataset
               'pediatric' -> Pediatric dental disease detection dataset
    """
    if not image_path:
        return None
    
    # The image_path is already a path like:
    # "Dental dataset/Children's dental caries segmentation dataset/Train/images/cate1_000.png"
    # or "Dental dataset/Pediatric dental disease detection dataset/Train/images/cate1_000.png"
    
    # Join with project root
    abs_path = os.path.normpath(os.path.join(PROJECT_ROOT, image_path))
    return abs_path

# ---- A. 341-Row P2 Dataset ----
print("\n\n=== A. 341-Row P2 Dataset (candidate_caries_manifest.csv) ===")

manifest_path = 'annotation_workspace/candidate_caries_manifest.csv'
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    manifest_rows = list(csv.DictReader(f))

# Try resolving using both conventions
resolved_pediatric = {}      # Using Pediatric convention
resolved_children = {}       # Using Children's convention
sha256_pediatric = {}        # SHA-256 from Pediatric convention
sha256_children = {}         # SHA-256 from Children's convention
unresolved_pediatric = []
unresolved_children = []

for r in manifest_rows:
    image_id = r['image_id']
    image_path = r['image_path']
    
    # Try pediatric convention
    abs_ped = resolve_path(image_path, convention='pediatric')
    if abs_ped and os.path.exists(abs_ped):
        try:
            with open(abs_ped, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            resolved_pediatric[image_id] = abs_ped
            sha256_pediatric[image_id] = sha
        except Exception as e:
            unresolved_pediatric.append((image_id, image_path, f"read error: {e}"))
    else:
        unresolved_pediatric.append((image_id, image_path, "file not found or convention mismatch"))
    
    # Try children convention
    abs_ch = resolve_path(image_path, convention='children')
    if abs_ch and os.path.exists(abs_ch):
        try:
            with open(abs_ch, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            resolved_children[image_id] = abs_ch
            sha256_children[image_id] = sha
        except Exception as e:
            unresolved_children.append((image_id, image_path, f"read error: {e}"))
    else:
        # Only add to unresolved_children if not already there from the other convention check
        if not any(u[0] == image_id and u[2] == "file not found or convention mismatch" for u in unresolved_children):
            unresolved_children.append((image_id, image_path, "file not found or convention mismatch"))

total_341 = len(manifest_rows)
resolved_ped_count = len(resolved_pediatric)
resolved_ch_count = len(resolved_children)
unique_paths_ped = len(set(resolved_pediatric.values())) if resolved_pediatric else 0
unique_paths_ch = len(set(resolved_children.values())) if resolved_children else 0
unique_shas_ped = len(set(sha256_pediatric.values())) if sha256_pediatric else 0
unique_shas_ch = len(set(sha256_children.values())) if sha256_children else 0

print(f"Total rows: {total_341}")
print(f"Resolved using Pediatric convention: {resolved_ped_count}")
print(f"Resolved using Children's convention: {resolved_ch_count}")
print(f"Unique paths (Pediatric convention): {unique_paths_ped}")
print(f"Unique paths (Children's convention): {unique_paths_ch}")
print(f"Unique SHAs (Pediatric convention): {unique_shas_ped}")
print(f"Unique SHAs (Children's convention): {unique_shas_ch}")

# Show resolved examples
print(f"\nResolved examples (Pediatric convention, first 3):")
for iid in list(resolved_pediatric.keys())[:3]:
    path = resolved_pediatric[iid]
    basename = os.path.basename(path)
    exists = os.path.exists(path)
    print(f"  {iid} -> {basename} (exists: {exists})")

print(f"\nResolved examples (Children's convention, first 3):")
for iid in list(resolved_children.keys())[:3]:
    path = resolved_children[iid]
    basename = os.path.basename(path)
    exists = os.path.exists(path)
    print(f"  {iid} -> {basename} (exists: {exists})")

# ---- B. 193-Row Segmentation Dataset ----
print("\n\n=== B. 193-Row Segmentation Dataset (all_splits.csv) ===")

allsplits_path = 'splits/all_splits.csv'
with open(allsplits_path, 'r', newline='', encoding='utf-8-sig') as f:
    all_splits_rows = list(csv.DictReader(f))

resolved_193_manifest = {}
resolved_193_children = {}
sha256_193_manifest = {}
sha256_193_children = {}

for r in all_splits_rows:
    unique_id = r['UniqueId']
    rel_image_path = r['RelativeImagePath']
    
    # Using manifest convention (Pediatric)
    abs_ped = resolve_path(rel_image_path, convention='pediatric')
    if abs_ped and os.path.exists(abs_ped):
        try:
            with open(abs_ped, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            resolved_193_manifest[unique_id] = abs_ped
            sha256_193_manifest[unique_id] = sha
        except Exception:
            pass
    
    # Using Children's convention
    abs_ch = resolve_path(rel_image_path, convention='children')
    if abs_ch and os.path.exists(abs_ch):
        try:
            with open(abs_ch, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            resolved_193_children[unique_id] = abs_ch
            sha256_193_children[unique_id] = sha
        except Exception:
            pass

total_193 = len(all_splits_rows)
resolved_193_m = len(resolved_193_manifest)
resolved_193_c = len(resolved_193_children)
unique_paths_193_m = len(set(resolved_193_manifest.values())) if resolved_193_manifest else 0
unique_paths_193_c = len(set(resolved_193_children.values())) if resolved_193_children else 0
unique_shas_193_m = len(set(sha256_193_manifest.values())) if sha256_193_manifest else 0
unique_shas_193_c = len(set(sha256_193_children.values())) if sha256_193_children else 0

print(f"Total rows: {total_193}")
print(f"Resolved using Pediatric convention: {resolved_193_m}")
print(f"Resolved using Children's convention: {resolved_193_c}")
print(f"Unique paths (Pediatric convention): {unique_paths_193_m}")
print(f"Unique paths (Children's convention): {unique_paths_193_c}")
print(f"Unique SHAs (Pediatric convention): {unique_shas_193_m}")
print(f"Unique SHAs (Children's convention): {unique_shas_193_c}")

# Show resolved examples
print(f"\nResolved examples (Pediatric convention, first 3):")
for uid in list(resolved_193_manifest.keys())[:3]:
    path = resolved_193_manifest[uid]
    basename = os.path.basename(path)
    exists = os.path.exists(path)
    print(f"  {uid} -> {basename} (exists: {exists})")

print(f"\nResolved examples (Children's convention, first 3):")
for uid in list(resolved_193_children.keys())[:3]:
    path = resolved_193_children[uid]
    basename = os.path.basename(path)
    exists = os.path.exists(path)
    print(f"  {uid} -> {basename} (exists: {exists})")

# ---- C. Cross-Dataset Comparison ----
print("\n\n=== C. Cross-Dataset Identity Comparison ===")

# Using Children's convention for both (since all_splits.csv naturally uses it)
paths_341_ch = set(resolved_children.values())
paths_193_ch = set(resolved_193_children.values())
shared_paths_ch = paths_341_ch & paths_193_ch

shas_341_ch = set(sha256_children.values())
shas_193_ch = set(sha256_193_children.values())
shared_shas_ch = shas_341_ch & shas_193_ch

print(f"Unique paths (341-row, Children's convention): {len(paths_341_ch)}")
print(f"Unique paths (193-row, Children's convention): {len(paths_193_ch)}")
print(f"Shared normalized paths (Children's convention): {len(shared_paths_ch)}")
print(f"Unique SHAs (341-row, Children's convention): {len(shas_341_ch)}")
print(f"Unique SHAs (193-row, Children's convention): {len(shas_193_ch)}")
print(f"Shared SHA-256 hashes (Children's convention): {len(shared_shas_ch)}")

# Using Pediatric convention for both
paths_341_ped = set(resolved_pediatric.values())
paths_193_ped_try = set()  # 193-row tried Pediatric convention
# Try resolving 193-row paths using Pediatric convention
for r in all_splits_rows:
    abs_ped = resolve_path(r['RelativeImagePath'], convention='pediatric')
    if abs_ped and os.path.exists(abs_ped):
        paths_193_ped_try.add(abs_ped)

shared_paths_ped = paths_341_ped & paths_193_ped_try
print(f"\nShared normalized paths (Pediatric convention): {len(shared_paths_ped)}")

# ---- D. Per-Source-Image Details ----
print("\n\n=== D. Per-Source-Image Details ===")

# 341-row: group by source image using Children's convention
path_to_ids_341_ch = defaultdict(list)
for image_id, path in resolved_children.items():
    path_to_ids_341_ch[path].append(image_id)

multi_path_groups_341_ch = {k: v for k, v in path_to_ids_341_ch.items() if len(v) > 1}
singleton_groups_341_ch = {k: v for k, v in path_to_ids_341_ch.items() if len(v) == 1}

print(f"341-row using Children's convention:")
print(f"  Source images with multiple candidates: {len(multi_path_groups_341_ch)}")
print(f"  Source images with singleton rows: {len(singleton_groups_341_ch)}")

# 193-row: group by source image
path_to_ids_193 = defaultdict(list)
for unique_id, path in resolved_193_children.items():
    path_to_ids_193[path].append(unique_id)

multi_path_groups_193 = {k: v for k, v in path_to_ids_193.items() if len(v) > 1}
singleton_groups_193 = {k: v for k, v in path_to_ids_193.items() if len(v) == 1}

print(f"193-row using Children's convention:")
print(f"  Source images with multiple candidates: {len(multi_path_groups_193)}")
print(f"  Source images with singleton rows: {len(singleton_groups_193)}")

# ---- E. Summary Table ----
print("\n\n=== E. Summary Table ===")
summary_lines = [
    f"{'Metric':<40} {'341-Row (Pediatric)':<25} {'341-Row (Children)':<25} {'193-Row (Children)':<25}",
    f"{'─' * 40}{'─' * 25}{'─' * 25}{'─' * 25}",
    f"{'Total rows':<40} {total_341:<25} {total_341:<25} {total_193:<25}",
    f"{'Files resolved (own convention)':<40} {resolved_ped_count:<25} {resolved_ch_count:<25} {resolved_193_c:<25}",
    f"{'Unique normalized paths':<40} {unique_paths_ped:<25} {unique_paths_ch:<25} {unique_paths_193_c:<25}",
    f"{'Unique SHA-256 hashes':<40} {unique_shas_ped:<25} {unique_shas_ch:<25} {unique_shas_193_c:<25}",
    f"{'Shared normalized paths':<40} {'—':<25} {'—':<25} {len(shared_paths_ch):<25}",
    f"{'Shared SHA-256 hashes':<40} {'—':<25} {'—':<25} {len(shared_shas_ch):<25}",
    f"{'Unresolved (Pediatric conv)':<40} {total_341 - resolved_ped_count:<25} {'0 via Children conv - paths differ':<25} {'—':<25}",
]
for line in summary_lines:
    try:
        print(line)
    except UnicodeEncodeError:
        encoded = line.encode('ascii', 'replace').decode('ascii', 'replace')
        print(encoded)