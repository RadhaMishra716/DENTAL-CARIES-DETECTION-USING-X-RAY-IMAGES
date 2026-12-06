import os
import hashlib
import csv

base = r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset'

print("=" * 60)
print("P2 PHASE 3A — SAME 100 IMAGES CLAIM INVESTIGATION")
print("=" * 60)

# From DATASET_AUDIT.md Section 5:
# "The Pediatric dataset (Train 70, Test 30) uses the exact same 100 images 
# as the Children's dataset, duplicating the 28/30 test set leakage."
# 
# Children's: Train (70 images), Test (30 images), Supplemental (93 images)
# Pediatric disease detection: Train (70 images), Test (30 images)

# Let's find the Children's dataset directories
children_path = os.path.join(base, 'Children\'s dental caries segmentation dataset')
print(f"\nChildren's dataset path: {children_path}")
if os.path.exists(children_path):
    print("Contents:", os.listdir(children_path))
    for split in ['Train', 'Test', 'Supplemental']:
        split_path = os.path.join(children_path, split)
        if os.path.exists(split_path):
            img_path = os.path.join(split_path, 'images')
            mask_path = os.path.join(split_path, 'mask')
            img_files = [f for f in os.listdir(img_path) if f.endswith('.png')] if os.path.exists(img_path) else []
            mask_files = [f for f in os.listdir(mask_path) if f.endswith('_pseudo.png')] if os.path.exists(mask_path) else []
            print(f"  {split}: {len(img_files)} images, {len(mask_files)} masks")
else:
    print("NOT FOUND")

# Pediatric dataset
ped_path = os.path.join(base, 'Pediatric dental disease detection dataset')
print(f"\nPediatric dataset path: {ped_path}")
if os.path.exists(ped_path):
    print("Contents:", os.listdir(ped_path))
    for split in ['Train', 'Test']:
        split_path = os.path.join(ped_path, split)
        if os.path.exists(split_path):
            img_path = os.path.join(split_path, 'images')
            if os.path.exists(img_path):
                img_files = [f for f in os.listdir(img_path) if f.endswith('.png') or f.endswith('.jpg')]
                print(f"  {split}: {len(img_files)} files, examples: {sorted(img_files)[:3]}")
else:
    print("NOT FOUND")

print("\n" + "=" * 60)
print("COMPARING CHILDREN'S vs PEDEDIATRIC IMAGE SHA-256 HASHES")
print("=" * 60)

# Collect SHA-256 hashes for Children's images
children_shas = {}  # filename -> sha
if os.path.exists(children_path):
    for split in ['Train', 'Test']:
        split_path = os.path.join(children_path, split, 'images')
        if os.path.exists(split_path):
            for f in [f for f in os.listdir(split_path) if f.endswith('.png')]:
                full = os.path.join(split_path, f)
                with open(full, 'rb') as fh:
                    sha = hashlib.sha256(fh.read()).hexdigest()
                children_shas[f] = sha

# Collect SHA-256 hashes for Pediatric images
ped_shas = {}  # filename -> sha
if os.path.exists(ped_path):
    for split in ['Train', 'Test']:
        split_path = os.path.join(ped_path, split, 'images')
        if os.path.exists(split_path):
            for f in os.listdir(split_path):
                if f.endswith('.png') or f.endswith('.jpg'):
                    full = os.path.join(split_path, f)
                    with open(full, 'rb') as fh:
                        sha = hashlib.sha256(fh.read()).hexdigest()
                    ped_shas[f] = sha

print(f"\nChildren's images: {len(children_shas)}")
print(f"Pediatric images: {len(ped_shas)}")

# Find matches
shared_shas = set(children_shas.values()) & set(ped_shas.values())
print(f"\nShared SHA-256 hashes: {len(shared_shas)}")

# Show details
if len(shared_shas) > 0:
    print(f"\nFirst 10 shared hashes:")
    for sha in list(shared_shas)[:10]:
        # Find which Children's file
        children_files_for_sha = [fn for fn, s in children_shas.items() if s == sha]
        ped_files_for_sha = [fn for fn, s in ped_shas.items() if s == sha]
        print(f"  SHA: {sha[:16]}...")
        print(f"    Children's: {children_files_for_sha[:3]}")
        print(f"    Pediatric: {ped_files_for_sha[:3]}")

# Also check by basename (without split prefix)
print("\n" + "=" * 60)
print("CHECKING BY BASENAME (filename only, split prefix removed)")
print("=" * 60)

children_basenames = set()
for f in children_shas:
    children_basenames.add(os.path.basename(f))

ped_basenames = set()
for f in ped_shas:
    ped_basenames.add(os.path.basename(f))

shared_basenames = children_basenames & ped_basenames
print(f"Shared basenames: {len(shared_basenames)} out of {len(children_basenames)} Children's / {len(ped_basenames)} Pediatric")

if len(shared_basenames) > 0:
    print(f"First 10 shared basenames:")
    for bn in list(shared_basenames)[:10]:
        sha_c = children_shas.get(bn + '.png', 'N/A')
        sha_p = ped_shas.get(bn + '.png', 'N/A')
        same_sha = sha_c == sha_p and sha_c != 'N/A'
        print(f"  {bn}: Children SHA={sha_c[:16] if sha_c != 'N/A' else 'N/A'}, Pediatric SHA={sha_p[:16] if sha_p != 'N/A' else 'N/A'}, SameSHA={same_sha}")

