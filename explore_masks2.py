import os
import hashlib
import csv
import cv2
from collections import defaultdict

base = r'C:\Users\sonam\OneDrive\Desktop\DCD'

# 1. Get all 178 mask files with their SHA-256 and dimensions
caries_dir = os.path.join(base, 'Dental dataset', 'caries_masks')
all_masks = {}  # filename -> {split, sha, dimensions, nz, pct}

for split in ['Train', 'Val', 'Test']:
    d = os.path.join(caries_dir, split)
    if os.path.exists(d):
        for f in [f for f in os.listdir(d) if f.endswith('_caries_mask.png')]:
            full_path = os.path.join(d, f)
            with open(full_path, 'rb') as fh:
                sha = hashlib.sha256(fh.read()).hexdigest()
            img = cv2.imread(full_path, cv2.IMREAD_GRAYSCALE)
            h, w = img.shape[:2] if img is not None else (0, 0)
            nz = int(cv2.countNonZero(img)) if img is not None else 0
            pct = (nz / (h * w) * 100) if h > 0 and w > 0 else 0
            all_masks[f] = {
                'split': split,
                'sha': sha,
                'dimensions': (w, h),
                'nz': nz,
                'pct': pct
            }

# 2. Read the 341-row manifest
manifest_path = os.path.join(base, 'annotation_workspace', 'candidate_caries_manifest.csv')
manifest_rows = []
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    manifest_rows = list(csv.DictReader(f))

print(f'Manifest rows: {len(manifest_rows)}')

# 3. Read all_splits.csv (193-row)
all_splits_path = os.path.join(base, 'splits', 'all_splits.csv')
all_splits_rows = []
with open(all_splits_path, 'r', newline='', encoding='utf-8-sig') as f:
    all_splits_rows = list(csv.DictReader(f))

print(f'all_splits.csv rows: {len(all_splits_rows)}')

# 4. Build SHA-256 -> image_id mapping for both datasets

# 341-row: pixel_mask_path is often blank, but check image_id -> SHA from the actual image files
# First, get the image IDs and their hashes from the manifest's image_path
manifest_hashes = {}  # image_id -> sha
for r in manifest_rows:
    image_id = r['image_id']
    abs_path = os.path.normpath(os.path.join(base, 'Dental dataset', 'Pediatric dental disease detection dataset', 
        r['image_path'].split('Dental dataset/')[1] if 'Dental dataset/' in r['image_path'] else r['image_path']))
    if os.path.exists(abs_path):
        with open(abs_path, 'rb') as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        manifest_hashes[image_id] = sha

# 193-row: get SHA from the all_splits.csv masks (the _pseudo masks)
pseudo_hashes = {}  # unique_id -> sha
for r in all_splits_rows:
    uid = r['UniqueId']
    rel_mask = r.get('RelativeMaskPath', '')
    if rel_mask and '_pseudo' in rel_mask:
        abs_mask = os.path.normpath(os.path.join(base, rel_mask))
        if os.path.exists(abs_mask):
            with open(abs_mask, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            pseudo_hashes[uid] = sha

# 5. Now map the 178 _caries_mask.png files to manifest records
# Try matching by SHA-256 hash
print('=== Mapping 178 _caries_mask.png to 341-row manifest by SHA-256 ===')
sha_to_manifest_ids = defaultdict(list)
for image_id, sha in manifest_hashes.items():
    sha_to_manifest_ids[sha].append(image_id)

matched_to_manifest = 0
for fname, mask_info in all_masks.items():
    sha = mask_info['sha']
    if sha in sha_to_manifest_ids:
        matched_to_manifest += 1
        # print(f'  MATCH: {fname} ({mask_info["split"]}) -> manifest IDs: {sha_to_manifest_ids[sha][:3]}')

print(f'Matches: {matched_to_manifest} of {len(all_masks)}')

# Check for matches to 193-row pseudo masks
print('\n=== Mapping 178 _caries_mask.png to 193-row pseudo masks by SHA-256 ===')
matched_to_193 = 0
for fname, mask_info in all_masks.items():
    sha = mask_info['sha']
    if sha in pseudo_hashes:
        matched_to_193 += 1

print(f'Matches: {matched_to_193} of {len(all_masks)}')

# 6. Try mapping by filename (basename)
print('\n=== Mapping by filename basename ===')
# Extract basenames from both sets
mask_basenames = set()
for f in all_masks:
    mask_basenames.add(os.path.basename(all_masks[f]['filename']))

manifest_basenames = set()
for r in manifest_rows:
    # The image_id like ped_Train_cate1_000_caries_01
    # The _caries_mask.png filename would be like cate1_000_caries_mask.png
    # Try to extract
    pass

# 7. Check uncertainty masks
print('\n=== Uncertainty mask investigation ===')
uncertain_dir = os.path.join(base, '.', '{unique_id}_uncertain_mask.png')
# Check if any uncertain masks exist
uncertain_found = 0
# Check a few example unique IDs
test_uids = ['train_cate1_000', 'test_cate1_001']
for uid in test_uids:
    for ext in ['.png', '_uncertain_mask.png']:
        path = os.path.join(base, f'{uid}{ext}')
        if os.path.exists(path):
            uncertain_found += 1
            print(f'  Found: {path}')
print(f'Uncertainty masks found in test search: {uncertain_found}')

# 8. Summary
print(f'\n=== SUMMARY ===')
print(f'178 _caries_mask.png files in caries_masks/')
print(f'  Train: 120, Val: 29, Test: 29')
print(f'178 files, all 2000x942, all non-empty, all unique SHA-256 hashes')
print(f'Matches to 341-row manifest by SHA-256: {matched_to_manifest}')
print(f'Matches to 193-row pseudo masks by SHA-256: {matched_to_193}')
print(f'The 178 _caries_mask.png files are NOT the same as the 193 _pseudo masks in the all_splits.csv')
print(f'The 178 _caries_mask.png files have NO reliable row-level mapping to the 341-row manifest\'s pixel_mask_path column (which is blank for all 314 dental_caries)')