import csv
import os

print("=" * 60)
print("INVESTIGATION 1: Dataset Structure Comparison")
print("=" * 60)

# A. Generated P2 split structure (341 rows total)
print("\n=== A. GENERATED P2 SPLIT STRUCTURE ===")
p2_files = {
    'train.csv': 'splits/train.csv',
    'val.csv': 'splits/val.csv', 
    'test.csv': 'splits/test.csv',
    'split_registry.json': 'splits/split_registry.json',
    'candidate_caries_manifest.csv': 'annotation_workspace/candidate_caries_manifest.csv',
}

for name, path in p2_files.items():
    full_path = os.path.join('.', path)
    if os.path.exists(full_path):
        with open(full_path, 'r', newline='', encoding='utf-8-sig') as fh:
            reader = csv.DictReader(fh)
            rows = list(reader)
        
        first_keys = list(rows[0].keys()) if rows else []
        
        print(f"\n  {name}:")
        print(f"    Full path: {os.path.abspath(full_path)}")
        print(f"    Row count: {len(rows)}")
        print(f"    Headers: {first_keys}")
        
        # Unique ID count
        id_col = None
        if 'image_id' in first_keys:
            id_col = 'image_id'
            unique_ids = len(set(r['image_id'] for r in rows))
            print(f"    Unique {id_col}: {unique_ids}")
        elif 'UniqueId' in first_keys:
            id_col = 'UniqueId'
            unique_ids = len(set(r['UniqueId'] for r in rows))
            print(f"    Unique {id_col}: {unique_ids}")
        
        # Class distribution
        if 'class_name' in first_keys:
            classes = {}
            for r in rows:
                c = r['class_name']
                classes[c] = classes.get(c, 0) + 1
            print(f"    Class distribution: {classes}")
        
        # Split distribution
        if 'Split' in first_keys:
            splits = {}
            for r in rows:
                s = r['Split']
                splits[s] = splits.get(s, 0) + 1
            print(f"    Split distribution: {splits}")
        
        # Source path analysis
        if 'image_path' in first_keys:
            print(f"    Has image_path column: YES")
            # Sample first few paths
            for r in rows[:3]:
                print(f"      Sample image_path: {r['image_path'][:80]}")
        
        if 'RelativeImagePath' in first_keys:
            print(f"    Has RelativeImagePath column: YES")
            for r in rows[:3]:
                print(f"      Sample RelativeImagePath: {r['RelativeImagePath'][:80]}")
        
        if 'pixel_mask_path' in first_keys:
            print(f"    Has pixel_mask_path column: YES")
            for r in rows[:3]:
                print(f"      Sample pixel_mask_path: {r['pixel_mask_path'][:80]}")
        
        if 'UniqueId' in first_keys:
            print(f"    Has UniqueId column: YES")
            for r in rows[:3]:
                print(f"      Sample UniqueId: {r['UniqueId'][:50]}")
    else:
        print(f"\n  {name}: NOT FOUND at {full_path}")

print("\n" + "=" * 60)
print("=== B. EXISTING 193-ROW SEGMENTATION STRUCTURE ===")
print("=" * 60)

b_files = {
    'all_splits.csv': 'splits/all_splits.csv',
    'corrected_dataset_manifest.csv': 'splits/corrected_dataset_manifest.csv',
    'train_caries.csv': 'splits/train_caries.csv',
    'val_caries.csv': 'splits/val_caries.csv',
    'test_caries.csv': 'splits/test_caries.csv',
}

