import os

# List all CSV files in splits directory
csv_files = [f for f in os.listdir('splits') if f.endswith('.csv')]
print('CSV files in splits/:')
for f in sorted(csv_files):
    print(f'  {f}')

# Also check root
root_csvs = [f for f in os.listdir('.') if f.endswith('.csv') and not f.startswith('.')]
print('\nCSV files in root:')
for f in sorted(root_csvs):
    print(f'  {f}')