import csv
import os
import hashlib
import itertools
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
train_rows = [r for r in rows if r['image_id'].startswith('ped_Train_')]
test_rows = [r for r in rows if r['image_id'].startswith('ped_Test_')]

print(f"Train rows: {len(train_rows)}, Test rows: {len(test_rows)}, Total: {total_rows}")

# Resolve path function
def resolve_path(image_path_str):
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
    return os.path.join(root, relative_path)

# Group train rows by resolved source path
path_to_rows = defaultdict(list)
for r in train_rows:
    abs_path = resolve_path(r['image_path'])
    path_to_rows[abs_path].append(r)

# Group class composition
group_stats = []
for abs_path, rows_in_group in path_to_rows.items():
    group_size = len(rows_in_group)
    caries = sum(1 for r in rows_in_group if r['class_name'] == 'dental_caries')
    neg = sum(1 for r in rows_in_group if r['class_name'] == 'caries_negative_control')
    both = (caries > 0 and neg > 0)
    group_stats.append({
        'group_size': group_size,
        'caries': caries,
        'neg': neg,
        'both': both,
        'abs_path': abs_path
    })

# Sort by size DESC, then path ASC for deterministic ordering
group_stats.sort(key=lambda x: (-x['group_size'], x['abs_path']))

# Print all 70 groups
print("All 70 Train groups (sorted by size DESC, path ASC):")
for i, gs in enumerate(group_stats, 1):
    print(f"  {i:2d}. size={gs['group_size']:2d} caries={gs['caries']:2d} neg={gs['neg']:2d} both={gs['both']} path={os.path.basename(gs['abs_path'])}")

# Computed totals
total_caries = sum(g['caries'] for g in group_stats)
total_neg = sum(g['neg'] for g in group_stats)
print(f"\nTotal: caries={total_caries}, neg={total_neg}, rows={total_caries+total_neg}")
print(f"Expected: 206, 21, 227")

# ========== Strategy A: Top 14 largest groups ==========
print(f"\n========== Strategy A: Top 14 largest groups ==========")
# Top 14 by size DESC, ties broken by path ASC
selected_a = group_stats[:14]
val_rows_a = sum(g['group_size'] for g in selected_a)
val_caries_a = sum(g['caries'] for g in selected_a)
val_neg_a = sum(g['neg'] for g in selected_a)
remaining_rows_a = len(train_rows) - val_rows_a
remaining_caries_a = total_caries - val_caries_a
remaining_neg_a = total_neg - val_neg_a
total_a = val_rows_a + remaining_rows_a + len(test_rows)

print(f"  Selected 14 groups: {val_rows_a} rows")
print(f"  Validation: {val_caries_a} dental, {val_neg_a} neg_control")
print(f"  Validation %: dental={val_caries_a/val_rows_a*100:.1f}%, neg={val_neg_a/val_rows_a*100:.1f}%")
print(f"  Overall Train proportions: dental={total_cares/total_rows*100:.1f}%, neg={total_neg/total_rows*100:.1f}%" if False else "")
abs_dev_dental_a = abs(val_caries_a/val_rows_a - total_caries/total_rows) if val_rows_a > 0 else 0
abs_dev_neg_a = abs(val_neg_a/val_rows_a - total_neg/total_rows) if val_rows_a > 0 else 0
print(f"  Absolute deviation: dental={abs_dev_a*100:.2f} pp, neg={abs_dev_neg_a*100:.2f} pp")
print(f"  Remaining Train: {remaining_rows_a} rows, {remaining_caries_a} dental, {remaining_neg_a} neg_control")
print(f"  Test: {len(test_rows)} rows")
print(f"  Total: {val_rows_a} + {remaining_rows_a} + {len(test_rows)} = {total_a}")

# ========== Strategy B: 14 singleton groups for class balance ==========
print(f"\n========== Strategy B: 14 singleton groups for class balance ==========")
# We have 35 size-1 groups: some with dental_caries, some with neg_control
size1_groups = [g for g in group_stats if g['group_size'] == 1]
dental_s1 = [g for g in size1_groups if g['caries'] > 0 and g['neg'] == 0]
neg_s1 = [g for g in size1_groups if g['neg'] > 0 and g['caries'] == 0]

print(f"  Size-1 groups total: {len(size1_groups)}")
print(f"  Size-1 with dental_caries: {len(dental_s1)}")
print(f"  Size-1 with neg_control: {len(neg_s1)}")

# Optimal selection: 13 dental + 1 neg to minimize deviation
# There are 14 size-1 groups with dental and 21 with neg
# Select 13 dental + 1 neg = 14 groups, 14 rows
selected_b = dental_s1[:13] + neg_s1[:1]  # 13 dental + 1 neg
# But we need exactly 14 groups; if there aren't enough, adjust
if len(selected_b) < 14:
    # Take all available and fill with... but all size-1 are already selected
    # Let's just use the best possible: 13 dental + 1 neg = 14
    # If not enough dental, adjust
    pass

