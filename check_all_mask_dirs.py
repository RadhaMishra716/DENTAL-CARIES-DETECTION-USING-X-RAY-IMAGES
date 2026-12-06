import os

def check_dir(name, path):
    if os.path.exists(path):
        print(f'{name} images:')
        print(f'  {sorted(os.listdir(os.path.join(path, "images")))[:10]}')
        print(f'{name} mask:')
        mask_files = os.listdir(os.path.join(path, 'mask'))
        print(f'  {sorted(mask_files)[:15]} (total: {len(mask_files)})')
        # Check for pseudo
        pseudo = [m for m in mask_files if 'pseudo' in m.lower()]
        print(f'  pseudo masks: {len(pseudo)}')
        # Check for uncertain/verified
        for suffix in ['uncertain', 'verified']:
            matches = [m for m in mask_files if suffix in m.lower()]
            if matches:
                print(f'  {suffix} masks: {matches[:5]}')
    else:
        print(f'{name} directory does not exist: {path}')

# Check all three splits
for split in ['Train', 'Val', 'Test']:
    base = os.path.join('Dental dataset', "Children's dental caries segmentation dataset", split)
    check_dir(split, base)