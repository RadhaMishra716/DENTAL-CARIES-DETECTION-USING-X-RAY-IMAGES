import csv

# Read all CSV headers
def get_csv_header(path):
    with open(path, 'r', newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        return header

csvs = {
    'train_split': 'splits/train.csv',
    'val_split': 'splits/val.csv',
    'test_split': 'splits/test.csv',
    'corrected_manifest': 'splits/corrected_dataset_manifest.csv',
    'all_splits': 'splits/all_splits.csv',
    'original_manifest': 'annotation_workspace/candidate_caries_manifest.csv',
}

for name, path in csvs.items():
    try:
        header = get_csv_header(path)
        print(f'{name}: {header}')
    except Exception as e:
        print(f'{name}: ERROR - {e}')