import os

# Find all train_cares.csv files
for root, dirs, files in os.walk('.'):
    for f in files:
        if 'train_care' in f.lower() and f.endswith('.csv'):
            print(os.path.join(root, f))

# Also find val_cares and test_cares
print("\nVal cares:")
for root, dirs, files in os.walk('.'):
    for f in files:
        if 'val_care' in f.lower() and f.endswith('.csv'):
            print(os.path.join(root, f))

print("\nTest cares:")
for root, dirs, files in os.walk('.'):
    for f in files:
        if 'test_care' in f.lower() and f.endswith('.csv'):
            print(os.path.join(root, f))