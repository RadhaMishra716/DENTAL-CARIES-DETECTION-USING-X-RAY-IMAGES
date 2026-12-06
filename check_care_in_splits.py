import os

files = os.listdir('splits')
care_files = [f for f in files if 'care' in f.lower()]
print('Care files in splits/:')
for f in care_files:
    print(f'  {f}')