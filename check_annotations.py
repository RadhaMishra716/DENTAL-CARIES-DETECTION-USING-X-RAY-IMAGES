import json, os

base = r'C:\Users\sonam\OneDrive\Desktop\DCD'
d = os.path.join(base, 'annotation_workspace', 'labelme_review_workspace', 'annotations_to_edit')
files = os.listdir(d)
count = 0
for f in files[:10]:
    try:
        with open(os.path.join(d, f)) as fh:
            json_data = json.load(fh)
        shapes = json_data.get('shapes', [])
        labels = [s.get('label', '') for s in shapes]
        has_candidate = any('candidate' in l for l in labels)
        has_lesion = any('lesion' in l.lower() for l in labels)
        if has_candidate or has_lesion:
            print(f'{f}: {labels}')
            count += 1
    except Exception as e:
        print(f'{f}: error {e}')
print(f'Found {count} files with lesion/candidate labels in first 10')