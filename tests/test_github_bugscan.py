import os
import tempfile

from app.services.github_bugscan import scan_path, scan_repo

d = tempfile.mkdtemp()
fake_key = "abcd1234" + "efgh5678" + "ijkl"
open(os.path.join(d, "app.py"), "w").write(
    "import subprocess\n"
    "API_KEY = '" + fake_key + "'\n"
    "subprocess.run('ls', shell=True)\n"
    "try:\n    x = eval('1+1')\nexcept:\n    pass\n"
    "# TODO fix later\n"
)
open(os.path.join(d, ".env"), "w").write("A=1\n")
os.makedirs(os.path.join(d, "node_modules"))
open(os.path.join(d, "node_modules", "skip.py"), "w").write("eval('x')\n")

r = scan_path(d)
rules = {f["rule"] for f in r["findings"]}
for need in ["hardcoded-secret", "shell-true", "eval-exec", "bare-except", "todo-fixme", "env-file-committed"]:
    assert need in rules, "missing rule: " + need
assert all("node_modules" not in f["file"] for f in r["findings"])
assert all(fake_key not in f["snippet"] for f in r["findings"]), "secret leaked in snippet"
print("scan OK:", r["counts"])

assert scan_repo("bad repo")["ok"] is False
assert scan_repo("nobody/not-downloaded-xyz")["ok"] is False
print("repo validation OK (no network, no Gemini)")
