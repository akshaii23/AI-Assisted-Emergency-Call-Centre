"""Quick syntax check — run with: python check_syntax.py"""
import ast
import pathlib
import sys

errors = []
for f in sorted(pathlib.Path("app").rglob("*.py")):
    try:
        ast.parse(f.read_text(encoding="utf-8"))
    except SyntaxError as e:
        errors.append(f"SYNTAX ERROR in {f}: {e}")

if errors:
    for err in errors:
        print(err, file=sys.stderr)
    sys.exit(1)
else:
    print(f"Syntax OK — {sum(1 for _ in pathlib.Path('app').rglob('*.py'))} files checked")
