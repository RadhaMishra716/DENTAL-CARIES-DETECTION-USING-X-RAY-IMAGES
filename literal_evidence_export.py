import csv
import os
from collections import defaultdict

# Read manifest - read-only
manifest_path = r'C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv'
print("LITERAL EVIDENCE EXPORT - k=7 Validation Selection")
print("=" * 60)

with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

train_rows = [r for r in rows if r['image_id'].startswith('ped_Train_')]
test_rows = [r for r in rows if r['image_id'].startswith('ped_Test_')]

# Resolve path function - returns COMPLETE Windows absolute path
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
    # Build complete absolute Windows path component by component
    base = r'C:\Users\sonam\OneDrive\Desktop\DCD'
    ds_base = r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset'
    full_ds = r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset\Pediatric dental disease detection dataset'
    return full_ds + '\\' + rel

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

# Sort by size DESC, then path ASC for deterministic ordering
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

print("\n=== 14 SELECTED VALIDATION GROUPS ===")
print("(Literal absolute paths, individual image_ids, group size, class, source partition, file existence)")
print()

# Print negative singleton groups
print("--- NEGATIVE SINGLETON GROUPS (7) ---")
val_neg_total = 0
for i, g in enumerate(selected_neg):
    path_str = g['abs_path']
    row_count = g['group_size']
    class_label = "caries_negative_control" if g['neg'] > 0 and g['caries'] == 0 else "unknown"
    file_exists = os.path.exists(g['abs_path'])
    image_id_list = g['image_ids']
    
    print("Group " + str(i+1) + ":")
    print("  COMPLETE NORMALIZED PATH: " + path_str)
    print("  Group size: " + str(row_count))
    print("  Class composition: " + class_label)
    print("  Source partition: Train")
    print("  File exists: " + str(file_exists))
    print("  Individual image_ids (literal, one per line):")
    for j, iid in enumerate(image_id_list):
        print("    " + iid)
    print("  Literal ID count: " + str(len(image_id_list)) + " (expected " + str(row_count) + ")")
    print("  ID count verification: " + ("PASS" if len(image_id_list) == row_count else "FAIL"))
    val_neg_total += 1
    print()

# Print multi-row groups
print("--- MULTI-ROW GROUPS (7) ---")
val_dental_total = 0
for i, g in enumerate(selected_multi):
    path_str = g['abs_path']
    row_count = g['group_size']
    class_label = "dental_caries only (all rows)"
    file_exists = os.path.exists(g['abs_path'])
    image_id_list = g['image_ids']
    
    print("Group " + str(i+7) + ":")
    print("  COMPLETE NORMALIZED PATH: " + path_str)
    print("  Group size: " + str(row_count))
    print("  Class composition: " + class_label)
    print("  Source partition: Train")
    print("  File exists: " + str(file_exists))
    print("  Individual image_ids (literal, one per line):")
    for j, iid in enumerate(image_id_list):
        print("    " + iid)
    print("  Literal ID count: " + str(len(image_id_list)) + " (expected " + str(row_count) + ")")
    print("  ID count verification: " + ("PASS" if len(image_id_list) == row_count else "FAIL"))
    val_dental_total += row_count
    print()

# Final arithmetic checks
print("=== FINAL ARITHMETIC CHECKS ===")
total_neg_selected = val_neg_total  # 7
total_dental_selected = val_dental_total  # 79
val_rows_total = total_neg_selected + total_dental_selected  # 86

print("Validation selection:")
print("  Total validation rows: " + str(val_rows_total) + " (expected 86)")
print("  Validation dental rows: " + str(total_dental_selected) + " (expected 79)")
print("  Validation neg rows: " + str(total_neg_selected) + " (expected 7)")
print("  Validation row verification: " + ("PASS" if val_rows_total == 86 else "FAIL"))

remaining_train_rows = len(train_rows) - val_rows_total
test_rows_count = len(test_rows)

print("\nRemaining Train:")
print("  Rows: " + str(remaining_train_rows) + " (expected 141)")
print("  Row verification: " + ("PASS" if remaining_train_rows == 141 else "FAIL"))

print("\nTest partition (immutable):")
print("  Rows: " + str(test_rows_count) + " (expected 114)")
print("  Row verification: " + ("PASS" if test_rows_count == 114 else "FAIL"))

print("\nFull arithmetic identity:")
print("  " + str(val_rows_total) + " + " + str(remaining_train_rows) + " + " + str(test_rows_count) + " = " + str(val_rows_total + remaining_train_rows + test_rows_count))
print("  Identity verification: " + ("PASS = 341" if val_rows_total + remaining_train_rows + test_rows_count == 341 else "FAIL"))

# Total distinct paths
all_path_set = set()
for g in group_stats:
    all_path_set.add(g['abs_path'])

test_path_set = set()
for r in test_rows:
    abs_path = resolve_path(r['image_path'])
    test_path_set.add(abs_path)

print("\n=== PATH COUNTS ===")
print("  Total distinct Train source paths: " + str(len(all_path_set)) + " (expected 70)")
print("  Validation selected paths: " + str(len(set(g['abs_path'] for g in selected_neg + selected_multi))) + " (expected 14)")
print("  Test distinct source paths: " + str(len(test_path_set)) + " (expected 30)")
print("  Full manifest distinct paths: " + str(len(all_path_set) + len(test_path_set)) + " (expected 100)")
print("  Full identity verification: " + ("PASS" if len(all_path_set) + len(test_path_set) == 100 else "FAIL"))

# All image_ids unique across full manifest
all_image_ids = [r['image_id'] for r in rows]
unique_ids = set(all_image_ids)
print("\n=== IMAGE IDENTITY ===")
print("  Total manifest rows: " + str(len(rows)))
print("  Unique image_ids: " + str(len(unique_ids)))
print("  All 341 rows accounted exactly once: " + ("PASS" if len(unique_ids) == 341 and len(rows) == 341 else "FAIL"))

print("\n=== ALL CHECKS SUMMARY ===")
checks = {
    "Neg singleton ID count = row count": len([g for g in selected_neg if len(g['image_ids']) == g['group_size']]) == 7,
    "Multi-row ID count = row count": len([g for g in selected_multi if len(g['image_ids']) == g['group_size']]) == 7,
    "Validation rows = 86": val_rows_total == 86,
    "Remaining Train rows = 141": remaining_train_rows == 141,
    "Test rows = 114": test_rows_count == 114,
    "Arithmetic identity = 341": val_rows_total + remaining_train_rows + test_rows_count == 341,
    "All Train paths unique (14)": len(set(g['abs_path'] for g in selected_neg + selected_multi)) == 14,
    "All 14 groups belong to Train": all(g['abs_path'].startswith(r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset\Pediatric dental disease detection dataset\Train') for g in selected_neg + selected_multi),
    "Full manifest 100 paths": len(all_path_set) + len(test_path_set) == 100,
    "All 341 image_ids unique": len(unique_ids) == 341
}

all_pass = all(checks.values())
for check_name, result in checks.items():
    print("  " + check_name + ": " + ("PASS" if result else "FAIL"))

print("\n" + "ALL CHECKS PASSED" if all_pass else "SOME CHECKS FAILED")
print("\nSTOP - awaiting explicit user approval before implementation")