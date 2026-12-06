import csv

# Check all_splits with UTF-8-SIG encoding
with open('splits/all_splits.csv', 'r', newline='', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    header = next(reader)
    print('all_splits with UTF-8-SIG:', header)

# Check corrected manifest
with open('splits/corrected_dataset_manifest.csv', 'r', newline='', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    print('corrected_manifest:', header)

# Check original manifest
with open('annotation_workspace/candidate_caries_manifest.csv', 'r', newline='', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    print('original_manifest:', header)

# Check generated splits
with open('splits/train.csv', 'r', newline='', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    print('train_split:', header)

with open('splits/val.csv', 'r', newline='', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    print('val_split:', header)

with open('splits/test.csv', 'r', newline='', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    print('test_split:', header)