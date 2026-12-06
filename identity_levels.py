import csv
import os
import hashlib

# Read manifest
manifest_path = r'C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv'
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

print(f'Total manifest rows: {len(rows)}')
print(f'Unique image_ids: {len(set(r["image_id"] for r in rows))}')

# Group by source path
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

# Build path -> image_ids mapping
path_to_ids = {}
for r in rows:
    abs_path = resolve_path(r['image_path'])
    if abs_path not in path_to_ids:
        path_to_ids[abs_path] = []
    path_to_ids[abs_path].append(r['image_id'])

# Show path stats
print(f'\\nDistinct source paths: {len(path_to_ids)}')
multi_paths = {k: v for k, v in path_to_ids.items() if len(v) > 1}
print(f'Paths with multiple IDs: {len(multi_paths)}')
singleton_paths = {k: v for k, v in path_to_ids.items() if len(v) == 1}
print(f'Singleton paths: {len(singleton_paths)}')

# Show multi-path details
print('\\n=== Multi-path groups (source image with multiple candidate rows) ===')
for path, ids in sorted(multi_paths.items())[:5]:
    print(f'\\nPath: {os.path.basename(path)}')
    print(f'  IDs ({len(ids)}):')
    for iid in ids:
        row = [r for r in rows if r['image_id'] == iid][0]
        print(f'    {iid} | class={row["class_name"]} | annot_status={row["annotation_status"]} | reviewer_status={row["reviewer_status"]}')

# Show specific examples requested
print('\\n=== Specific examples ===')

# ped_Train_cate2_003
print('\\n--- ped_Train_cate2_003 ---')
cate2_003_ids = [r['image_id'] for r in rows if 'cate2_003' in r['image_id']]
print(f'  IDs with cate2_003 in image_id: {cate2_003_ids}')
for iid in cate2_003_ids:
    row = [r for r in rows if r['image_id'] == iid][0]
    abs_path = resolve_path(row['image_path'])
    row_hash = hashlib.sha256(open(abs_path, 'rb').read()).hexdigest() if os.path.exists(abs_path) else 'N/A'
    print(f'    {iid}')
    print(f'      class={row["class_name"]}')
    print(f'      path={os.path.basename(abs_path)}')
    print(f'      sha256={row_hash[:16]}...')
    print(f'      reviewer_status={row["reviewer_status"]}')
    # Find associated JSON
    json_path = abs_path.replace('images', 'labels').replace('.png', '.json')
    print(f'      json_exists={os.path.exists(json_path)}')

# ped_Train_cate5_010
print('\\n--- ped_Train_cate5_010 ---')
cate5_010_ids = [r['image_id'] for r in rows if 'cate5_010' in r['image_id']]
print(f'  IDs with cate5_010 in image_id: {cate5_010_ids}')
for iid in cate5_010_ids:
    row = [r for r in rows if r['image_id'] == iid][0]
    abs_path = resolve_path(row['image_path'])
    row_hash = hashlib.sha256(open(abs_path, 'rb').read()).hexdigest() if os.path.exists(abs_path) else 'N/A'
    print(f'    {iid}')
    print(f'      class={row["class_name"]}')
    print(f'      path={os.path.basename(abs_path)}')
    print(f'      sha256={row_hash[:16]}...')
    print(f'      reviewer_status={row["reviewer_status"]}')
    json_path = abs_path.replace('images', 'labels').replace('.png', '.json')
    print(f'      json_exists={os.path.exists(json_path)}')

# Negative singleton
print('\\n=== Negative singleton example ===')
neg_ids = [r['image_id'] for r in rows if r['class_name'] == 'caries_negative_control' and r['image_id'].startswith('ped_Train_')]
print(f'  Total neg control IDs: {len(neg_ids)}')
# First negative singleton by path
for iid in neg_ids[:1]:
    row = [r for r in rows if r['image_id'] == iid][0]
    abs_path = resolve_path(row['image_path'])
    print(f'    {iid}')
    print(f'      class={row["class_name"]}')
    print(f'      path={os.path.basename(abs_path)}')
    print(f'      reviewer_status={row["reviewer_status"]}')
    json_path = abs_path.replace('images', 'labels').replace('.png', '.json')
    print(f'      json_exists={os.path.exists(json_path)}')