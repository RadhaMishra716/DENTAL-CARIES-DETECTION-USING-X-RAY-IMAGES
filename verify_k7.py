import csv
import os
from collections import defaultdict

# Read manifest - read-only
manifest_path = r'C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv'
print("Reading manifest: " + manifest_path)

with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

train_rows = [r for r in rows if r['image_id'].startswith('ped_Train_')]
test_rows = [r for r in rows if r['image_id'].startswith('ped_Test_')]

print("Train rows: " + str(len(train_rows)) + ", Test rows: " + str(len(test_rows)) + ", Total: " + str(len(rows)))

# Resolve path function - read-only, no file modifications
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

# Group train rows by resolved source path - read-only
path_to_rows = defaultdict(list)
for r in train_rows:
    abs_path = resolve_path(r['image_path'])
    path_to_rows[abs_path].append(r)

print("Total unique Train source paths: " + str(len(path_to_rows)))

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

# Categorize groups
size1_neg = [g for g in group_stats if g['group_size'] == 1 and g['neg'] > 0 and g['caries'] == 0]
size1_caries = [g for g in group_stats if g['group_size'] == 1 and g['caries'] > 0 and g['neg'] == 0]
size1_both = [g for g in group_stats if g['group_size'] == 1 and g['both']]
multi_row = [g for g in group_stats if g['group_size'] >= 2]

print("Size-1 neg groups: " + str(len(size1_neg)))
print("Size-1 caries groups: " + str(len(size1_caries)))
print("Size-1 both groups: " + str(len(size1_both)))
print("Multi-row groups: " + str(len(multi_row)))

# Sort size-1 neg by path ASC
size1_neg.sort(key=lambda x: x['abs_path'])

# Select 7 neg singletons (first 7 by path ordering)
selected_neg = size1_neg[:7]
print("\nSelected 7 neg singletons (first 7 by path ASC):")
for i, g in enumerate(selected_neg):
    print(" " + str(i+1) + ". path=" + os.path.basename(g['abs_path']) + " size=" + str(g['group_size']) + " caries=" + str(g['caries']) + " neg=" + str(g['neg']))

# Select 7 largest multi-row groups (first 7 by size DESC, already sorted)
selected_multi = multi_row[:7]
print("\nSelected 7 largest multi-row groups (first 7 by size DESC):")
for i, g in enumerate(selected_multi):
    print(" " + str(i+1) + ". path=" + os.path.basename(g['abs_path']) + " size=" + str(g['group_size']) + " caries=" + str(g['caries']) + " neg=" + str(g['neg']))

# Compute validation partition
val_image_ids = []
for g in selected_neg:
    val_image_ids.extend(g['image_ids'])
for g in selected_multi:
    val_image_ids.extend(g['image_ids'])

val_rows = len(val_image_ids)

# Compute class counts for validation
val_caries_count = 0
val_neg_count = 0
for g in selected_neg:
    val_neg_count += g['neg']
    val_caries_count += g['caries']
for g in selected_multi:
    val_caries_count += g['caries']
    val_neg_count += g['neg']

print("\nValidation partition composition:")
n_neg_sel = len(selected_neg)
n_multi_sel = len(selected_multi)
print(" Groups: " + str(n_neg_sel) + " neg singletons + " + str(n_multi_sel) + " multi-row = " + str(n_neg_sel + n_multi_sel))

val_rows_expected = sum(g['group_size'] for g in selected_neg) + sum(g['group_size'] for g in selected_multi)
print(" Rows: " + str(val_rows) + " (expected " + str(val_rows_expected) + ")")

print(" dental_caries: " + str(val_caries_count))
print(" caries_negative_control: " + str(val_neg_count))
print(" Total: " + str(val_caries_count + val_neg_count))

# Verify rows count
print(" Expected rows: " + str(val_rows_expected) + " (matches: " + str(val_rows_expected == val_rows) + ")")

# Totals
total_caries = sum(g['caries'] for g in group_stats)
total_neg = sum(g['neg'] for g in group_stats)

remaining_train_rows = len(train_rows) - val_rows
remaining_train_caries = total_caries - val_caries_count
remaining_train_neg = total_neg - val_neg_count

print("\nTotals:")
print(" Original Train: " + str(len(train_rows)) + " rows, " + str(total_caries) + " dental, " + str(total_neg) + " neg")
print(" Validation: " + str(val_rows) + " rows, " + str(val_caries_count) + " dental, " + str(val_neg_count) + " neg")
print(" Remaining Train: " + str(remaining_train_rows) + " rows, " + str(remaining_train_caries) + " dental, " + str(remaining_train_neg) + " neg")
print(" Test: " + str(len(test_rows)) + " rows")

