import os

csv_files = [f for f in os.listdir('.') if f.endswith('.csv') and not f.startswith('.')]
print('CSV files in root:')
for f in sorted(csv_files):
    print(f'  {f}')