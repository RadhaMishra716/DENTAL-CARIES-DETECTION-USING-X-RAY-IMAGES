import csv
import os
import hashlib
from collections import defaultdict, Counter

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

# For each group, compute class counts
print(f"\nTrain source-image group class composition ({len(path_to_rows)} groups):")
print(f"{'Group Size':>6} {'dental_caries':>14} {'caries_negative_control':>25} {'Both Classes':>12} {'Total':>6}")

group_class_stats = []
for abs_path, rows_in_group in sorted(path_to_rows.items(), key=lambda x: len(x[1]), reverse=True):
    group_size = len(rows_in_group)
    caries_count = sum(1 for r in rows_in_group if r['class_name'] == 'dental_caries')
    neg_count = sum(1 for r in rows_in_group if r['class_name'] == 'caries_negative_control')
    both_classes = (caries_count > 0 and neg_count > 0)
    total_in_group = group_size
    
    print(f"{group_size:>6} {caries_count:>14} {neg_count:>25} {'Yes' if both_classes else 'No':>12} {total_in_group:>6}")
    
    group_class_stats.append({
        'group_size': group_size,
        'caries_count': caries_count,
        'neg_count': neg_count,
        'both_classes': both_classes,
        'abs_path': abs_path,
        'rows': rows_in_group
    })

# Summary totals
total_caries = sum(s['caries_count'] for s in group_class_stats)
total_neg = sum(s['neg_count'] for s in group_class_stats)
print(f"\nTotal across all 70 Train groups:")
print(f"  dental_caries: {total_caries}")
print(f"  caries_negative_control: {total_neg}")
print(f"  Total rows: {total_caries + total_neg}")

# Verify against direct count
direct_caries = sum(1 for r in train_rows if r['class_name'] == 'dental_caries')
direct_neg = sum(1 for r in train_rows if r['class_name'] == 'caries_negative_control')
print(f"\nDirect count from {len(train_rows)} Train rows:")
print(f"  dental_caries: {direct_caries}")
print(f"  caries_negative_control: {direct_neg}")
print(f"  Total: {direct_caries + direct_neg}")

# Check if total matches
print(f"\nMatch: {total_caries == direct_caries and total_neg == direct_neg}")