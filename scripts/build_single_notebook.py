"""Build a single self-contained Colab notebook with the project code embedded.

Usage: python scripts/build_single_notebook.py . notebooks_out/DCD_Caries_Colab_OneFile.ipynb
(Output is a generated artifact; it is not committed.)
"""
import base64, io, json, sys, zipfile
from pathlib import Path
repo = Path(sys.argv[1]); out = Path(sys.argv[2])
sys.path.insert(0, str(repo / "scripts"))
import build_colab_notebook as b

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for p in ["requirements.txt", *map(str, sorted((repo / "src").rglob("*.py"))), *map(str, sorted((repo / "scripts").glob("*.py"))),
              "tests/conftest.py", "tests/test_pipeline.py"]:
        p = Path(p); rel = p.relative_to(repo) if p.is_absolute() else Path(p)
        z.write(repo / rel, f"dcd/{rel.as_posix()}")
b64 = base64.b64encode(buf.getvalue()).decode()

cells = []
for kind, text in b.CELLS:
    if kind == "code" and text.startswith("CODE_SOURCE ="):
        text = text.replace("CODE_SOURCE = 'upload'      # 'upload' or 'github'", "CODE_SOURCE = 'embedded'    # code is inside this notebook")
        text = text.replace("DATA_SOURCE = 'figshare'    # 'figshare', 'upload' or 'drive'", "DATA_SOURCE = 'upload'      # 'upload' (pick your dataset zip), 'drive', or 'figshare'")
    if kind == "code" and "Pick DCD_colab_training.zip" in text:
        lines = [b64[i:i + 8000] for i in range(0, len(b64), 8000)]
        text = ("# The whole project code is embedded below (base64 zip of src/, scripts/, tests/). Just run this cell.\n"
                "import base64, io, zipfile, os\nCODE_B64 = (\n" + "\n".join(f"    '{l}'" for l in lines) + "\n)\n"
                "if not os.path.isdir('/content/dcd'):\n"
                "    zipfile.ZipFile(io.BytesIO(base64.b64decode(CODE_B64))).extractall('/content')\n"
                "%cd /content/dcd\n!pip -q install -r requirements.txt\nprint('code ready:', os.listdir('/content/dcd'))")
    if kind == "markdown" and text.startswith("### Settings"):
        text = text.replace("**Code:** `CODE_SOURCE = 'upload'` asks you to pick `DCD_colab_training.zip` from your computer. `'github'` clones the repository instead.",
                            "**Code:** already inside this notebook. Nothing to upload.")
        text = text.replace("* `'upload'`: you pick your own `Dental dataset.zip` from your computer (slow for 1.5 GB).",
                            "* `'upload'` (default): you pick your own `Dental dataset.zip` from your computer. Large files upload slowly; if it stalls, put the zip on Drive and use `'drive'`.")
    if kind == "code" and "pytest -q tests/test_pipeline.py" in text:
        text = text.replace('-k "not overfit"', '-k "not overfit and not notebook"')
    if kind == "markdown" and text.startswith("### Get the code"):
        text = "### Get the code (embedded, no upload)"
    cells.append((kind, text))
out.write_text(json.dumps(b.to_nb(cells), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(out, out.stat().st_size, "bytes,", len(cells), "cells")
