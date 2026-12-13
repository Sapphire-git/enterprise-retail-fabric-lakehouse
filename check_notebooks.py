"""Run from repository root. No downloads, paid services or Jupyter required."""
import json, subprocess, sys, os, tempfile
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
for path in sorted((root / "notebooks").glob("*.ipynb")):
    cells = [compile("".join(c["source"]), str(path), "exec")
             for c in json.loads(path.read_text(encoding="utf8"))["cells"]
             if c["cell_type"] == "code"]
    print("Compiled", path.name)
    if path.name[:2] not in {"01", "02", "03", "09", "re"}:
        continue
    with TemporaryDirectory() as temp:
        env = dict(subprocess=subprocess, sys=sys, os=os, tempfile=tempfile, ROOT=root, WORK=Path(temp), SEED=42, ORDERS=100, Path=Path)
        # Replace the Git clone/setup cell with this isolated local environment.
        for cell in cells[0 if path.name.startswith("retail_") else 1:]:
            exec(cell, env)
        print("Passed", path.name)
