import csv
import os
from collections import defaultdict

# Read manifest - read-only
manifest_path = r'C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv'
print("Enumerating all 86 validation image IDs literally from manifest")
print("=" * 60)

with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

train_rows = [r for r in rows if r['image_id'].startswith('ped_Train_')]
test_rows = [r for r in rows if r['image_id'].startswith('ped_Test_')]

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

# Group train rows by resolved source path
path_to_rows = defaultdict(list)
for r in train_rows:
    abs_path = resolve_path(r['image_path'])
    path_to_rows[abs_path].append(r)

# Build group stats
group_stats = []
for abs_path, rows_in_group in path_to_rows.items():
    group_size = len(rows_in_group)
    caries = sum(1 for r in rows_in_group if r['class_name'] == 'dental_caries')
    neg = sum(1 for r in rows_in_group if r['class_name'] == 'caries_negative_control')
    image_ids = [r['image_id'] for r in rows_in_group]
    group_stats.append({
        'group_size': group_size,
        'caries': caries,
        'neg': neg,
        'abs_path': abs_path,
        'image_ids': image_ids
    })

# Sort by size DESC, then path ASC
group_stats.sort(key=lambda x: (-x['group_size'], x['abs_path']))

# Categorize
size1_neg_groups = [g for g in group_stats if g['group_size'] == 1 and g['neg'] > 0 and g['caries'] == 0]
size1_caries_groups = [g for g in group_stats if g['group_size'] == 1 and g['caries'] > 0 and g['neg'] == 0]
multi_row = [g for g in group_stats if g['group_size'] >= 2]

# Sort size-1 neg by path ASC
size1_neg_groups.sort(key=lambda x: x['abs_path'])

# Select 7 neg singletons (first 7 by path ASC)
selected_neg = size1_neg_groups[:7]

# Select 7 largest multi-row groups (first 7 by size DESC)
selected_multi = multi_row[:7]

print("\n=== 1. SEVEN NEGATIVE SINGLETON IDs (one per line) ===")
all_neg_ids = []
for g in selected_neg:
    for iid in g['image_ids']:
        print(iid)
        all_neg_ids.append(iid)

print("\n=== 2. SEVENTY-NINE DENTAL IDs (grouped by source path, one per line) ===")
all_dental_ids = []
path_order = ['cate5_010', 'cate4_011', 'cate1_012', 'cate2_003', 'cate2_010', 'cate1_011', 'cate2_004']

for target_path in path_order:
    # Find the matching multi-row group
    for g in selected_multi:
        # Extract path basename for matching
        basename = os.path.basename(g['abs_path'])
        if basename == target_path + '.png':
            for iid in g['image_ids']:
                print(iid)
                all_dental_ids.append(iid)
            break

# Verify counts
print("\n=== 3. AUTOMATED CHECKS ===")
print("  Total IDs printed: " + str(len(all_neg_ids) + len(all_dental_ids)))
print("  Negative IDs: " + str(len(all_neg_ids)) + " (expected 7)")
print("  Dental IDs: " + str(len(all_dental_ids)) + " (expected 79)")
print("  Total: " + str(len(all_neg_ids) + len(all_dental_ids)) + " (expected 86)")
print("  Unique IDs: " + str(len(set(all_neg_ids + all_dental_ids))))
print("  Exactly 86 unique IDs: " + ("PASS" if len(set(all_neg_ids + all_dental_ids)) == 86 else "FAIL"))
print("  Exactly 7 negative IDs: " + ("PASS" if len(all_neg_ids) == 7 else "FAIL"))
print("  Exactly 79 dental IDs: " + ("PASS" if len(all_dental_ids) == 79 else "FAIL"))
print("  All IDs in manifest: " + str(all_neg_ids + all_dental_ids))

# Check that all IDs belong to the 14 selected validation paths
selected_paths = set()
for g in selected_neg + selected_multi:
    selected_paths.add(g['abs_path'])

# For each ID, verify it belongs to a selected path
id_to_path = {}
for r in train_rows:
    abs_path = resolve_path(r['image_path'])
    if abs_path in selected_paths:
        id_to_path[r['image_id']] = abs_path

all_valid = True
for iid in all_neg_ids + all_dental_ids:
    if iid not in id_to_path:
        print("  ID NOT found in selected paths: " + iid)
        all_valid = False

print("  All IDs belong to selected validation paths: " + ("PASS" if all_valid else "FAIL"))

# Check no ID belongs to Test
test_ids = set()
for r in test_rows:
    test_ids.add(r['image_id'])

no_test_ids = True
for iid in all_neg_ids + all_dental_ids:
    if iid in test_ids:
        print("  ID belongs to Test: " + iid)
        no_test_ids = False

print("  No selected ID belongs to Test: " + ("PASS" if no_test_ids else "FAIL"))

# Check no duplication
has_dupes = len(all_neg_ids + all_dental_ids) != len(set(all_neg_ids + all_dental_ids))
print("  No ID duplicated: " + ("PASS" if not has_dupes else "FAIL"))

# Verify exact 86 IDs from the manifest
print("\n  Verifying 86 IDs come from actual manifest records:")
manifest_ids = set(r['image_id'] for r in train_rows)
selected_manifest_ids = set(all_neg_ids + all_dental_ids)
print("  All 86 IDs in manifest: " + ("PASS" if selected_manifest_ids.issubset(manifest_ids) else "FAIL"))
print("  Count of selected IDs in manifest: " + str(len(selected_manifest_ids & manifest_ids)))

print("\n=== FINAL VERDICT ===")
checks_pass = (
    len(all_neg_ids) == 7 and
    len(all_dental_ids) == 79 and
    len(all_neg_ids) + len(all_dental_ids) == 86 and
    len(set(all_neg_ids + all_dental_ids)) == 86 and
    all_valid and
    no_test_ids and
    not has_dupes and
    selected_manifest_ids.issubset(manifest_ids)
)

if checks_pass:
    print("VERIFIED — ALL 86 IDS EXPLICITLY ENUMERATED")
else:
    print("REQUIRES CORRECTION")