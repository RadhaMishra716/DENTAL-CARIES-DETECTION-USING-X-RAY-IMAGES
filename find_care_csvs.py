import os

# Look for the cares CSVs
print("CSV files in splits/:")
for f in os.listdir('splits'):
    if 'care' in f.lower():
        print(f"  {f}")

# Also check root
print("\nCSV files in root:")
for f in os.listdir('.'):
    if f.endswith('.csv') and 'care' in f.lower() and not f.startswith('.'):
        print(f"  {f}")