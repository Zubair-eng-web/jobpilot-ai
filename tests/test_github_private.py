import io
import os
import tempfile
import zipfile

from app.services.github_private import _safe_extract, download_repo

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as z:
    z.writestr("owner-repo-abc/app.py", "print('hi')\n")
    z.writestr("owner-repo-abc/sub/ok.txt", "ok")
    z.writestr("owner-repo-abc/.env", "SECRET=1")
    z.writestr("owner-repo-abc/../evil.txt", "bad")

d = tempfile.mkdtemp()
dest = os.path.join(d, "out")
res = _safe_extract(buf.getvalue(), dest)
assert os.path.exists(os.path.join(dest, "app.py"))
assert os.path.exists(os.path.join(dest, "sub", "ok.txt"))
assert not os.path.exists(os.path.join(dest, ".env")), ".env must not be extracted"
assert not os.path.exists(os.path.join(d, "evil.txt")), "zip-slip escaped"
assert not os.path.exists(os.path.join(dest, "evil.txt"))
assert res["files"] == 2 and res["skipped"] == 2, res
print("safe extract OK:", res)

assert download_repo("bad repo")["ok"] is False
print("validation OK (no network used)")