print("\n" + "=" * 60)
print("AUDIT EVENT investigation: dentist_01")
print("=" * 60)

# Check audit events
audit_dir = os.path.join(base, '..', 'annotation_workspace', 'review_audit')
audit_dir = os.path.normpath(audit_dir)
print(f"Audit directory: {audit_dir}")
if os.path.exists(audit_dir):
    print("Files:", os.listdir(audit_dir))
    for f in os.listdir(audit_dir):
        full = os.path.join(audit_dir, f)
        try:
            with open(full) as fh:
                content = fh.read()
                print(f"\n  File: {f}")
                print(f"  Content preview: {content[:200]}")
        except Exception as e:
            print(f"  File: {f} - Error: {e}")
else:
    print("Audit directory NOT FOUND")

print("\n" + "=" * 60)
print("178 MASK IDENTITY INVESTIGATION")
print("=" * 60)

# Re-examine the 178 _caries_mask.png files
caries_dir = os.path.join(base, 'caries_masks')
print(f"caries_masks exists: {os.path.exists(caries_dir)}")

mask_shas = {}
if os.path.exists(caries_dir):
    for split in ['Train', 'Val', 'Test']:
        d = os.path.join(caries_dir, split)
        if os.path.exists(d):
            for f in [f for f in os.listdir(d) if f.endswith('_caries_mask.png')]:
                full = os.path.join(d, f)
                with open(full, 'rb') as fh:
                    sha = hashlib.sha256(fh.read()).hexdigest()
                mask_shas[f] = sha

print(f"Total _caries_mask.png files: {len(mask_shas)}")

# Compare mask SHAs to Children's _pseudo mask SHAs
all_splits_path = os.path.join(base, 'splits', 'all_splits.csv')
print(f"\nall_splits.csv exists: {os.path.exists(all_splits_path)}")

pseudo_shas = {}
if os.path.exists(all_splits_path):
    import csv
    with open(all_splits_path, 'r', newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for r in reader:
            uid = r.get('UniqueId', '')
            rel_mask = r.get('RelativeMaskPath', '')
            if rel_mask and '_pseudo' in rel_mask:
                abs_mask = os.path.normpath(os.path.join(base, rel_mask))
                if os.path.exists(abs_mask):
                    with open(abs_mask, 'rb') as fh:
                        sha = hashlib.sha256(fh.read()).hexdigest()
                    pseudo_shas[uid] = sha

print(f"193-row _pseudo mask SHAs: {len(pseudo_shas)}")

# Compare
mask_sha_set = set(mask_shas.values())
pseudo_sha_set = set(pseudo_shas.values())
shared = mask_sha_set & pseudo_sha_set
print(f"Mask-to-pseudo SHA overlaps: {len(shared)}")

# Compare mask SHAs to 341-row manifest image SHAs
manifest_path = os.path.join(base, 'annotation_workspace', 'candidate_caries_manifest.csv')
print(f"\n341-row manifest exists: {os.path.exists(manifest_path)}")

manifest_image_shas = {}
if os.path.exists(manifest_path):
    import csv
    with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            image_id = r.get('image_id', '')
            # Try to resolve image path
            abs_path = os.path.normpath(os.path.join(base, 'Dental dataset', 'Pediatric dental disease detection dataset',
                r['image_path'].split('Dental dataset/')[1] if 'Dental dataset/' in r['image_path'] else r['image_path']))
            if os.path.exists(abs_path):
                with open(abs_path, 'rb') as fh:
                    sha = hashlib.sha256(fh.read()).hexdigest()
                manifest_image_shas[image_id] = sha

print(f"341-row manifest image SHAs: {len(manifest_image_shas)}")

# Compare
man_sha_set = set(manifest_image_shas.values())
mask_sha_set2 = set(mask_shas.values())
shared2 = man_sha_set & mask_sha_set2
print(f"Mask-to-manifest SHA overlaps: {len(shared2)}")

# Show a few details
if len(shared2) > 0:
    print("First 5 overlaps:")
    for sha in list(shared2)[:5]:
        print(f"  SHA: {sha[:16]}...")

print("\n" + "=" * 60)
print("GET_REVIEWER_ID_FROM_CONTEXT analysis")
print("=" * 60)

# Read annotation_api.py
api_path = os.path.join(base, 'app', 'annotation_api.py')
print(f"annotation_api.py exists: {os.path.exists(api_path)}")
if os.path.exists(api_path):
    with open(api_path) as f:
        content = f.read()
    
    # Find get_reviewer_id_from_context
    import re
    match = re.search(r'def get_reviewer_id_from_context\(.*?\):', content, re.DOTALL)
    if match:
        print(f"\nFunction signature found:")
        print(f"  {match.group()[:150]}")
    
    # Search for the implementation
    for line in content.split('\n'):
        if 'get_reviewer_id_from_context' in line:
            print(f"  {line.strip()}")

print("\n" + "=" * 60)
print(" dentist_01 AUDIT EVENT DETAILS")
print("=" * 60)

# We already read this: test_candidate_001_audit.jsonl
audit_file = os.path.join(base, 'annotation_workspace', 'review_audit', 'test_candidate_001_audit.jsonl')
print(f"Audit file: {audit_file}")
if os.path.exists(audit_file):
    with open(audit_file) as f:
        content = f.read()
        print(f"  Content: {content}")
else:
    print("NOT FOUND")

print("\n" + "=" * 60)
print("SUMMARY FINDINGS")
print("=" * 60)