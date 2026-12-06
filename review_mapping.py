import csv
import os
import json
from collections import Counter
import re

# Read manifest
manifest_path = r'C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv'
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

print("=== Review API Mapping Investigation ===\n")

# 1. startswith vs exact match analysis
print("1. startswith vs exact match analysis:\n")

# Test the startswith matching
uid_safe = "ped_Train_cate2_003"
matching = [r for r in rows if r["image_id"].startswith(uid_safe)]
print(f' startswith("{uid_safe}") matches {len(matching)} records:')
for r in matching[:5]:
    print(f'  {r["image_id"]} | class={r["class_name"]} | split={r["image_id"].startswith("ped_Train_") and "Train" or "Test"}')

# Also test exact match
exact_matching = [r for r in rows if r["image_id"] == uid_safe]
print(f' Exact match ("{uid_safe}") matches {len(exact_matching)} records:')
for r in exact_matching:
    print(f'  {r["image_id"]}')

# Test with a UID that should have multiple matches
print("\n=== Collision test: prefix matches multiple records ===\n")
# Test with prefixes that should match many
test_prefixes = ["ped_Train_cate1", "ped_Test_cate1", "ped_Train_cate2"]
for prefix in test_prefixes:
    matches = [r for r in rows if r["image_id"].startswith(prefix)]
    exact = [r for r in rows if r["image_id"] == prefix]
    print(f'  prefix="{prefix}": startswith={len(matches)} records, exact={len(exact)} records')

# Now let's look at the actual review state attachment
print("\n=== Review state attachment analysis ===\n")

# Check if there are both Train and Test rows
uid = "ped_Train_cate2_003"
matching = [r for r in rows if r["image_id"].startswith(uid)]
statuses = set(r["annotation_status"] for r in matching)
reviewer_statuses = set(r["reviewer_status"] for r in matching)
train_rows = [r for r in matching if r["image_id"].startswith("ped_Train_")]
test_rows = [r for r in matching if r["image_id"].startswith("ped_Test_")]
print(f' UID: {uid}')
print(f' Matching manifest rows: {len(matching)}')
print(f' Annotation statuses: {statuses}')
print(f' Reviewer statuses: {reviewer_statuses}')
print(f' Train rows: {len(train_rows)}')
print(f' Test rows: {len(test_rows)}')

# Test with cate5_010 which has 15 rows
uid_base = "ped_Train_cate5_010"
matching2 = [r for r in rows if r["image_id"].startswith(uid_base)]
statuses2 = set(r["annotation_status"] for r in matching2)
reviewer_statuses2 = set(r["reviewer_status"] for r in matching2)
train_rows2 = [r for r in matching2 if r["image_id"].startswith("ped_Train_")]
test_rows2 = [r for r in matching2 if r["image_id"].startswith("ped_Test_")]
print(f'\n UID base: {uid_base}')
print(f' Matching manifest rows: {len(matching2)}')
print(f' Annotation statuses: {statuses2}')
print(f' Reviewer statuses: {reviewer_statuses2}')
print(f' Train rows: {len(train_rows2)}')
print(f' Test rows: {len(test_rows2)}')

# Check negative control records
print("\n=== Negative control records ===\n")
neg_controls = [r for r in rows if r["class_name"] == "caries_negative_control"]
print(f' Total negative control records: {len(neg_controls)}')
neg_uids = set(r["image_id"] for r in neg_controls)
print(f' Unique negative control UIDs: {len(neg_uids)}')
for nc in neg_controls[:3]:
    print(f'  {nc["image_id"]} | annot_status={nc["annotation_status"]} | reviewer_status={nc["reviewer_status"]} | image_path={nc["image_path"]}')

# Check the review status field values
print("\n=== Reviewer status values distribution ===\n")
reviewer_status_values = set(r["reviewer_status"] for r in rows)
print(f' Unique reviewer_status values: {reviewer_status_values}')
rc_counts = Counter(r["reviewer_status"] for r in rows)
for val, count in rc_counts.most_common():
    print(f'  {val}: {count}')

# annotation_status distribution
print("\n=== Annotation status values distribution ===\n")
annot_status_values = set(r["annotation_status"] for r in rows)
print(f' Unique annotation_status values: {annot_status_values}')
asc_counts = Counter(r["annotation_status"] for r in rows)
for val, count in asc_counts.most_common():
    print(f'  {val}: {count}')

# Check for pending_dental_specialist
print("\n=== pending_dental_specialist records ===\n")
pend = [r for r in rows if r["reviewer_status"] == "pending_dental_specialist"]
print(f' Total pending_dental_specialist: {len(pend)}')
# Check splits
train_pend = [r for r in pend if r["image_id"].startswith("ped_Train_")]
test_pend = [r for r in pend if r["image_id"].startswith("ped_Test_")]
val_pend = [r for r in pend if not r["image_id"].startswith("ped_Train_") and not r["image_id"].startswith("ped_Test_")]
print(f'  Train: {len(train_pend)}')
print(f'  Test: {len(test_pend)}')
print(f'  Val: {len(val_pend)}')

