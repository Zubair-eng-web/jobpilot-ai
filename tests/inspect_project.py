import importlib
import inspect
import re

for name in ("app.models", "app.database", "app.llm"):
    print("=" * 60)
    print(name)
    try:
        m = importlib.import_module(name)
        for n, o in vars(m).items():
            if n.startswith("_"):
                continue
            if inspect.isclass(o) and o.__module__ == name:
                cols = [c.name for c in getattr(o, "__table__").columns] if hasattr(o, "__table__") else []
                print("  class", n, cols)
            elif inspect.isfunction(o) and o.__module__ == name:
                print("  def", n, str(inspect.signature(o)))
            elif not inspect.ismodule(o) and not inspect.isclass(o) and not callable(o):
                print("  var", n)
    except Exception as e:
        print("  ERROR", e)

print("=" * 60)
print("app/mcp_server.py (first tool + imports)")
src = open("app/mcp_server.py", encoding="utf-8").read().splitlines()
for i, line in enumerate(src[:25]):
    print(line)
for i, line in enumerate(src):
    if "tool" in line and line.strip().startswith("@"):
        print("...")
        print("\n".join(src[i:i + 18]))
        break
