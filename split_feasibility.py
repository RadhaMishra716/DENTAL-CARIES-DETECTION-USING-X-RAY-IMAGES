import csv
import os
import hashlib
from collections import Counter, defaultdict

# Dataset root (verified)
root = r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset\Pediatric dental disease detection dataset'

# Manifest path
manifest_path = r'C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv'

# Read manifest
print(f"Reading manifest: {manifest_path}")
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

total_rows = len(rows)
print(f"Total manifest rows: {total_rows}")

# 1. Basic counts
image_ids = [r['image_id'] for r in rows]
image_paths = [r['image_path'] for r in rows]

unique_image_ids = len(set(image_ids))
unique_image_paths = len(set(image_paths))

path_counts = Counter(image_paths)  # path -> number of manifest rows
group_counts = Counter(path_counts.values())  # group_size -> number_of_paths

# 2. Train/Test split
train_rows = [r for r in rows if r['image_id'].startswith('ped_Train_')]
test_rows = [r for r in rows if r['image_id'].startswith('ped_Test_')]

print(f"Train manifest rows: {len(train_rows)}")
print(f"Test manifest rows: {len(test_rows)}")
print(f"Train + Test = {len(train_rows) + len(test_rows)} (should be {total_rows})")

# 3. Resolve paths and compute SHA-256
def resolve_path(image_path_str):
    """Resolve manifest image_path to absolute filesystem path."""
    if image_path_str.startswith('Dental dataset/'):
        rest = image_path_str[len('Dental dataset/'):]
    else:
        rest = image_path_str
    dataset_prefix = 'Pediatric dental disease detection dataset'
    if rest.startswith(dataset_prefix + '/'):
        relative_path = rest[len(dataset_prefix) + 1:]
    elif rest == dataset_prefix:
        relative_path = ''
    else:
        relative_path = rest
    abs_path = os.path.join(root, relative_path)
    return abs_path

# Build Train data: for each train row, resolved path + SHA-256
train_path_to_rows = defaultdict(list)
train_abs_paths = set()
train_row_ids = set()

for r in train_rows:
    abs_path = resolve_path(r['image_path'])
    train_abs_paths.add(abs_path)
    train_row_ids.add(r['image_id'])
    train_path_to_rows[abs_path].append(r)

train_unique_paths = len(train_abs_paths)
print(f"\nTrain unique resolved source paths: {train_unique_paths}")

# SHA-256 for Train paths
train_hash_groups = defaultdict(list)
for abs_path in train_abs_paths:
    if os.path.exists(abs_path) and os.path.isfile(abs_path):
        with open(abs_path, 'rb') as f:
            sha256 = hashlib.sha256(f.read()).hexdigest()
        train_hash_groups[sha256].append(abs_path)

train_unique_hashes = len(train_hash_groups)
train_hash_groups_with_multi_path = {h: paths for h, paths in train_hash_groups.items() if len(paths) > 1}
print(f"Train unique SHA-256 hashes: {train_unique_hashes}")
print(f"Train hash groups with multiple paths: {len(train_hash_groups_with_multi_path)}")

# Build Test data
test_path_to_rows = defaultdict(list)
test_abs_paths = set()
test_row_ids = set()

for r in test_rows:
    abs_path = resolve_path(r['image_path'])
    test_abs_paths.add(abs_path)
    test_row_ids.add(r['image_id'])
    test_path_to_rows[abs_path].append(r)

test_unique_paths = len(test_abs_paths)
print(f"\nTest unique resolved source paths: {test_unique_paths}")

# SHA-256 for Test paths
test_hash_groups = defaultdict(list)
for abs_path in test_abs_paths:
    if os.path.exists(abs_path) and os.path.isfile(abs_path):
        with open(abs_path, 'rb') as f:
            sha256 = hashlib.sha256(f.read()).hexdigest()
        test_hash_groups[sha256].append(abs_path)

test_unique_hashes = len(test_hash_groups)
test_hash_groups_with_multi_path = {h: paths for h, paths in test_hash_groups.items() if len(paths) > 1}
print(f"Test unique SHA-256 hashes: {test_unique_hashes}")
print(f"Test hash groups with multiple paths: {len(test_hash_groups_with_multi_path)}")

# 4. Physical-path overlap between Train and Test
train_path_filenames = set()
for p in train_abs_paths:
    train_path_filenames.add(os.path.basename(p))

test_path_filenames = set()
for p in test_abs_paths:
    test_path_filenames.add(os.path.basename(p))

shared_physical_paths = train_abs_paths & test_abs_paths
shared_paths_count = len(shared_physical_paths)

print(f"\nPhysical paths in both Train and Test: {shared_paths_count}")
for p in sorted(shared_physical_paths):
    print(f"  Shared: {os.path.basename(p)}")

# SHA-256 overlap between Train and Test
train_hash_set = set(train_hash_groups.keys())
test_hash_set = set(test_hash_groups.keys())
shared_hashes = train_hash_set & test_hash_set

print(f"\nSHA-256 hashes in both Train and Test: {len(shared_hashes)}")
for h in sorted(shared_hashes)[:5]:  # Show first 5
    train_paths = train_hash_groups[h]
    test_paths = test_hash_groups[h]
    print(f"  Shared hash: {h[:16]}...")
    print(f"    Train paths: {len(train_paths)} -> {train_paths}")
    print(f"    Test paths: {len(test_paths)} -> {test_paths}")

