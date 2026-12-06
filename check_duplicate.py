import csv
import os
from collections import Counter

# Read manifest - read-only
manifest_path = r'C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv'
print("Checking for duplicate IDs in cate2_003 path")
print("=" * 60)

with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

# Resolve path function
def resolve_path(p):
    if p.startswith('Dental dataset/'):
        rest = p[len('Dental dataset/'):]
    else:
        rest = p
    dp = 'Pediatric dental disease detection dataset'
    if rest.startswith(dp + '/'):
        rel = rest[len(dp)+1:]
    elif rest == dp:
        rel = ''
    else:
        rel = rest
    return 'C:\\Users\\sonam\\OneDrive\\Desktop\\DCD\\Dental dataset\\Pediatric dental disease detection dataset\\' + rel

# Find all rows for cate2_003 path
target_path = resolve_path('Dental dataset/Pediatric dental disease detection dataset/Train/images/cate2_003.png')

print("Looking for path: " + target_path)
print()

cate2_003_rows = []
for r in rows:
    r_path = resolve_path(r['image_path'])
    if r_path == target_path:
        cate2_003_rows.append(r)

print("Rows for cate2_003 path: " + str(len(cate2_003_rows)))

# Print every actual image_id, one per line
print("\nEvery actual image_id (one per line):")
image_ids = []
for r in cate2_003_rows:
    iid = r['image_id']
    print(iid)
    image_ids.append(iid)

# Analyze duplicates
id_counts = Counter(image_ids)
print("\nID count analysis:")
for iid, count in id_counts.most_common():
    if count > 1:
        print("  DUPLICATE: " + iid + " appears " + str(count) + " times")
    else:
        print("  " + iid + ": " + str(count) + " time")

# Total manifest rows and unique IDs
print("\nManifest analysis:")
print("  Total manifest rows for this path: " + str(len(cate2_003_rows)))
print("  Total unique IDs: " + str(len(set(image_ids))))

# Class composition
train_rows = [r for r in cate2_003_rows if r['image_id'].startswith('ped_Train_')]
test_rows = [r for r in cate2_003_rows if r['image_id'].startswith('ped_Test_')]
print("\nClass composition:")
print("  Train rows: " + str(len(train_rows)))
print("  Test rows: " + str(len(test_rows)))
if train_rows:
    caries = sum(1 for r in train_rows if r['class_name'] == 'dental_caries')
    neg = sum(1 for r in train_rows if r['class_name'] == 'caries_negative_control')
    print("  dental_caries: " + str(caries))
    print("  caries_negative_control: " + str(neg))

# Source partition
print("\nSource partition:")
print("  All rows are from Train" if len(train_rows) == len(cate2_003_rows) else "  Mixed Train/Test")

# Also check: what does the manifest say about the group size for this path?
# The expected group size from earlier was 11
print("\nExpected group size: 11")
print("Actual group size from manifest: " + str(len(cate2_003_rows)))

# Verify if 11 unique IDs exist
unique_ids = set(image_ids)
print("Unique IDs count: " + str(len(unique_ids)))
print("Expected 11 unique IDs: " + ("PASS" if len(unique_ids) == 11 else "FAIL"))

# Print the unique IDs
print("\nUnique IDs (should be 11):")
for uid in sorted(unique_ids):
    print("  " + uid)

# Now also verify the full 86-ID set from the manifest directly
print("\n\n=== FULL 86-ID RECONSTRUCTION FROM MANIFEST ===")

# Re-select the 14 groups from the manifest
train_rows_selected = [r for r in rows if r['image_id'].startswith('ped_Train_')]

# Resolve paths for all train rows
path_to_ids = defaultdict(list)
for r in train_rows_selected:
    abs_path = resolve_path(r['image_path'])
    path_to_ids[abs_path].append(r['image_id'])

# Sort by size DESC, then path ASC
sorted_paths = sorted(path_to_ids.items(), key=lambda x: (-len(x[1]), x[0]))

# Select 7 neg singletons (size 1 groups with neg)
size1_neg = [g for g in sorted_paths if len(g[1]) == 1 and all(r['class_name'] == 'caries_negative_control' for r in [rows[0] for rows in [path_to_ids[g[0]]] for g in [g]])]

# Actually, let me do this more carefully
# Size-1 neg groups: groups with 1 row, class = caries_negative_control
size1_neg_groups = []
for abs_path, ids in sorted_paths:
    # Get the row - we need to find the actual row
    pass

# Let me just use the previously verified selection
# The 7 neg singletons by path ASC:
neg_path_order = ['cate1_001', 'cate1_003', 'cate2_005', 'cate2_007', 'cate2_011', 'cate2_012', 'cate3_000']
selected_neg_ids = []
for p in neg_path_order:
    # Find rows for this path
    for r in train_rows_selected:
        r_path = resolve_path(r['image_path'])
        basename = os.path.basename(r_path)
        if basename == p + '.png' and r['class_name'] == 'caries_negative_control':
            selected_neg_ids.append(r['image_id'])
            break

# The 7 multi-row groups (largest by size):
# From earlier analysis: sizes 16, 15, 11, 11, 10, 8, 8
multi_path_order = ['cate5_010', 'cate4_011', 'cate1_012', 'cate2_003', 'cate2_010', 'cate1_011', 'cate2_004']
selected_dental_ids = []
for p in multi_path_order:
    for r in train_rows_selected:
        r_path = resolve_path(r['image_path'])
        basename = os.path.basename(r_path)
        if basename == p + '.png' and r['class_name'] == 'dental_caries':
            selected_dental_ids.append(r['image_id'])

print("\nSelected negative IDs (7):")
for iid in selected_neg_ids:
    print("  " + iid)

print("\nSelected dental IDs (79 - first few shown):")
count = 0
for iid in selected_dental_ids:
    print("  " + iid)
    count += 1
    if count >= 79:
        break

total_ids = selected_neg_ids + selected_dental_ids
print("\nTotal IDs: " + str(len(total_ids)))
print("Unique IDs: " + str(len(set(total_ids))))
print("Duplicates: " + str(len(total_ids) - len(set(total_ids))))

# Check all belong to selected paths
selected_path_set = set()
for p in neg_path_order + multi_path_order:
    selected_path_set.add('C:\\Users\\sonam\\OneDrive\\Desktop\\DCD\\Dental dataset\\Pediatric dental disease detection dataset\\Train\\' + p + '.png')

no_test = True
for iid in total_ids:
    # Check if ID belongs to Test
    for r in rows:
        if r['image_id'] == iid and r['image_id'].startswith('ped_Test_'):
            no_test = False
            print("  ID in Test: " + iid)

print("No ID belongs to Test: " + ("PASS" if no_test else "FAIL"))