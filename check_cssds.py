import os

cssds_dir = os.path.join('Dental dataset', "Children's dental caries segmentation dataset")
if os.path.exists(cssds_dir):
    print('Children dental caries segmentation dataset contents:')
    for item in os.listdir(cssds_dir):
        item_path = os.path.join(cssds_dir, item)
        if os.path.isdir(item_path):
            print(f'  {item}/')
            # List subdirectory contents
            for sub in os.listdir(item_path)[:5]:
                print(f'    {sub}')
        else:
            print(f'  {item}')