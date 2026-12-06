import csv, json, os

root = r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset\Pediatric dental disease detection dataset'

with open(r'C:\Users\sonam\OneDrive\Desktop\DCD\annotation_workspace\candidate_caries_manifest.csv', 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

# Find label files for cate1_000
for r in rows:
    if 'cate1_000' in r['image_id']:
        print('Image ID:', r['image_id'])
        print('Source annotation:', r['source_annotation'])
        print('Source dataset:', r['source_dataset'])
        print('Notes:', r['notes'])
        print()
        # Try to find the label file
        label_path = r['source_annotation']
        print('Label path from manifest:', label_path)
        # Resolve the label path
        if label_path.startswith('Dental dataset/'):
            rest = label_path[len('Dental dataset/'):]
        else:
            rest = label_path
        dataset_prefix = 'Pediatric dental disease detection dataset'
        if rest.startswith(dataset_prefix + '/'):
            relative_path = rest[len(dataset_prefix) + 1:]
        else:
            relative_path = rest
        resolved_label = os.path.join(root, relative_path)
        print('Resolved label path:', resolved_label)
        print('Exists:', os.path.exists(resolved_label))
        if os.path.exists(resolved_label):
            with open(resolved_label, 'r') as lf:
                label_data = json.load(lf)
                print('Label data keys:', list(label_data.keys()))
                print('Label data:', json.dumps(label_data, indent=2)[:500])
        print()
"