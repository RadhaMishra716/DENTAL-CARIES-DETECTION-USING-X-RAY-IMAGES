import os
care_files = [f for f in os.listdir('.') if 'care' in f.lower() and f.endswith('.csv')]
print('Care files in root:')
for f in care_files:
    print(f'  {f}')