import csv
from collections import Counter, defaultdict

# Read manifest
with open(r'C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv', 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

train_rows = [r for r in rows if r['image_id'].startswith('ped_Train_')]
test_rows = [r for r in rows if r['image_id'].startswith('ped_Test_')]

print(f"Train rows: {len(train_rows)}, Test rows: {len(test_rows)}, Total: {len(rows)}")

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
    return f'C:\\Users\\sonam\\OneDrive\\Desktop\\DCD\\Dental dataset\\Pediatric dental disease detection dataset\\{rel}'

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
    group_stats.append({
        'group_size': group_size,
        'caries': caries,
        'neg': neg,
        'abs_path': abs_path
    })

# Sort by size DESC, then path ASC for deterministic ordering
group_stats.sort(key=lambda x: (-x['group_size'], [os.path.basename(x['abs_path'])] if False else x['abs_path']))

# Actually sort properly
group_stats.sort(key=lambda x: (-x['group_size'], x['abs_path']))

# Verify group composition
total_caries = sum(g['caries'] for g in group_stats)
total_neg = sum(g['neg'] for g in group_stats)
print(f"Total groups: {len(group_stats)}")
print(f"Total caries: {total_caries}, Total neg: {total_neg}, Total rows: {total_caries + total_neg}")

# Multi-row group sizes (size >= 2), sorted descending
multi_row_sizes = sorted([g['group_size'] for g in group_stats if g['group_size'] >= 2], reverse=True)
print(f"\nMulti-row group sizes (35 groups): {multi_row_sizes}")
print(f"Count: {len(multi_row_sizes)}")

# Verify multi-row group class composition
multi_caries = sum(g['caries'] for g in group_stats if g['group_size'] >= 2)
multi_neg = sum(g['neg'] for g in group_stats if g['group_size'] >= 2)
print(f"Multi-row: caries={multi_caries}, neg={multi_neg}")
print(f"Size-1: caries={total_caries - multi_caries}, neg={total_neg - multi_neg}")

# Cumulative sums of largest N multi-row groups
cum_sums = []
s = 0
for i, size in enumerate(multi_row_sizes, 1):
    s += size
    cum_sums.append(s)
    if i <= 20:  # Show first 20
        print(f"  Cumulative largest {i}: {s}")

# Verify: sum of all 35 multi-row groups
print(f"\nSum of all 35 multi-row groups: {cum_sums[-1]}")
print(f"Expected: 206 - 14 = 192 (total caries - size-1 dental singletons)")

# Strategy D: for each k from 0 to 14
print(f"\n========== Strategy D: k neg singletons + (14-k) largest multi-row groups ==========")
print(f"{'k':>2} {'multi_row_count':>15} {'mul_row_sum':>12} {'val_rows':>10} {'dental_rows':>12} {'neg_rows':>9} {'dev_d_pp':>10} {'dev_n_pp':>10} {'valid_min50'}")
print("-" * 80)

# Overall proportions
overall_dental_prop = total_caries / len(train_rows)
overall_neg_prop = total_neg / len(train_rows)

for k in range(0, 15):
    multi_count = 14 - k  # number of multi-row groups to select
    if multi_count < 0 or multi_count > len(multi_row_sizes):
        continue
    
    mul_row_sum = cum_sums[multi_count - 1] if multi_count > 0 else 0
    val_rows = k + mul_row_sum
    dental_rows = mul_row_sum  # all multi-row groups are all-dental
    neg_rows = k
    
    if val_rows > 0:
        val_dental_prop = dental_rows / val_rows
        val_neg_prop = neg_rows / val_rows
        dev_d = abs(val_dental_prop - overall_dental_prop) * 100
        dev_n = abs(val_neg_prop - overall_neg_prop) * 100
    else:
        dev_d = dev_n = 0
    
    valid_min50 = "YES" if val_rows >= 50 else "no"
    
    # remaining train
    rem_rows = len(train_rows) - val_rows
    rem_dental = total_caries - dental_rows
    rem_neg = total_neg - neg_rows
    
    # Print only k where multi_count is feasible
    if multi_count <= len(multi_row_sizes):
        print(f"{k:>2} {multi_count:>15} {mul_row_sum:>12} {val_rows:>10} {dental_rows:>12} {neg_rows:>9} {dev_d:>9.2f} {dev_n:>9.2f} {valid_min50:>8}  rem:{rem_rows} dental:{rem_dental} neg:{rem_neg}")

# Also print the expected checkpoints from the task
print(f"\n========== Expected checkpoints from task ==========")
checkpoints = [(0, 120), (6, 93), (8, 79), (11, 53), (12, 43), (14, 14)]
for k, expected in checkpoints:
    # Compute actual
    multi_count = 14 - k
    if multi_count >= 0 and multi_count <= len(multi_row_sizes):
        mul_row_sum = cum_sums[multi_count - 1] if multi_count > 0 else 0
        actual = k + mul_row_sum
    else:
        actual = "N/A"
    match = "✓" if str(actual) == str(expected) else f"✗ (got {actual})"
    print(f"k={k}: expected={expected}, actual={actual} {match}")