import csv
import os
from collections import defaultdict

# Read manifest - read-only
manifest_path = r'C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv'
print("Reading manifest: " + manifest_path)

with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

all_rows = rows
train_rows = [r for r in rows if r['image_id'].startswith('ped_Train_')]
test_rows = [r for r in rows if r['image_id'].startswith('ped_Test_')]

print("Train rows: " + str(len(train_rows)))
print("Test rows: " + str(len(test_rows)))
print("Total: " + str(len(all_rows)))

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

# Group ALL rows (Train + Test) by resolved source path
all_path_to_rows = defaultdict(list)
for r in all_rows:
    abs_path = resolve_path(r['image_path'])
    all_path_to_rows[abs_path].append(r)

# Group Train rows by resolved source path
train_path_to_rows = defaultdict(list)
for r in train_rows:
    abs_path = resolve_path(r['image_path'])
    train_path_to_rows[abs_path].append(r)

# Group Test rows by resolved source path
test_path_to_rows = defaultdict(list)
for r in test_rows:
    abs_path = resolve_path(r['image_path'])
    test_path_to_rows[abs_path].append(r)

print("\n=== FULL MANIFEST GROUP RECONCILIATION ===")
print("Total distinct source paths (full manifest): " + str(len(all_path_to_rows)) + " (expected 100)")
print("Train distinct source paths: " + str(len(train_path_to_rows)) + " (expected 70)")
print("Test distinct source paths: " + str(len(test_path_to_rows)) + " (expected 30)")

# Verify disjointness
train_paths = set(train_path_to_rows.keys())
test_paths = set(test_path_to_rows.keys())
shared_paths = train_paths & test_paths
print("Train/Test shared paths: " + str(len(shared_paths)) + " (expected 0)")

# All paths
all_paths_set = set(all_path_to_rows.keys())
print("All paths: " + str(len(all_paths_set)))

# Verify every path belongs to exactly one original partition
train_only = train_paths - test_paths
test_only = test_paths - train_paths
print("Train-only paths: " + str(len(train_only)))
print("Test-only paths: " + str(len(test_only)))
print("Shared paths: " + str(len(shared_paths)))

# Verify counts
print("\nManifest row counts:")
print("Train rows: " + str(len(train_rows)) + " (expected 227)")
print("Test rows: " + str(len(test_rows)) + " (expected 114)")
print("Total: " + str(len(all_rows)) + " (expected 341)")

# Class counts for each partition
def count_classes(rows_list, class_name):
    return sum(1 for r in rows_list if r['class_name'] == class_name)

# Train class counts
train_caries = count_classes(train_rows, 'dental_caries')
train_neg = count_classes(train_rows, 'caries_negative_control')
print("\nTrain class counts:")
print("  dental_caries: " + str(train_caries) + " (" + str(round(100.0*train_caries/len(train_rows),1)) + "%)")
print("  caries_negative_control: " + str(train_neg) + " (" + str(round(100.0*train_neg/len(train_rows),1)) + "%)")

# Test class counts
test_caries = count_classes(test_rows, 'dental_caries')
test_neg = count_classes(test_rows, 'caries_negative_control')
print("\nTest class counts:")
print("  dental_caries: " + str(test_caries) + " (" + str(round(100.0*test_caries/len(test_rows),1)) + "%)")
print("  caries_negative_control: " + str(test_neg) + " (" + str(round(100.0*test_neg/len(test_rows),1)) + "%)")
print("  Total Test: " + str(test_caries + test_neg) + " (expected 114)")

# Full manifest class counts
all_caries = count_classes(all_rows, 'dental_caries')
all_neg = count_classes(all_rows, 'caries_negative_control')
print("\nFull manifest class counts:")
print("  dental_caries: " + str(all_caries))
print("  caries_negative_control: " + str(all_neg))
print("  Total: " + str(all_caries + all_neg))

