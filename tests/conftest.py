"""Shared fixtures: a tiny synthetic copy of the Children's dataset layout."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

H, W = 94, 200  # same aspect ratio as the real 2000x942 radiographs


def _make_image(rng, n_lesions):
    img = (rng.rand(H, W) * 60 + 80).astype(np.uint8)
    img = cv2.GaussianBlur(img, (5, 5), 0)
    mask = np.zeros((H, W), np.uint8)
    polys = []
    for _ in range(n_lesions):
        cx, cy = rng.randint(20, W - 20), rng.randint(15, H - 15)
        r = rng.randint(5, 10)
        pts = np.array([[cx - r, cy - r], [cx + r, cy - r], [cx + r, cy + r], [cx - r, cy + r]], np.int32)
        cv2.fillPoly(mask, [pts], 1)
        img[mask > 0] = 15  # lesions are darker, so a model can learn them
        polys.append(pts.flatten().astype(float).tolist())
    return img, mask, polys


@pytest.fixture(scope="session")
def fake_dataset(tmp_path_factory):
    base = tmp_path_factory.mktemp("data") / "Dental dataset"
    root = base / "Children's dental caries segmentation dataset"
    rng = np.random.RandomState(0)
    layout = {"Train": 10, "Test": 4, "Supplemental content-93": 6}
    made = {}
    for subset, n in layout.items():
        (root / subset / "images").mkdir(parents=True)
        (root / subset / "mask").mkdir(parents=True)
        coco = {"images": [], "annotations": [], "categories": [{"id": 1, "name": "caries"}]}
        for i in range(n):
            stem = f"cate1_{subset[:2].lower()}{i:03d}"
            if subset == "Test" and i < 2:  # exact duplicates of two Train images (known leak)
                src = made[("Train", i)]
                img, mask, polys = src
            else:
                img, mask, polys = _make_image(rng, n_lesions=0 if i == 3 else rng.randint(1, 3))
            if subset == "Train":
                made[(subset, i)] = (img, mask, polys)
            cv2.imwrite(str(root / subset / "images" / f"{stem}.png"), img)
            if subset == "Supplemental content-93" and i == 5:
                cv2.imwrite(str(root / subset / "mask" / f"{stem}_pseudo.png"), mask * 255)
            else:
                cv2.imwrite(str(root / subset / "mask" / f"{stem}.png"), mask * 255)
            coco["images"].append({"id": i + 1, "file_name": f"{stem}.png", "width": W, "height": H})
            for j, p in enumerate(polys):
                coco["annotations"].append({"id": len(coco["annotations"]) + 1, "image_id": i + 1,
                                            "category_id": 1, "segmentation": [p]})
        (root / subset / "annotations.json").write_text(json.dumps(coco))
    return base


@pytest.fixture(scope="session")
def prepared(fake_dataset, tmp_path_factory):
    from src.data.prepare import PrepareConfig, prepare

    out = tmp_path_factory.mktemp("prepared")
    inv, manifest, info = prepare(PrepareConfig(data_root=fake_dataset, out_dir=out, mask_source="coco",
                                                val_frac=0.2, test_frac=0.2, n_folds=3, seed=7), verbose=False)
    return {"out": out, "inv": inv, "manifest": manifest, "info": info}