val_rows_b = sum(g['group_size'] for g in selected_b)
val_caries_b = sum(g['caries'] for g in selected_b)
val_neg_b = sum(g['neg'] for g in selected_b)
remaining_rows_b = len(train_rows) - val_rows_b
remaining_caries_b = total_caries - val_caries_b
remaining_neg_b = total_neg - val_neg_b
total_b = val_rows_b + remaining_rows_b + len(test_rows)

print(f"  Selected: {len(selected_b)} groups ({val_rows_b} rows)")
print(f"  Validation: {val_caries_b} dental, {val_neg_b} neg_control")
if val_rows_b > 0:
    print(f"  Validation %: dental={val_caries_b/val_rows_b*100:.1f}%, neg={val_neg_b/val_rows_b*100:.1f}%")
else:
    print(f"  Validation %: N/A")
abs_dev_dental_b = abs((val_caries_b/val_rows_b if val_rows_b > 0 else 0) - total_caries/total_rows) if val_rows_b > 0 else 0
abs_dev_neg_b = abs((val_neg_b/val_rows_b if val_rows_b > 0 else 0) - total_neg/total_rows) if val_rows_b > 0 else 0
print(f"  Absolute deviation: dental={abs_dev_dental_b*100:.2f} pp, neg={abs_dev_neg_b*100:.2f} pp")
print(f"  Remaining Train: {remaining_rows_b} rows, {remaining_caries_b} dental, {remaining_neg_b} neg_control")
print(f"  Total: {val_rows_b} + {remaining_rows_b} + {len(test_rows)} = {total_b}")

# Try the absolute best: 13 dental + 1 neg
selected_b_opt = dental_s1[:13] + neg_s1[:1]
if len(selected_b_opt) == 14:
    val_rows_b_opt = sum(g['group_size'] for g in selected_b_opt)
    val_caries_b_opt = sum(g['caries'] for g in selected_b_opt)
    val_neg_b_opt = sum(g['neg'] for g in selected_b_opt)
    abs_dev_dental_b_opt = abs(val_caries_b_opt/val_rows_b_opt - total_caries/total_rows) if val_rows_b_opt > 0 else 0
    abs_dev_neg_b_opt = abs(val_neg_b_opt/val_rows_b_opt - total_neg/total_rows) if val_rows_b_opt > 0 else 0
    print(f"\n  Optimal 13 dental + 1 neg: {val_rows_b_opt} rows, {val_caries_b_opt} dental, {val_neg_b_opt} neg_control")
    print(f"  Validation %: dental={val_caries_b_opt/val_rows_b_opt*100:.1f}%, neg={val_neg_b_opt/val_rows_b_opt*100:.1f}%")
    print(f"  Absolute deviation: dental={abs_dev_dental_b_opt*100:.2f} pp, neg={abs_dev_neg_b_opt*100:.2f} pp")
    remaining_caries_b_opt = total_caries - val_caries_b_opt
    remaining_neg_b_opt = total_neg - val_neg_b_opt
    print(f"  Remaining Train: {len(train_rows)-val_rows_b_opt} rows, {remaining_caries_b_opt} dental, {remaining_neg_b_opt} neg_control")

# ========== Strategy C: Mixed selection - 4 neg + 10 from larger groups ==========
print(f"\n========== Strategy C: Mixed selection ==========")
# Example: select 4 singleton neg_control groups + 10 from the largest caries-only groups
# The 10 larger groups would be selected from the size>1 groups, avoiding the top ones already considered
# Let's select 4 size-1 neg groups + 10 from sizes 8-16 (the larger ones, excluding the very top)

# Select 4 size-1 neg groups
four_neg_s1 = neg_s1[:4] if len(neg_s1) >= 4 else neg_s1

# Select 10 from size>1 groups, starting from the largest but excluding the ones in Strategy A's top
# Strategy A took: sizes 16, 15, 11×2, 10, 8×3, 7, 6, 5×4
# So the remaining size>1 groups are: sizes 5 (1 remaining), 4×11, 3×5, 2×4
# Let's select 10 from these, preferring larger ones

# Remaining size>1 groups after removing Strategy A's 14:
# Size 5: 5 total, 4 selected in A, 1 remaining
# Size 4: 11 groups
# Size 3: 5 groups
# Size 2: 4 groups
# Total remaining: 1 + 11 + 5 + 4 = 21 groups

# Select 10 from these 21, preferring larger ones
remaining_size_groups = [g for g in group_stats if g['group_size'] > 1 and g not in selected_a]
remaining_size_groups.sort(key=lambda x: -x['group_size'])
selected_c_large = remaining_size_groups[:10]