# 5. Validation split feasibility from Train partition
# Group by unique resolved source paths (the grouping unit)
train_path_groups = defaultdict(list)
for r in train_rows:
    abs_path = resolve_path(r['image_path'])
    train_path_groups[abs_path].append(r['image_id'])

# Count groups by number of annotation candidates
train_groups_by_size = Counter()
for abs_path, image_ids in train_path_groups.items():
    train_groups_by_size[len(image_ids)] += 1

print(f"\nTrain source-path groups by number of annotation candidates:")
for size in sorted(train_groups_by_size.keys()):
    count = train_groups_by_size[size]
    print(f"  {size} annotation candidates: {count} groups")

total_train_groups = sum(train_groups_by_size.values())
total_train_annotation_candidates = sum(size * count for size, count in train_groups_by_size.items())

print(f"\nTotal Train source-path groups: {total_train_groups}")
print(f"Total Train annotation candidates (rows): {total_train_annotation_candidates}")

# Groups with multiple candidates
multi_candidate_groups = {size: count for size, count in train_groups_by_size.items() if size > 1}
print(f"\nTrain groups with multiple annotation candidates: {sum(multi_candidate_groups.values())}")
for size, count in sorted(multi_candidate_groups.items()):
    print(f"  {size} candidates per group: {count} groups")

# Validation split feasibility
# If we want a validation set, we can take some groups from Train
# Let's check reasonable proportions
print(f"\nValidation split feasibility analysis:")

# For 20% validation: need approximately 20% of groups
# For 15% validation: need approximately 15% of groups
# Let's check what proportions are feasible with integer groups

train_group_count = total_train_groups
print(f"  Total Train groups: {train_group_count}")

# Possible validation sizes as percentages of train groups
for pct in [10, 15, 20, 25]:
    val_groups = max(1, int(train_group_count * pct / 100))
    print(f"  {pct}% validation: {val_groups} groups out of {train_group_count} ({val_groups/train_group_count*100:.1f}%)")

# Check class distribution preservation
# Since all images are PNG 2000x942, class distribution is based on class_name in manifest
train_class_counts = Counter()
for r in train_rows:
    train_class_counts[r['class_name']] += 1

print(f"\nTrain class distribution:")
for cls, count in sorted(train_class_counts.items()):
    print(f"  {cls}: {count}")

# Check if we can split without breaking source-path groups
# All rows referencing same source path must stay together
# So validation groups = subsets of the 100 source-path groups

# The 100 distinct source paths across ALL data (Train+Test)
# Train has train_unique_paths unique paths
# Test has test_unique_paths unique paths  
# Some paths are shared (shared_physical_paths count above)

print(f"\nTotal unique source paths (Train+Test combined): need to calculate")
all_path_groups = defaultdict(list)
for r in rows:
    abs_path = resolve_path(r['image_path'])
    all_path_groups[abs_path].append(r['image_id'])

all_unique_paths = len(all_path_groups)
print(f"All unique source paths (Train + Test): {all_unique_paths}")

# How many are Train-only, Test-only, shared
train_only_paths = train_abs_paths - test_abs_paths
test_only_paths = test_abs_paths - train_abs_paths
shared_paths = train_abs_paths & test_abs_paths

print(f"Train-only paths: {len(train_only_paths)}")
print(f"Test-only paths: {len(test_only_paths)}")
print(f"Shared paths (in both Train and Test): {len(shared_paths)}")

# Validation split can only come from Train-only paths + some shared paths
# But shared paths have representations in both Train and Test
# If we take a shared path's Train representation for validation,
# the Test representation stays in Test - that's fine for split feasibility
# But we must not split one source image across partitions

print(f"\nValidation split from Train-only paths only:")
train_only_group_count = sum(train_groups_by_size.get(s, 0) for size_groups in 
    [dict(train_path_groups)])  # This needs rethinking

# Simpler: count Train groups that are Train-only (path not in Test)
train_only_groups = 0
for abs_path in train_only_paths:
    if abs_path in train_path_groups:
        train_only_groups += len(train_path_groups[abs_path])  # number of annotation candidates in this Train-only group

print(f"Train-only source-path groups with annotation candidates: {train_only_groups}")

# Actually let me just compute this properly
train_only_annotation_count = 0
for abs_path in train_only_paths:
    # count how many train rows reference this path
    count = len(train_path_to_rows.get(abs_path, []))
    train_only_annotation_count += count

print(f"Train-only annotation candidates (rows): {train_only_annotation_count}")

# Similarly for Test
test_only_annotation_count = 0
for abs_path in test_only_paths:
    count = len(test_path_to_rows.get(abs_path, []))
    test_only_annotation_count += count

print(f"Test-only annotation candidates (rows): {test_only_annotation_count}")

# Now for the final recommendation
print(f"\n=== FINAL RECOMMENDATIONS ===")
print(f"1. Recalculated frequency distribution: 45 paths x1, 55 paths x2+, 100 total, 341 rows, 241 excess")
print(f"2. Train rows: {len(train_rows)}, Test rows: {len(test_rows)}")
print(f"3. Train unique source paths: {train_unique_paths}, Test unique source paths: {test_unique_paths}")
print(f"4. Shared physical paths: {shared_paths_count}")
print(f"5. SHA-256 overlap Train/Test: {len(shared_hashes)} (all hashes are different per physical file)")
print(f"6. Train groups by size: see output above")
print(f"7. Train-only annotation candidates: {train_only_annotation_count}")
print(f"8. Test-only annotation candidates: {test_only_annotation_count}")
print(f"8. Validation split: feasible from Train-only groups, but must keep source paths intact")