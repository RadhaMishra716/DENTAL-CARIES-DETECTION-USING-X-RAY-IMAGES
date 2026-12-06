import csv
import os

print("=" * 60)
print("READING 193-ROW MASK STRUCTURE")
print("=" * 60)

# Read all_splits.csv first
print("\n=== all_splits.csv ===")
with open('splits/all_splits.csv', 'r', newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
print(f"Total rows: {len(rows)}")
print(f"Columns: {list(rows[0].keys()) if rows else 'empty'}")

# Show first 3 rows mask-related data
for i, r in enumerate(rows[:3]):
    print(f"\nRow {i}:")
    print(f"  UniqueId: {r.get('UniqueId', 'N/A')}")
    print(f"  RelativeImagePath: {r.get('RelativeImagePath', 'N/A')[:80]}")
    print(f"  RelativeMaskPath: {r.get('RelativeMaskPath', 'N/A')[:80]}")

# Now read train_cares.csv
print(f"\n\n=== train_cares.csv ===")
with open('splits/train_cares.csv', 'r', newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
print(f"Total rows: {len(rows)}")
print(f"Columns: {list(rows[0].keys()) if rows else 'empty'}")

for i, r in enumerate(rows[:3]):
    print(f"\nRow {i}:")
    print(f"  UniqueId: {r.get('UniqueId', 'N/A')}")
    print(f"  RelativeImagePath: {r.get('RelativeImagePath', 'N/A')[:80]}")
    print(f"  RelativeMaskPath: {r.get('RelativeMaskPath', 'N/A')[:80]}")

# val_cares.csv
print(f"\n\n=== val_cares.csv ===")
with open('splits/val_cares.csv', 'r', newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
print(f"Total rows: {len(rows)}")
print(f"Columns: {list(rows[0].keys()) if rows else 'empty'}")

for i, r in enumerate(rows[:3]):
    print(f"\nRow {i}:")
    print(f"  UniqueId: {r.get('UniqueId', 'N/A')}")
    print(f"  RelativeImagePath: {r.get('RelativeImagePath', 'N/A')[:80]}")
    print(f"  RelativeMaskPath: {r.get('RelativeMaskPath', 'N/A')[:80]}")

# test_cares.csv
print(f"\n\n=== test_cares.csv ===")
with open('splits/test_cares.csv', 'r', newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
print(f"Total rows: {len(rows)}")
print(f"Columns: {list(rows[0].keys()) if rows else 'empty'}")

for i, r in enumerate(rows[:3]):
    print(f"\nRow {i}:")
    print(f"  UniqueId: {r.get('UniqueId', 'N/A')}")
    print(f"  RelativeImagePath: {r.get('RelativeImagePath', 'N/A')[:80]}")
    print(f"  RelativeMaskPath: {r.get('RelativeMaskPath', 'N/A')[:80]}")