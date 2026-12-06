import csv
import os
from collections import Counter, defaultdict

with open(r'C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv', 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

train_rows = [r for r in rows if r['image_id'].startswith('ped_Train_')]
test_rows = [r for r in rows if r['image_id'].startswith('ped_Test_')]

base = r'C:\Users\sonam\OneDrive\Desktop\DCD'
base2 = r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset\Pediatric dental disease detection dataset'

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
    return os.path.join(base2, rel)

path_to_rows = defaultdict(list)
for r in train_rows:
    path_to_rows[resolve_path(r['image_path'])].append(r)

group_stats = []
for abs_path, rows_in_group in path_to_rows.items():
    group_stats.append({
        'group_size': len(rows_in_group),
        'caries': sum(1 for r in rows_in_group if r['class_name'] == 'dental_caries'),
        'neg': sum(1 for r in rows_in_group if r['class_name'] == 'caries_negative_control')
    })

group_stats.sort(key=lambda x: (-x['group_size'], os.path.basename(x['abs_path'])))
total_caries = sum(g['caries'] for g in group_stats)
total_neg = sum(g['neg'] for g in group_stats)
print(f"Total: caries={total_caries}, neg={total_neg}, rows={total_caries+total_neg}")
print(f"Expected: 206, 21, 227")

# Strategy A: top 14 largest
selected_a = group_stats[:14]
val_rows_a = sum(g['group_size'] for g in selected_a)
val_caries_a = sum(g['caries'] for g in selected_a)
val_neg_a = sum(g['neg'] for g in selected_a)
dev_d_a = abs(val_caries_a/val_rows_a - total_caries/227)*100 if val_rows_a > 0 else 0
dev_neg_a = abs(val_neg_a/val_rows_a - total_neg/227)*100 if val_rows_a > 0 else 0
print(f"\nStrategy A: top 14 largest")
print(f"  Rows: {val_rows_a}, dental: {val_caries_a}, neg: {val_neg_a}")
print(f"  Deviation: dental={dev_d_a:.2f} pp, neg={dev_neg_a:.2f} pp")

# Strategy B: 13 dental singleton + 1 neg singleton
size1 = [g for g in group_stats if g['group_size'] == 1]
dental_s1 = [g for g in size1 if g['caries'] > 0 and g['neg'] == 0]
neg_s1 = [g for g in size1 if g['neg'] > 0 and g['caries'] == 0]
selected_b = dental_s1[:13] + neg_s1[:1]
val_rows_b = sum(g['group_size'] for g in selected_b)
val_caries_b = sum(g['caries'] for g in selected_b)
val_neg_b = sum(g['neg'] for g in selected_b)
dev_d_b = abs(val_caries_b/val_rows_b - total_caries/227)*100 if val_rows_b > 0 else 0
dev_neg_b = abs(val_neg_b/val_rows_b - total_neg/227)*100 if val_rows_b > 0 else 0
print(f"\nStrategy B: 13 dental singleton + 1 neg singleton")
print(f"  Rows: {val_rows_b}, dental: {val_caries_b}, neg: {val_neg_b}")
print(f"  Deviation: dental={dev_d_b:.2f} pp, neg={dev_neg_b:.2f} pp")

# Strategy C: 4 neg + 10 from remaining size>1
four_neg = neg_s1[:4]
remaining_size = [g for g in group_stats if g['group_size'] > 1 and g not in selected_a]
remaining_size.sort(key=lambda x: -x['group_size'])
ten_large = remaining_size[:10]
selected_c = four_neg + ten_large
val_rows_c = sum(g['group_size'] for g in selected_c)
val_caries_c = sum(g['caries'] for g in selected_c)
val_neg_c = sum(g['neg'] for g in selected_c)
dev_d_c = abs(val_caries_c/val_rows_c - total_caries/227)*100 if val_rows_c > 0 else 0
dev_neg_c = abs(val_neg_c/val_rows_c - total_neg/227)*100 if val_rows_c > 0 else 0
print(f"\nStrategy C: 4 neg singleton + 10 largest remaining size>1")
print(f"  Rows: {val_rows_c}, dental: {val_caries_c}, neg: {val_neg_c}")
print(f"  Deviation: dental={dev_d_c:.2f} pp, neg={dev_neg_c:.2f} pp")

# Heuristic results for k neg singletons + (14-k) size>1
print(f"\nHeuristic results (k neg singletons + (14-k) size>1 groups):")
for k in range(0, 15):
    if k <= len(neg_s1):
        neg_sel = neg_s1[:k]
        remaining_s = [g for g in group_stats if g['group_size'] > 1 and g not in selected_a]
        remaining_s.sort(key=lambda x: -x['group_size'])
        size_sel = remaining_s[:(14-k)] if (14-k) <= len(remaining_s) else remaining_size
        if len(neg_sel) == k and len(size_sel) == (14-k):
            sel = neg_sel + size_sel
            vrows = sum(g['group_size'] for g in sel)
            vcaries = sum(g['caries'] for g in sel)
            vneg = sum(g['neg'] for g in sel)
            add_d = abs(vcaries/vrows - total_caries/227)*100 if vrows > 0 else 0
            add_neg = abs(vneg/vrows - total_neg/227)*100 if vrows > 0 else 0
            print(f"  k={k}: {vrows} rows, dental={vcaries}, neg={vneg}, dev dental={add_d:.2f} pp, dev neg={add_neg:.2f} pp")

# Print the best result from the heuristic
print(f"\nBest result among heuristics:")
best_k = None
best_dev = float('inf')
for k in range(0, 15):
    if k <= len(neg_s1):
        neg_sel = neg_s1[:k]
        remaining_s = [g for g in group_stats if g['group_size'] > 1 and g not in selected_a]
        remaining_s.sort(key=lambda x: -x['group_size'])
        size_sel = remaining_s[:(14-k)] if (14-k) <= len(remaining_s) else remaining_s
        if len(neg_sel) == k and len(size_sel) == (14-k):
            sel = neg_sel + size_sel
            vrows = sum(g['group_size'] for g in sel)
            vcaries = sum(g['caries'] for g in sel)
            vneg = sum(g['neg'] for g in sel)
            dev_d = abs(vcaries/vrows - total_caries/227)*100 if vrows > 0 else float('inf')
            dev_neg = abs(vneg/vrows - total_neg/227)*100 if vrows > 0 else float('inf')
            # Objective: minimize weighted sum of deviations
            score = dev_d + dev_neg
            if score < best_dev:
                best_dev = score
                best_k = k

if best_k is not None:
    print(f"\nBest heuristic: k={best_k} neg singletons")
    neg_sel = neg_s1[:best_k]
    remaining_s = [g for g in group_stats if g['group_size'] > 1 and g not in selected_a]
    remaining_s.sort(key=lambda x: -x['group_size'])
    size_sel = remaining_s[:(14-best_k)] if (14-best_k) <= len(remaining_s) else remaining_s
    sel = neg_sel + size_sel
    vrows = sum(g['group_size'] for g in sel)
    vcaries = sum(g['caries'] for g in sel)
    vneg = sum(g['neg'] for g in sel)
    print(f"  {best_k} neg + {(14-best_k)} size>1 groups: {vrows} rows, dental={vcaries}, neg={vneg}")
    print(f"  Deviation: dental={abs(vcaries/vrows - total_caries/227)*100:.2f} pp, neg={abs(vneg/vrows - total_neg/227)*100:.2f} pp")