import csv
import os

print("=" * 60)
print("INVESTIGATION 4: DATASET LOADER COMPATIBILITY")
print("=" * 60)

# Inspect dataset.py
print("\n=== src/data/dataset.py ===")
with open('src/data/dataset.py', 'r', encoding='utf-8') as f:
    content = f.read()
print(content[:2000])

# Inspect train.py
print("\n\n=== src/train.py ===")
with open('src/train.py', 'r', encoding='utf-8') as f:
    content = f.read()
print(content[:2000])

# Inspect evaluate.py if exists
print("\n\n=== src/evaluate.py ===")
if os.path.exists('src/evaluate.py'):
    with open('src/evaluate.py', 'r', encoding='utf-8') as f:
        content = f.read()
    print(content[:2000])
else:
    print("Not found")

# Check DentalCariesDataset required columns
print("\n\n=== Required columns analysis ===")
# From the earlier investigation, DentalCariesDataset requires:
# - UniqueId (uppercase)
# - RelativeImagePath 
# - RelativeMaskPath

# Generated split CSVs columns
print("\n=== Generated split CSVs (341-row structure) ===")
for split in ['train.csv', 'val.csv', 'test.csv']:
    path = os.path.join('splits', split)
    if os.path.exists(path):
        with open(path, 'r', newline='', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        first_keys = list(rows[0].keys()) if rows else []
        has_unique_id = 'UniqueId' in first_keys
        has_image_id = 'image_id' in first_keys
        has_relative_image_path = 'RelativeImagePath' in first_keys
        has_image_path = 'image_path' in first_keys
        has_relative_mask_path = 'RelativeMaskPath' in first_keys
        has_pixel_mask_path = 'pixel_mask_path' in first_keys
        
        print(f"\n{split} ({len(rows)} rows):")
        print(f"  UniqueId: {has_unique_id}")
        print(f"  image_id: {has_image_id}")
        print(f"  RelativeImagePath: {has_relative_image_path}")
        print(f"  image_path: {has_image_path}")
        print(f"  RelativeMaskPath: {has_relative_mask_path}")
        print(f"  pixel_mask_path: {has_pixel_mask_path}")

# 193-row structure CSVs
print("\n=== 193-row structure CSVs ===")
for csv_name in ['all_splits.csv', 'train_caries.csv', 'val_caries.csv', 'test_cares.csv']:
    path = os.path.join('splits', csv_name)
    if os.path.exists(path):
        with open(path, 'r', newline='', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        first_keys = list(rows[0].keys()) if rows else []
        has_unique_id = 'UniqueId' in first_keys
        has_relative_image_path = 'RelativeImagePath' in first_keys
        has_relative_mask_path = 'RelativeMaskPath' in first_keys
        
        print(f"\n{csv_name} ({len(rows)} rows):")
        print(f"  UniqueId: {has_unique_id}")
        print(f"  RelativeImagePath: {has_relative_image_path}")
        print(f"  RelativeMaskPath: {has_relative_mask_path}")
        
        # Show sample values
        if rows:
            print(f"  Sample UniqueId: {rows[0]['UniqueId'][:50]}")
            print(f"  Sample RelativeImagePath: {rows[0]['RelativeImagePath'][:80]}")
            print(f"  Sample RelativeMaskPath: {rows[0]['RelativeMaskPath'][:80]}")

# Check split handling
print("\n\n=== Split handling analysis ===")
# From split_registry.json
import json
with open('splits/split_registry.json', 'r', encoding='utf-8') as f:
    registry = json.load(f)

print(f"split_version: {registry.get('split_version')}")
print(f"deterministic_selection_rule: {registry.get('deterministic_selection_rule')}")
print(f"grouping_key: {registry.get('grouping_key')}")
print(f"path_normalization_policy: {registry.get('path_normalization_policy')}")

train_stats = registry.get('train', {})
val_stats = registry.get('val', {})
test_stats = registry.get('test', {})

print(f"\nTrain: group_count={train_stats.get('group_count')}, row_count={train_stats.get('row_count')}")
print(f"Val: group_count={val_stats.get('group_count')}, row_count={val_stats.get('row_count')}")
print(f"Test: group_count={test_stats.get('group_count')}, row_count={test_stats.get('row_count')}")

print(f"\ntest_immutability: {registry.get('test_immutability')}")

# Check if generated splits can be made compatible
print("\n=== Compatibility assessment ===")
print("\nGenerated 341-row splits (train/val/test CSVs):")
print("  Columns: image_id, image_path, source_dataset, source_annotation,")
print("           class_name, bbox_coordinates, pixel_mask_path,")
print("           annotation_status, reviewer_status, notes")
print("  Required by DentalCariesDataset: UniqueId, RelativeImagePath, RelativeMaskPath")
print("  Mapping needed: image_id -> UniqueId, image_path -> RelativeImagePath,")
print("                   pixel_mask_path -> RelativeMaskPath")
print("  Candidate IDs preserved in image_id column")
print("  Review eligibility metadata in reviewer_status column")
print("  Split info in separate CSV files (train/val/test)")

print("\n193-row structure (all_splits.csv + train_cares/val_cares/test_cares):")
print("  Columns: UniqueId, SourceFolder, ImageFileName, RelativeImagePath,")
print("           RelativeMaskPath, MD5, Width, Height, MaskCariesPixels, CocoAnns, Split")
print("  Directly compatible with DentalCariesDataset")
print("  Caries-positive only (excludes negative controls from training)")
print("  Negative controls exist separately with verified_non_caries status")

print("\n=== Integration recommendation ===")
print("Option 1: Use normalized_manifest.csv (3 columns) + provenance split CSVs")
print("  - normalized_manifest.csv: UniqueId, RelativeImagePath, RelativeMaskPath")
print("  - train/val/test.csv: provenance records with rich metadata")
print("  - Loader reads normalized_manifest.csv for data loading")
print("  - Split filtering done externally or via Split column")
print()
print("Option 2: Remap generated split CSVs to 3 required columns")
print("  - Generate train/val/test CSVs with UniqueId, RelativeImagePath, RelativeMaskPath")
print("  - lose candidate ID granularity in the CSV consumed by loader")
print("  - Provenance metadata retained in separate records")
print()
print("Option 3: Keep both manifest types separate")
print("  - 193-row structure: for loader consumption (caries-positive only)")
print("  - 341-row P2 structure: for review/eligibility workflow")
print("  - explicit split mapping required between the two")