selected_c = four_neg_s1 + selected_c_large
val_rows_c = sum(g['group_size'] for g in selected_c)
val_caries_c = sum(g['caries'] for g in selected_c)
val_neg_c = sum(g['neg'] for g in selected_c)
remaining_rows_c = len(train_rows) - val_rows_c
remaining_caries_c = total_caries - val_caries_c
remaining_neg_c = total_neg - val_neg_c
total_c = val_rows_c + remaining_rows_c + len(test_rows)

print(f"  Selected: {len(selected_c)} groups ({val_rows_c} rows)")
print(f"  Validation: {val_caries_c} dental, {val_neg_c} neg_control")
if val_rows_c > 0:
    print(f"  Validation %: dental={val_caries_c/val_rows_c*100:.1f}%, neg={val_neg_c/val_rows_c*100:.1f}%")
abs_dev_dental_c = abs((val_caries_c/val_rows_c if val_rows_c > 0 else 0) - total_caries/total_rows) if val_rows_c > 0 else 0
abs_dev_neg_c = abs((val_neg_c/val_rows_c if val_rows_c > 0 else 0) - total_neg/total_rows) if val_rows_c > 0 else 0
print(f"  Absolute deviation: dental={abs_dev_dental_c*100:.2f} pp, neg={abs_dev_neg_c*100:.2f} pp")
print(f"  Remaining Train: {remaining_rows_c} rows, {remaining_caries_c} dental, {remaining_neg_c} neg_control")
print(f"  Total: {val_rows_c} + {remaining_rows_c} + {len(test_rows)} = {total_c}")

# Strategy D: Constrained optimization - find the best 14 groups
# This is impractical to exhaustively search (C(70,14) is huge), but we can try a heuristic:
# Start with the best class-balanced selection and then swap groups to improve row count while maintaining class balance.

print(f"\n========== Strategy D: Heuristic optimization ==========")
# Simple heuristic: start from Strategy B optimal (13 dental + 1 neg = 14 groups, 14 rows)
# Then try to swap in larger groups while maintaining class balance as much as possible
# Since all size>1 groups are dental-only, any swap that includes a size>1 group will remove neg_control and add more dental

# Let's try: keep the 13 dental + 1 neg from size-1, then swap the 1 neg for a size>1 group... 
# but size>1 groups are dental-only, so that would remove the neg_control entirely.

# Alternative: select k size-1 neg groups + (14-k) size>1 groups, for various k
print("  Exploring k size-1 neg groups + (14-k) size>1 groups:")
results = []
for k in range(0, 15):  # k = number of neg_control singleton groups
    # Select k neg singletons (if available)
    if k <= len(neg_s1):
        neg_sel = neg_s1[:k]
    else:
        continue
    
    # Select (14-k) from size>1 groups, preferring larger ones
    # But we need to avoid the ones in Strategy A
    remaining_s1_after_k = [g for g in neg_s1 if g not in neg_sel]
    remaining_size_after_k = [g for g in group_stats if g['group_size'] > 1 and g not in selected_a]
    remaining_size_groups_sorted = sorted(remaining_size_groups, key=lambda x: -x['group_size'])
    
    size_sel = remaining_size_groups_sorted[:(14-k)] if (14-k) <= len(remaining_size_groups) else remaining_size_groups
    
    if len(neg_sel) == k and len(size_sel) == (14-k):
        sel = neg_sel + size_sel
        val_rows_d = sum(g['group_size'] for g in sel)
        val_caries_d = sum(g['caries'] for g in sel)
        val_neg_d = sum(g['neg'] for g in sel)
        
        abs_dev_d = abs(val_caries_d/val_rows_d - total_caries/total_rows) if val_rows_d > 0 else 0
        abs_dev_neg = abs(val_neg_d/val_rows_d - total_neg/total_rows) if val_rows_d > 0 else 0
        
        results.append({
            'k_neg': k,
            'groups': 14,
            'rows': val_rows_d,
            'dental': val_caries_d,
            'neg': val_neg_d,
            'dev_dental': abs_dev_d*100,
            'dev_neg': abs_dev_neg*100
        })

for r in results:
    print(f"  k={r['k_neg']}: {r['rows']} rows, dental={r['dental']}, neg={r['neg']}, "
          f"dev_dental={r['dev_dental']:.2f} pp, dev_neg={r['dev_neg']:.2f} pp")

# Print the best result from the heuristic
if results:
    best = min(results, key=lambda x: abs(x['dev_dental'] - abs_dev_dental_b) + abs(x['dev_neg'] - abs_dev_neg_b))
    print(f"\n  Best heuristic result: k={best['k_neg']} neg singletons, "
          f"{best['rows']} rows, dental={best['dental']}, neg={best['neg']}, "
          f"dev_dental={best['dev_dental']:.2f} pp, dev_neg={best['dev_neg']:.2f} pp")