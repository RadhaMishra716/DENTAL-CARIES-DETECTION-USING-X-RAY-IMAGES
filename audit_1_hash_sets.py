import csv
import os
import hashlib
from collections import defaultdict

print("=" * 60)
print("AUDIT 1: SHA-256 Set Arithmetic")
print("=" * 60)

PROJECT_ROOT = os.path.normpath('C:\\Users\\sonam\\OneDrive\\Desktop\\DCD')

def resolve_path(image_path):
    if not image_path:
        return None
    abs_path = os.path.normpath(os.path.join(PROJECT_ROOT, image_path))
    return abs_path

# ---- A. 341-Row P2 Dataset ----
print("\n\n=== A. 341-Row P2 Dataset (candidate_caries_manifest.csv) ===")

manifest_path = 'annotation_workspace/candidate_caries_manifest.csv'
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    manifest_rows = list(csv.DictReader(f))

resolved_paths = {}
sha256_hashes = {}
for r in manifest_rows:
    image_id = r['image_id']
    abs_path = resolve_path(r['image_path'])
    if abs_path and os.path.exists(abs_path):
        with open(abs_path, 'rb') as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        resolved_paths[image_id] = abs_path
        sha256_hashes[image_id] = sha
    else:
        abs_path2 = os.path.normpath(os.path.join(PROJECT_ROOT, r['image_path']))
        if abs_path2 and os.path.exists(abs_path2):
            with open(abs_path2, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            resolved_paths[image_id] = abs_path2
            sha256_hashes[image_id] = sha

total_341 = len(manifest_rows)
unique_paths_341 = len(set(resolved_paths.values())) if resolved_paths else 0
unique_hashes_341 = len(set(sha256_hashes.values())) if sha256_hashes else 0

hash_counts_341 = {}
for h in sha256_hashes.values():
    hash_counts_341[h] = hash_counts_341.get(h, 0) + 1
dup_hashes_341 = {h: c for h, c in hash_counts_341.items() if c > 1}

print(f"Total rows: {total_341}")
print(f"Successfully resolved files: {len(resolved_paths)}")
print(f"Unique resolved paths: {unique_paths_341}")
print(f"Unique SHA-256 hashes: {unique_hashes_341}")
print(f"Duplicate hashes within dataset: {len(dup_hashes_341)} (rows with same hash as another row)")
print(f"NO duplicate hashes: {len(dup_hashes_341) == 0}")

# ---- B. 193-Row Segmentation Dataset ----
print("\n\n=== B. 193-Row Segmentation Dataset (all_splits.csv) ===")

allsplits_path = 'splits/all_splits.csv'
with open(allsplits_path, 'r', newline='', encoding='utf-8-sig') as f:
    all_splits_rows = list(csv.DictReader(f))

resolved_paths_193 = {}
sha256_hashes_193 = {}
for r in all_splits_rows:
    unique_id = r['UniqueId']
    abs_path = resolve_path(r['RelativeImagePath'])
    if abs_path and os.path.exists(abs_path):
        with open(abs_path, 'rb') as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        resolved_paths_193[unique_id] = abs_path
        sha256_hashes_193[unique_id] = sha
    else:
        abs_path2 = os.path.normpath(os.path.join(PROJECT_ROOT, r['RelativeImagePath']))
        if abs_path2 and os.path.exists(abs_path2):
            with open(abs_path2, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            resolved_paths_193[unique_id] = abs_path2
            sha256_hashes_193[unique_id] = sha

total_193 = len(all_splits_rows)
unique_paths_193 = len(set(resolved_paths_193.values())) if resolved_paths_193 else 0
unique_hashes_193 = len(set(sha256_hashes_193.values())) if sha256_hashes_193 else 0

hash_counts_193 = {}
for h in sha256_hashes_193.values():
    hash_counts_193[h] = hash_counts_193.get(h, 0) + 1
dup_hashes_193 = {h: c for h, c in hash_counts_193.items() if c > 1}

print(f"Total rows: {total_193}")
print(f"Successfully resolved files: {len(resolved_paths_193)}")
print(f"Unique resolved paths: {unique_paths_193}")
print(f"Unique SHA-256 hashes: {unique_hashes_193}")
print(f"Duplicate hashes within dataset: {len(dup_hashes_193)}")
print(f"NO duplicate hashes: {len(dup_hashes_193) == 0}")

# ---- C. Set Arithmetic ----
print("\n\n=== C. SHA-256 Set Arithmetic ===")

set_341 = set(sha256_hashes.values())
set_193 = set(sha256_hashes_193.values())

shared_hashes = set_341 & set_193
p2_exclusive_hashes = set_341 - set_193
seg_exclusive_hashes = set_193 - set_341

print(f"P2 unique SHA-256 hashes: {unique_hashes_341}")
print(f"Segmentation unique SHA-256 hashes: {unique_hashes_193}")
print(f"Shared SHA-256 hashes: {len(shared_hashes)}")
print(f"P2-exclusive SHA-256 hashes: {len(p2_exclusive_hashes)}")
print(f"Segmentation-exclusive SHA-256 hashes: {len(seg_exclusive_hashes)}")

# Verify set equations
p2_lhs = len(shared_hashes) + len(p2_exclusive_hashes)
p2_rhs = unique_hashes_341
seg_lhs = len(shared_hashes) + len(seg_exclusive_hashes)
seg_rhs = unique_hashes_193

print(f"P2 equation: {len(shared_hashes)} + {len(p2_exclusive_hashes)} = {p2_lhs} (expected {p2_rhs}) → {'PASS' if p2_lhs == p2_rhs else 'FAIL'}")
print(f"Seg equation: {len(shared_hashes)} + {len(seg_exclusive_hashes)} = {seg_lhs} (expected {seg_rhs}) → {'PASS' if seg_lhs == seg_rhs else 'FAIL'}")
print(f"Segmentation-exclusive = 93: {'YES' if len(seg_exclusive_hashes) == 93 else 'NO'}")

# ---- D. P2 Train/Test Hash Overlap ----
print("\n\n=== D. P2 Train/Test SHA-256 Hash Overlap ===")

import json
with open('splits/split_registry.json', 'r', encoding='utf-8') as f:
    registry = json.load(f)

train_ids = set()
val_ids = set()
test_ids = set()

for entry in registry.get('assignment_details', []):
    aid = entry['image_id']
    ap = entry['assigned_partition']
    if ap == 'Train':
        train_ids.add(aid)
    elif ap == 'Val':
        val_ids.add(aid)
    elif ap == 'Test':
        test_ids.add(aid)

print(f"P2 Train IDs from registry: {len(train_ids)}")
print(f"P2 Val IDs from registry: {len(val_ids)}")
print(f"P2 Test IDs from registry: {len(test_ids)}")
print(f"Total: {len(train_ids) + len(val_ids) + len(test_ids)}")

train_hashes = set()
for image_id in train_ids:
    if image_id in sha256_hashes:
        train_hashes.add(sha256_hashes[image_id])

val_hashes = set()
for image_id in val_ids:
    if image_id in sha256_hashes:
        val_hashes.add(sha256_hashes[image_id])

test_hashes = set()
for image_id in test_ids:
    if image_id in sha256_hashes:
        test_hashes.add(sha256_hashes[image_id])

print(f"\nP2 Train unique hashes: {len(train_hashes)}")
print(f"P2 Val unique hashes: {len(val_hashes)}")
print(f"P2 Test unique hashes: {len(test_hashes)}")

train_val_shared = train_hashes & val_hashes
train_test_shared = train_hashes & test_hashes
val_test_shared = val_hashes & test_hashes

print(f"\nP2 Train ∩ Val shared hashes: {len(train_val_shared)}")
print(f"P2 Train ∩ Test shared hashes: {len(train_test_shared)}")
print(f"P2 Val ∩ Test shared hashes: {len(val_test_shared)}")

# Detailed breakdown
train_only = train_hashes - val_hashes - test_hashes
val_only = val_hashes - train_hashes - test_hashes
test_only = test_hashes - train_hashes - val_hashes
train_val_only = train_hashes & val_hashes - test_hashes
train_test_only = train_hashes & test_hashes - val_hashes
val_test_only = val_hashes & test_hashes - train_hashes
all_three = train_hashes & val_hashes & test_hashes

print(f"\nTrain-only (not Val, not Test): {len(train_only)}")
print(f"Val-only (not Train, not Test): {len(val_only)}")
print(f"Test-only (not Train, not Val): {len(test_only)}")
print(f"Train ∩ Val only (not Test): {len(train_val_only)}")
print(f"Train ∩ Test only (not Val): {len(train_test_only)}")
print(f"Val ∩ Test only (not Train): {len(val_test_only)}")
print(f"Shared by all 3 partitions: {len(all_three)}")

# Summary table - avoid Unicode arrows
print(f"\n=== P2 Partition Hash Summary ===")
print(f"Train: {len(train_hashes)} unique hashes")
print(f"Val: {len(val_hashes)} unique hashes")
print(f"Test: {len(test_hashes)} unique hashes")
print(f"Train ∩ Val: {len(train_hashes & val_hashes)}")
print(f"Train ∩ Test: {len(train_hashes & test_hashes)}")
print(f"Val ∩ Test: {len(val_hashes & test_hashes)}")
print(f"Train ∩ Val ∩ Test: {len(all_three)}")
u_total = len(train_hashes | val_hashes | test_hashes)
print(f"Train ∪ Val ∪ Test total unique: {u_total}")

# ---- E. Per-Partition Hash Counts ----
print("\n\n=== E. Per-Partition Hash Counts ===")
print(f"Train: {len(train_hashes)} unique hashes")
print(f"Val: {len(val_hashes)} unique hashes")
print(f"Test: {len(test_hashes)} unique hashes")

# ---- F. 193-Row Partition Hashes ----
print("\n\n=== F. 193-Row Partition Analysis ===")
splits_193 = set()
for r in all_splits_rows:
    splits_193.add(r['Split'])
print(f"193-row splits: {splits_193}")

for split in sorted(splits_193):
    count = sum(1 for r in all_splits_rows if r['Split'] == split)
    print(f"  {split}: {count} rows")

split_hashes = defaultdict(set)
for r in all_splits_rows:
    uid = r['UniqueId']
    if uid in sha256_hashes_193:
        split_hashes[r['Split']].add(sha256_hashes_193[uid])

for split in sorted(split_hashes.keys()):
    print(f"{split}: {len(split_hashes[split])} unique hashes")

print("\n" + "=" * 60)
print("AUDIT 1 COMPLETE - SHA-256 Set Arithmetic")
print("=" * 60)