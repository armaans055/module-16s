import ast
import sys
from pathlib import Path


root = Path(__file__).resolve().parents[1]


def structure(path):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            calls = sorted({ast.unparse(item.func) for item in ast.walk(node) if isinstance(item, ast.Call)})
            yield f"{path.relative_to(root).as_posix()}:{node.lineno}-{node.end_lineno} {node.name} -> {', '.join(calls)}"


rows = [row for folder in ["boards", "thermal", "em", "insulation", "link", "firmware", "control", "mechanical", "spice", "twin"] for path in sorted((root / folder).glob("*.py")) for row in structure(path)]
if len(sys.argv) > 1:
    print(*[row for row in rows if sys.argv[1] in row], sep="\n")
else:
    (root / "control" / "structure.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")

