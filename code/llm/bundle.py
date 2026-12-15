"""Build standalone private Kaggle notebooks from an explicit source allowlist."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = (
    "configs/E2.yaml", "configs/E2_zero_shot.yaml", "configs/data.json",
    "code/preprocessing/dataset.py", "code/evaluation/evaluate.py",
    "code/llm/data.py", "code/llm/experiment.py", "code/llm/benchmark.py",
    "code/llm/score.py", "code/llm/workflow.py", "code/llm/requirements.txt",
)


def build(destination):
    sources = {name: (ROOT / name).read_text(encoding="utf-8") for name in FILES}
    setup = """from pathlib import Path
from tempfile import mkdtemp
PROJECT = Path(mkdtemp(prefix="sinobridge-", dir="/tmp"))
""" + f"sources = {sources!r}\n" + """
for name, text in sources.items():
    target = PROJECT / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
"""
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("llm_finetuning.ipynb", "llm_benchmark.ipynb"):
        notebook = json.loads((ROOT / "code" / name).read_bytes())
        notebook["cells"].insert(1, dict(id="sources", cell_type="code", metadata={}, outputs=[],
                                         execution_count=None, source=setup.splitlines(keepends=True)))
        for cell in notebook["cells"]:
            if cell["cell_type"] == "code":
                cell.update(outputs=[], execution_count=None)
        (destination / name).write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8")
        print(destination / name)


if __name__ == "__main__":
    build(ROOT / "artifacts/processed/e2_llm/notebooks")
