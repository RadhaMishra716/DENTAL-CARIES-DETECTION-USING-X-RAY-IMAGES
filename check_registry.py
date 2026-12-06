import json
import os

# Check split_registry.json
print("=== split_registry.json ===")
with open(os.path.join('splits', 'split_registry.json'), 'r', encoding='utf-8') as f:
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

# Check annotation_api.py
print("\n=== annotation_api.py key functions ===")
with open('app/annotation_api.py', 'r', encoding='utf-8') as f:
    content = f.read()
# Print first 500 chars
print(content[:500])

# Check dataset.py
print("\n=== dataset.py key columns ===")
with open('src/data/dataset.py', 'r', encoding='utf-8') as f:
    content = f.read()
# Find the DentalCariesDataset class
import re
match = re.search(r'class DentalCariesDataset.*?:', content, re.DOTALL)
if match:
    print(content[match.start():match.start()+500])