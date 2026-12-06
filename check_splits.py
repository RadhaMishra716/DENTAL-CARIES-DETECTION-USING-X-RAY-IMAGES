import csv
import os

# Check all_splits.csv
print("=== all_splits.csv ===")
with open(os.path.join('splits', 'all_splits.csv'), 'r', newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
print(f'Rows: {len(rows)}')
# Column names should be clean with utf-8-sig
print(f'Columns: {list(rows[0].keys()) if rows else "no rows"}')
# Access by column name directly
if rows:
    print(f'UniqueId sample: {rows[0]["UniqueId"][:50]}')
    print(f'RelativeImagePath sample: {rows[0]["RelativeImagePath"][:80]}')
    print(f'RelativeMaskPath sample: {rows[0]["RelativeMaskPath"][:80]}')

# Get unique values for Split column
split_vals = set()
for r in rows:
    split_vals.add(r["Split"])
print(f'Split values: {split_vals}')

# Check splits per partition
splits_count = {}
for r in rows:
    s = r["Split"]
    splits_count[s] = splits_count.get(s, 0) + 1
print(f'Split distribution: {splits_count}')

# Check corrected_dataset_manifest.csv
print("\n=== corrected_dataset_manifest.csv ===")
with open(os.path.join('splits', 'corrected_dataset_manifest.csv'), 'r', newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
print(f'Rows: {len(rows)}')
print(f'Columns: {list(rows[0].keys()) if rows else "no rows"}')
if rows:
    print(f'unique_id sample: {rows[0]["unique_id"][:50]}')
    print(f'split sample: {rows[0]["split"][:50]}')

# Check train.csv
print("\n=== train.csv ===")
with open(os.path.join('splits', 'train.csv'), 'r', newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
print(f'Rows: {len(rows)}')
print(f'Columns: {list(rows[0].keys()) if rows else "no rows"}')

# Check val.csv
print("\n=== val.csv ===")
with open(os.path.join('splits', 'val.csv'), 'r', newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
print(f'Rows: {len(rows)}')
print(f'Columns: {list(rows[0].keys()) if rows else "no rows"}')

# Check test.csv
print("\n=== test.csv ===")
with open(os.path.join('splits', 'test.csv'), 'r', newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
print(f'Rows: {len(rows)}')
print(f'Columns: {list(rows[0].keys()) if rows else "no rows"}')

# Check train_caries.csv
print("\n=== train_caries.csv ===")
path = os.path.join('splits', 'train_caries.csv')
if os.path.exists(path):
    with open(path, 'r', newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    print(f'Rows: {len(rows)}')
    print(f'Columns: {list(rows[0].keys()) if rows else "no rows"}')
else:
    print("train_caries.csv does not exist")

# Check val_caries.csv
print("\n=== val_caries.csv ===")
path = os.path.join('splits', 'val_caries.csv')
if os.path.exists(path):
    with open(path, 'r', newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    print(f'Rows: {len(rows)}')
    print(f'Columns: {list(rows[0].keys()) if rows else "no rows"}')
else:
    print("val_cares.csv does not exist")

# Check test_caries.csv
print("\n=== test_caries.csv ===")
path = os.path.join('splits', 'test_caries.csv')
if os.path.exists(path):
    with open(path, 'r', newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    print(f'Rows: {len(rows)}')
    print(f'Columns: {list(rows[0].keys()) if rows else "no rows"}')
else:
    print("test_caries.csv does not exist")

# Check split_manifest.json
print("\n=== split_manifest.json ===")
with open(os.path.join('splits', 'split_manifest.json'), 'r', encoding='utf-8') as f:
    data = json.load(f)
print(f'Type: {type(data)}')
if isinstance(data, dict):
    print(f'Keys: {list(data.keys())}')
    for k, v in data.items():
        print(f'  {k}: {v}')
elif isinstance(data, list):
    print(f'Length: {len(data)}')
    for item in data[:5]:
        print(f'  {item}')