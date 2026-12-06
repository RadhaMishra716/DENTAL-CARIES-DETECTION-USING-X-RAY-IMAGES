import os

# Walk the Dental dataset directory tree and find .png files
png_count = 0
for root, dirs, files in os.walk('Dental dataset'):
    for f in files:
        if f.endswith('.png'):
            png_count += 1
            filepath = os.path.join(root, f)
            if png_count <= 20:
                print(f'  {filepath}')

print(f'\nTotal .png files found: {png_count}')