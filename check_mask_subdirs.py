import os

# Check Train mask subdirectory
train_mask_dir = os.path.join('Dental dataset', 'caries_masks', 'Train')
if os.path.exists(train_mask_dir):
    print('Train mask files (first 30):')
    mask_files = os.listdir(train_mask_dir)[:30]
    for mf in mask_files:
        print(f'  {mf}')
    # Check for specific patterns
    uncertain = [m for m in os.listdir(train_mask_dir) if 'uncertain' in m.lower()]
    verified = [m for m in os.listdir(train_mask_dir) if 'verified' in m.lower()]
    pseudo = [m for m in os.listdir(train_mask_dir) if 'pseudo' in m.lower()]
    print(f'\n  uncertain: {len(uncertain)}')
    print(f'  verified: {len(verified)}')
    print(f'  pseudo: {len(pseudo)}')
    if uncertain:
        print(f'  uncertain samples: {sorted(uncertain)[:5]}')
    if verified:
        print(f'  verified samples: {sorted(verified)[:5]}')
    if pseudo:
        print(f'  pseudo samples: {sorted(pseudo)[:5]}')
else:
    print('Train mask directory does not exist')

# Check Val mask subdirectory
val_mask_dir = os.path.join('Dental dataset', 'caries_masks', 'Val')
if os.path.exists(val_mask_dir):
    print('\nVal mask files (first 20):')
    mask_files = os.listdir(val_mask_dir)[:20]
    for mf in mask_files:
        print(f'  {mf}')
else:
    print('\nVal mask directory does not exist')

# Check Test mask subdirectory
test_mask_dir = os.path.join('Dental dataset', 'caries_masks', 'Test')
if os.path.exists(test_mask_dir):
    print('\nTest mask files (first 20):')
    mask_files = os.listdir(test_mask_dir)[:20]
    for mf in mask_files:
        print(f'  {mf}')
else:
    print('\nTest mask directory does not exist')