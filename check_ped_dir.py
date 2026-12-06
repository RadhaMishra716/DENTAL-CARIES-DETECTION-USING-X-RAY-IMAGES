import os

ped_dir = os.path.join('Dental dataset', 'Pediatric dental disease detection dataset')
if os.path.exists(ped_dir):
    print(f'Pediatric dental disease detection dataset exists')
    for root, dirs, files in os.walk(ped_dir):
        level = root.replace(ped_dir, '').count(os.sep)
        if level < 3:
            indent = ' ' * 2 * level
            print(f'{indent}{os.path.basename(root)}/')
            subindent = ' ' * 2 * (level + 1)
            for f in files:
                if f.endswith('.png'):
                    print(f'{subindent}{f}')
        else:
            break
else:
    print('Pediatric dental disease detection dataset does NOT exist')