for name, path in b_files.items():
    full_path = os.path.join('.', path)
    if os.path.exists(full_path):
        with open(full_path, 'r', newline='', encoding='utf-8-sig') as fh:
            reader = csv.DictReader(fh)
            rows = list(reader)
        
        first_keys = list(rows[0].keys()) if rows else []
        
        print(f"\n  {name}:")
        print(f"    Full path: {os.path.abspath(full_path)}")
        print(f"    Row count: {len(rows)}")
        print(f"    Headers: {first_keys}")
        
        # Unique ID count
        if 'UniqueId' in first_keys:
            unique_ids = len(set(r['UniqueId'] for r in rows))
            print(f"    Unique UniqueId: {unique_ids}")
        
        if 'unique_id' in first_keys:
            unique_ids = len(set(r['unique_id'] for r in rows))
            print(f"    Unique unique_id (lowercase): {unique_ids}")
        
        # Class distribution
        if 'class_name' in first_keys:
            classes = {}
            for r in rows:
                c = r['class_name']
                classes[c] = classes.get(c, 0) + 1
            print(f"    Class distribution: {classes}")
        
        # Split distribution
        if 'Split' in first_keys:
            splits = {}
            for r in rows:
                s = r['Split']
                splits[s] = splits.get(s, 0) + 1
            print(f"    Split distribution: {splits}")
        
        # RelativeImagePath
        if 'RelativeImagePath' in first_keys:
            print(f"    Has RelativeImagePath column: YES")
            for r in rows[:3]:
                print(f"      Sample: {r['RelativeImagePath'][:80]}")
        
        # RelativeMaskPath
        if 'RelativeMaskPath' in first_keys:
            print(f"    Has RelativeMaskPath column: YES")
            for r in rows[:3]:
                print(f"      Sample: {r['RelativeMaskPath'][:80]}")
        
        # unique_id (corrected manifest)
        if 'unique_id' in first_keys:
            print(f"    Has unique_id column: YES")
            for r in rows[:3]:
                print(f"      Sample: {r['unique_id'][:50]}")
        
        # Mask path analysis
        if 'RelativeMaskPath' in first_keys:
            mask_vals = set()
            for r in rows:
                mask_vals.add(r['RelativeMaskPath'])
            print(f"    Unique RelativeMaskPath values (sample): {list(mask_vals)[:5]}")
    else:
        print(f"\n  {name}: NOT FOUND at {full_path}")

print("\n" + "=" * 60)
print("IDENTITY COMPARISON: Do 193-row and 341-row share source images?")
print("=" * 60)

# Now compare image_ids between the two structures
print("\nComparing image_ids between structures...")

# Read P2 train image_ids
with open('splits/train.csv', 'r', newline='', encoding='utf-8-sig') as f:
    p2_train = csv.DictReader(f)
    p2_train_ids = set(r['image_id'] for r in p2_train)

# Read manifest image_ids
with open('annotation_workspace/candidate_caries_manifest.csv', 'r', newline='', encoding='utf-8') as f:
    manifest = csv.DictReader(f)
    manifest_ids = set(r['image_id'] for r in manifest)

# Read all_splits UniqueIds
with open('splits/all_splits.csv', 'r', newline='', encoding='utf-8-sig') as f:
    all_splits = csv.DictReader(f)
    all_splits_ids = set(r['UniqueId'] for r in all_splits)

print(f"  P2 train.csv image_ids: {len(p2_train_ids)}")
print(f"  Manifest image_ids: {len(manifest_ids)}")
print(f"  all_splits.csv UniqueIds: {len(all_splits_ids)}")

# Check overlaps
p2_manifest_overlap = p2_train_ids & manifest_ids
p2_all_overlap = p2_train_ids & all_splits_ids
manifest_all_overlap = manifest_ids & all_splits_ids

print(f"  P2 train ntersect Manifest: {len(p2_manifest_overlap)}")
print(f"  P2 train ntersect all_splits: {len(p2_all_overlap)}")
print(f"  Manifest ntersect all_splits: {len(manifest_all_overlap)}")

# Check if any P2 image_ids are in manifest
print(f"\n  Any P2 train IDs in manifest? {len(p2_manifest_overlap) > 0}")
print(f"  Any P2 train IDs in all_splits? {len(p2_all_overlap) > 0}")
print(f"  Any manifest IDs in all_splits? {len(manifest_all_overlap) > 0}")

if p2_manifest_overlap:
    print(f"  P2 train IDs in manifest (first 5): {list(p2_manifest_overlap)[:5]}")

if manifest_all_overlap:
    print(f"  Manifest IDs in all_splits (first 5): {list(manifest_all_overlap)[:5]}")

if p2_all_overlap:
    print(f"  P2 train IDs in all_splits (first 5): {list(p2_all_overlap)[:5]}")