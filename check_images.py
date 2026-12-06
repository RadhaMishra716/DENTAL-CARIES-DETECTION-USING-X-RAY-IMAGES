import os, json

base = r'C:\Users\sonam\OneDrive\Desktop\DCD'
d = os.path.join(base, 'annotation_workspace', 'labelme_review_workspace', 'images')
files = os.listdir(d)
print(f'Labelme review workspace images: {len(files)}')
for f in files[:5]:
    print(f'  {f}')