# Arithmetic identity
identity_check = val_rows + remaining_train_rows + len(test_rows)
print("\nArithmetic identity: " + str(val_rows) + " + " + str(remaining_train_rows) + " + " + str(len(test_rows)) + " = " + str(identity_check) + " (should be 341)")

# Partition groups
val_groups = len(selected_neg) + len(selected_multi)
remaining_train_groups = len(group_stats) - val_groups  # should be 70 - 14 = 56
print("\nPartition groups:")
print(" Validation: " + str(val_groups) + " groups (expected 14)")
print(" Remaining Train: " + str(remaining_train_groups) + " groups (expected 56, = 70 - " + str(val_groups) + ")")

# Total distinct source paths
all_paths = set()
for g in group_stats:
    all_paths.add(g['abs_path'])
print(" Total distinct source paths: " + str(len(all_paths)) + " (expected 100)")
val_path_set = set()
for g in selected_neg + selected_multi:
    val_path_set.add(g['abs_path'])
print(" Validation paths: " + str(len(val_path_set)) + " (expected 14)")

# Class distribution and percentages
train_dental_prop = float(total_caries) / float(len(train_rows))
train_neg_prop = float(total_neg) / float(len(train_rows))
val_dental_prop = float(val_caries_count) / float(val_rows) if val_rows > 0 else 0
val_neg_prop = float(val_neg_count) / float(val_rows) if val_rows > 0 else 0

dev_dental = abs(val_dental_prop - train_dental_prop) * 100
dev_neg = abs(val_neg_prop - train_neg_prop) * 100

print("\nClass distribution:")
train_dental_pct = 100.0 * total_caries / len(train_rows)
train_neg_pct = 100.0 * total_neg / len(train_rows)
val_dental_pct = 100.0 * val_caries_count / val_rows if val_rows > 0 else 0
val_neg_pct = 100.0 * val_neg_count / val_rows if val_rows > 0 else 0

print(" Original Train: " + str(train_dental_pct) + "% dental, " + str(train_neg_pct) + "% neg")
print(" Validation: " + str(val_dental_pct) + "% dental, " + str(val_neg_pct) + "% neg")

print("\nDeviation from original Train:")
print(" dental: " + str(round(dev_dental, 2)) + " percentage points")
print(" neg: " + str(round(dev_neg, 2)) + " percentage points")

# List all selected paths
print("\n=== SELECTED NEG SINGLETON PATHS ===")
for g in selected_neg:
    print("  " + os.path.basename(g['abs_path']) + ": size=" + str(g['group_size']) + ", caries=" + str(g['caries']) + ", neg=" + str(g['neg']))

print("\n=== SELECTED MULTI-ROW GROUPS ===")
for g in selected_multi:
    print("  " + os.path.basename(g['abs_path']) + ": size=" + str(g['group_size']) + ", caries=" + str(g['caries']) + ", neg=" + str(g['neg']))

# Verification summary
print("\n=== ALL VERIFICATIONS ===")
v1 = val_groups == 14
v2 = val_rows == 86
v3 = val_caries_count == 79
v4 = val_neg_count == 7
v5 = remaining_train_groups == 56
v6 = remaining_train_rows == 141
v7 = identity_check == 341
v8 = len(all_paths) == 100
v9 = abs(dev_dental - 1.11) < 0.05
v10 = abs(dev_neg - 1.11) < 0.05

print("  Validation groups: " + str(val_groups) + " (expected 14) " + ("OK" if v1 else "FAIL"))
print("  Validation rows: " + str(val_rows) + " (expected 86) " + ("OK" if v2 else "FAIL"))
print("  Validation dental: " + str(val_caries_count) + " (expected 79) " + ("OK" if v3 else "FAIL"))
print("  Validation neg: " + str(val_neg_count) + " (expected 7) " + ("OK" if v4 else "FAIL"))
print("  Remaining Train groups: " + str(remaining_train_groups) + " (expected 56) " + ("OK" if v5 else "FAIL"))
print("  Remaining Train rows: " + str(remaining_train_rows) + " (expected 141) " + ("OK" if v6 else "FAIL"))
print("  Arithmetic identity: " + str(identity_check) + " (expected 341) " + ("OK" if v7 else "FAIL"))
print("  Total distinct paths: " + str(len(all_paths)) + " (expected 100) " + ("OK" if v8 else "FAIL"))
print("  Dev dental: " + str(round(dev_dental, 2)) + " pp (expected ~1.11) " + ("OK" if v9 else "FAIL"))
print("  Dev neg: " + str(round(dev_neg, 2)) + " pp (expected ~1.11) " + ("OK" if v10 else "FAIL"))

all_ok = v1 and v2 and v3 and v4 and v5 and v6 and v7 and v8 and v9 and v10
print("\nALL CHECKS PASSED: " + str(all_ok))