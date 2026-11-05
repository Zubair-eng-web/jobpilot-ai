from pathlib import Path

p = Path("app/mcp_server.py")
text = p.read_text(encoding="utf-8")
block = Path("tests/github_tools_block.txt").read_text(encoding="utf-8-sig")

if "github_repo_summary" in text:
    raise SystemExit("GitHub tools pehle se maujood hain. Kuch nahi badla.")

marker = 'if __name__ == "__main__":'
if marker not in text:
    raise SystemExit("mcp_server.py mein __main__ wali line nahi mili.")

Path("app/mcp_server.py.bak").write_text(text, encoding="utf-8")
p.write_text(text.replace(marker, block + marker, 1), encoding="utf-8")
print("7 GitHub tools add ho gaye. Backup: app/mcp_server.py.bak")
