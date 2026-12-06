import os
import hashlib
import csv

base = r'C:\Users\sonam\OneDrive\Desktop\DCD'

# 1. Get all 178 mask SHAs
caries_dir = os.path.join(base, 'Dental dataset', 'caries_masks')
mask_shas = {}  # filename -> sha
for split in ['Train', 'Val', 'Test']:
    d = os.path.join(caries_dir, split)
    if os.path.exists(d):
        for f in [f for f in os.listdir(d) if f.endswith('_caries_mask.png')]:
            full_path = os.path.join(d, f)
            with open(full_path, 'rb') as fh:
                sha = hashlib.sha256(fh.read()).hexdigest()
            mask_shas[f] = sha

print(f'Total masks: {len(mask_shas)}')

# 2. Read 341-row manifest image hashes
manifest_path = os.path.join(base, 'annotation_workspace', 'candidate_caries_manifest.csv')
manifest_rows = list(csv.DictReader(open(manifest_path, 'r', newline='', encoding='utf-8')))
manifest_hashes = {}  # image_id -> sha
for r in manifest_rows:
    image_id = r['image_id']
    abs_path = os.path.normpath(os.path.join(base, 'Dental dataset', 'Pediatric dental disease detection dataset',
        r['image_path'].split('Dental dataset/')[1] if 'Dental dataset/' in r['image_path'] else r['image_path']))
    if os.path.exists(abs_path):
        with open(abs_path, 'rb') as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        manifest_hashes[image_id] = sha

# 3. Count matches between 178 masks and manifest image hashes
matched_to_manifest = 0
for fname, sha in mask_shas.items():
    for mid, msha in manifest_hashes.items():
        if sha == msha:
            matched_to_manifest += 1
            break

print(f'178 _caries_mask.png -> 341-row manifest matches: {matched_to_manifest}')

# 4. Read 193-row pseudo mask hashes
all_splits_path = os.path.join(base, 'splits', 'all_splits.csv')
all_splits_rows = list(csv.DictReader(open(all_splits_path, 'r', newline='', encoding='utf-8-sig')))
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

# 5. Count matches between 178 masks and 193 pseudo hashes
matched_to_193 = 0
for fname, sha in mask_shas.items():
    for uid, psha in pseudo_hashes.items():
        if sha == psha:
            matched_to_193 += 1
            break

print(f'178 _caries_mask.png -> 193-row pseudo matches: {matched_to_193}')

# 6. Show some details
print(f'First 5 mask SHAs: {list(mask_shas.values())[:5]}')
print(f'First 5 manifest image SHAs (values): {list(manifest_hashes.values())[:5]}')
print(f'First 5 pseudo SHAs (values): {list(pseudo_hashes.values())[:5]}')

# 7. Check uncertainty masks
print(f'\n=== Uncertainty mask investigation ===')
sample_uids = ['train_cate1_000', 'test_cate1_001']
for uid in sample_uids:
    path1 = os.path.join(base, f'{uid}_uncertain_mask.png')
    path2 = os.path.join(base, f'{uid}.png')
    print(f'  {uid}: uncertain_mask_exists={os.path.exists(path1)}, image_exists={os.path.exists(path2)}')