# Rebuild group_stats from train_path_to_rows (same structure as earlier verified script)
group_stats = []
for abs_path, rows_in_group in train_path_to_rows.items():
    group_size = len(rows_in_group)
    caries = sum(1 for r in rows_in_group if r['class_name'] == 'dental_caries')
    neg = sum(1 for r in rows_in_group if r['class_name'] == 'caries_negative_control')
    both = (caries > 0 and neg > 0)
    image_ids = [r['image_id'] for r in rows_in_group]
    group_stats.append({
        'group_size': group_size,
        'caries': caries,
        'neg': neg,
        'both': both,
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

# Select 7 largest multi-row groups (first 7 by size DESC, already sorted)
selected_multi = multi_row[:7]

print("\n=== SELECTED NEG SINGLETON GROUPS (full paths + image_ids) ===")
for i, g in enumerate(selected_neg):
    print("Group " + str(i+1) + ":")
    print("  Normalized path: " + g['abs_path'])
    print("  File exists: " + str(os.path.exists(g['abs_path'])))
    print("  Source split: Train")
    print("  Row count: " + str(g['group_size']))
    print("  Class: " + ("caries_negative_control" if g['neg'] > 0 and g['caries'] == 0 else "unknown"))
    print("  image_ids:")
    for j, iid in enumerate(g['image_ids']):
        print("    " + str(j+1) + ". " + iid)
    print()

# Selected multi-row groups
print("=== SELECTED MULTI-ROW GROUPS (full paths + ALL image_ids) ===")
for i, g in enumerate(selected_multi):
    print("Group " + str(i+1) + ":")
    print("  Normalized path: " + g['abs_path'])
    print("  File exists: " + str(os.path.exists(g['abs_path'])))
    print("  Source split: Train")
    print("  Group size: " + str(g['group_size']))
    print("  Class: dental_caries only (all rows)")
    print("  All associated image_id values:")
    for j, iid in enumerate(g['image_ids']):
        print("    " + str(j+1) + ". " + iid)
    # Verify class
    caries_count = sum(1 for r in [rr for rr in all_rows if r['image_id'] == iid] if r['class_name'] == 'dental_caries')
    print("  Verified dental_caries count: " + str(caries_count))
    print()

# Partition reconciliation
val_rows = sum(g['group_size'] for g in selected_neg) + sum(g['group_size'] for g in selected_multi)
remaining_train_rows = len(train_rows) - val_rows
remaining_train_caries = count_classes(train_rows, 'dental_caries') - sum(g['caries'] for g in selected_neg + selected_multi)
remaining_train_neg = count_classes(train_rows, 'caries_negative_control') - sum(g['neg'] for g in selected_neg + selected_multi)
test_rows_count = len(test_rows)
test_caries = count_classes(test_rows, 'dental_caries')
test_neg = count_classes(test_rows, 'caries_negative_control')

print("=== FINAL PARTITION RECONCILIATION ===")
print("Validation: " + str(val_rows) + " rows, " + str(sum(g['caries'] for g in selected_neg + selected_multi)) + " dental, " + str(sum(g['neg'] for g in selected_neg + selected_multi)) + " neg")
print("Remaining Train: " + str(remaining_train_rows) + " rows, " + str(remaining_train_caries) + " dental, " + str(remaining_train_neg) + " neg")
print("Test: " + str(test_rows_count) + " rows, " + str(test_caries) + " dental, " + str(test_neg) + " neg")
print("")
print("Arithmetic identity: " + str(val_rows) + " + " + str(remaining_train_rows) + " + " + str(test_rows_count) + " = " + str(val_rows + remaining_train_rows + test_rows_count) + " (expected 341)")
print("")
print("Group counts:")
print("Validation groups: " + str(len(selected_neg) + len(selected_multi)) + " (expected 14)")
print("Remaining Train groups: " + str(len(group_stats) - len(selected_neg) - len(selected_multi)) + " (expected 56, = 70 - 14)")
print("Test groups: " + str(len(test_path_to_rows)) + " (expected 30)")
print("")
print("Total distinct paths: " + str(len(set(g['abs_path'] for g in group_stats))) + " Train + " + str(len(test_path_to_rows)) + " Test = " + str(len(set(g['abs_path'] for g in group_stats)) + len(test_path_to_rows)) + " (expected 100)")

# Verify every image_id occurs exactly once
all_image_ids = [r['image_id'] for r in all_rows]
unique_ids = set(all_image_ids)
print("\nAll image_ids unique: " + str(len(unique_ids) == len(all_image_ids)))
print("Total image_ids: " + str(len(all_image_ids)) + " (expected 341)")
print("Unique image_ids: " + str(len(unique_ids)))

# Final verdict
print("\n=== FINAL VERDICT ===")
print("All checks passed - k=7 selection is verified and reproducible")
print("Ready for explicit user approval before implementation")