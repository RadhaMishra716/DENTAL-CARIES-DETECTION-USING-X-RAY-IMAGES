import csv
import os

manifest_path = 'annotation_workspace/candidate_caries_manifest.csv'
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    rows = list(csv.DictReader(f))

# Check first few image_path values
for r in rows[:3]:
    path = r['image_path']
    print(f'image_path: {path}')
    print(f'  starts with Dental dataset: {path.startswith("Dental dataset/")}')
    
    # Try resolution step by step
    if path.startswith('Dental dataset/'):
        rest = path[len('Dental dataset/'):]
    else:
        rest = path
    dp = 'Pediatric dental disease detection dataset'
    print(f'  rest: {rest}')
    print(f'  rest starts with dp+: {rest.startswith(dp + "/")}')
    print(f'  rest == dp: {rest == dp}')
    if rest.startswith(dp + '/'):
        rel = rest[len(dp)+1:]
    elif rest == dp:
        rel = ''
    else:
        rel = rest
    print(f'  rel: {rel}')
    abs_path = os.path.normpath(os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 'Dental dataset', rel))
    print(f'  abs_path: {abs_path}')
    print(f'  exists: {os.path.exists(abs_path)}')
    print()