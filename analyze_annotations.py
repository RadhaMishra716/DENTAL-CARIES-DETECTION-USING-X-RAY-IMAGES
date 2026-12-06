import json, os

base = r'C:\Users\sonam\OneDrive\Desktop\DCD'
d = os.path.join(base, 'annotation_workspace', 'labelme_review_workspace', 'annotations_to_edit')
files = os.listdir(d)
candidate_count = 0
lesion_count = 0
other_count = 0
for f in files:
    try:
        with open(os.path.join(d, f)) as fh:
            json_data = json.load(fh)
        shapes = json_data.get('shapes', [])
        labels = [s.get('label', '') for s in shapes]
        has_candidate = any('candidate' in l for l in labels)
        has_lesion = any('lesion' in l.lower() for l in labels)
        if has_candidate and not has_lesion:
            candidate_count += 1
        elif has_lesion:
            lesion_count += 1
        else:
            other_count += 1
    except:
        other_count += 1
print(f'Candidate only (no lesion polygon): {candidate_count}')
print(f'Lesion polygon found: {lesion_count}')
print(f'Other/empty: {other_count}')
print(f'Total files: {len(files)}')