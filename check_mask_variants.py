import os

# Check for uncertain/verified/pseudo variants in Train
train_mask_dir = os.path.join('Dental dataset', 'caries_masks', 'Train')
if os.path.exists(train_mask_dir):
    all_masks = os.listdir(train_mask_dir)
    print(f'Total mask files in Train: {len(all_masks)}')
    
    # Check for any mask variants beyond _caries_mask.png
    for suffix in ['_uncertain_mask.png', '_verified_mask.png', '_pseudo_mask.png', '_caries_mask.png']:
        count = sum(1 for m in all_masks if m.endswith(suffix))
        print(f'  {suffix}: {count}')
    
    # Check for any mask with different suffixes
    suffixes = set()
    for m in all_masks:
        # Extract the suffix after the last underscore
        parts = m.rsplit('_', 1)
        if len(parts) == 2:
            suffixes.add(parts[1])
    print(f'\nUnique suffixes: {sorted(suffixes)}')
    
    # Look for any masks that might have uncertain/verified/pseudo
    for m in all_masks:
        if 'uncertain' in m.lower() or 'verified' in m.lower() or 'pseudo' in m.lower():
            print(f'  Special mask: {m}')