# Check unique_id column in corrected manifest
print("\n=== corrected_dataset_manifest.csv analysis ===\n")
import os
corrected_path = os.path.join(os.getcwd(), 'splits', 'corrected_dataset_manifest.csv')
if os.path.exists(corrected_path):
    with open(corrected_path, 'r', newline='', encoding='utf-8') as f:
        reader2 = csv.DictReader(f)
        corr_rows = list(reader2)
    print(f' Total rows: {len(corr_rows)}')
    print(f' Columns: {list(corr_rows[0].keys()) if corr_rows else "no rows"}')
    print(f' unique_id sample: {corr_rows[0].get("unique_id", "N/A")[:50] if corr_rows else "N/A"}')
    print(f' image_id sample: {corr_rows[0].get("image_id", "N/A")[:50] if corr_rows else "N/A"}')
else:
    print("File does not exist in splits/")

# Check corrected at root
corrected_path2 = os.path.join(os.getcwd(), 'corrected_dataset_manifest.csv')
if os.path.exists(corrected_path2):
    with open(corrected_path2, 'r', newline='', encoding='utf-8') as f:
        reader3 = csv.DictReader(f)
        corr_rows2 = list(reader3)
    print(f'\\nRoot corrected_dataset_manifest.csv Total rows: {len(corr_rows2)}')
    print(f' Root corrected_dataset_manifest.csv Columns: {list(corr_rows2[0].keys()) if corr_rows2 else "no rows"}')
    print(f' Root unique_id sample: {corr_rows2[0].get("unique_id", "N/A")[:50] if corr_rows2 else "N/A"}')
else:
    print("Root corrected_dataset_manifest.csv does not exist")

# Check normalized_manifest.csv
print("\n=== normalized_manifest.csv analysis ===\n")
norm_path = os.path.join(os.getcwd(), 'splits', 'normalized_manifest.csv')
if os.path.exists(norm_path):
    with open(norm_path, 'r', newline='', encoding='utf-8') as f:
        reader4 = csv.DictReader(f)
        norm_rows = list(reader4)
    print(f' Total rows: {len(norm_rows)}')
    print(f' Columns: {list(norm_rows[0].keys()) if norm_rows else "no rows"}')
    print(f' unique_id sample: {norm_rows[0].get("unique_id", "N/A")[:50] if norm_rows else "N/A"}')
    print(f' RelativeImagePath sample: {norm_rows[0].get("RelativeImagePath", "N/A")[:80] if norm_rows else "N/A"}')
    print(f' RelativeMaskPath sample: {norm_rows[0].get("RelativeMaskPath", "N/A")[:80] if norm_rows else "N/A"}')
else:
    print("splits/normalized_manifest.csv does not exist")

# Check all_splits.csv
print("\n=== all_splits.csv analysis ===\n")
allsplits_path = os.path.join(os.getcwd(), 'splits', 'all_splits.csv')
if os.path.exists(allsplits_path):
    with open(allsplits_path, 'r', newline='', encoding='utf-8') as f:
        reader5 = csv.DictReader(f)
        allsplits_rows = list(reader5)
    print(f' Total rows: {len(allsplits_rows)}')
    print(f' Columns: {list(allsplits_rows[0].keys()) if allsplits_rows else "no rows"}')
    print(f' UniqueId sample: {allsplits_rows[0].get("UniqueId", "N/A")[:50] if allsplits_rows else "N/A"}')
    print(f' RelativeImagePath sample: {allsplits_rows[0].get("RelativeImagePath", "N/A")[:80] if allsplits_rows else "N/A"}')
    print(f' RelativeMaskPath sample: {allsplits_rows[0].get("RelativeMaskPath", "N/A")[:80] if allsplits_rows else "N/A"}')
else:
    print("splits/all_splits.csv does not exist")

# Check generated split CSVs
print("\n=== Generated split CSVs analysis ===\n")
for split_name in ["train.csv", "val.csv", "test.csv"]:
    split_path = os.path.join(os.getcwd(), 'splits', split_name)
    if os.path.exists(split_path):
        with open(split_path, 'r', newline='', encoding='utf-8') as f:
            reader6 = csv.DictReader(f)
            split_rows = list(reader6)
        print(f' {split_name}: {len(split_rows)} rows')
        print(f'  Columns: {list(split_rows[0].keys()) if split_rows else "no rows"}')
        # Check if UniqueId exists
        has_unique_id = "UniqueId" in (split_rows[0].keys() if split_rows else [])
        has_image_id = "image_id" in (split_rows[0].keys() if split_rows else [])
        has_relative_image_path = "RelativeImagePath" in (split_rows[0].keys() if split_rows else [])
        has_image_path = "image_path" in (split_rows[0].keys() if split_rows else [])
        has_relative_mask_path = "RelativeMaskPath" in (split_rows[0].keys() if split_rows else [])
        has_pixel_mask_path = "pixel_mask_path" in (split_rows[0].keys() if split_rows else [])
        print(f'  Has UniqueId: {has_unique_id}')
        print(f'  Has image_id: {has_image_id}')
        print(f'  Has RelativeImagePath: {has_relative_image_path}')
        print(f'  Has image_path: {has_image_path}')
        print(f'  Has RelativeMaskPath: {has_relative_mask_path}')
        print(f'  Has pixel_mask_path: {has_pixel_mask_path}')
    else:
        print(f' {split_path} does not exist')