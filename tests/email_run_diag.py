"""Runs the real email functions once and prints full errors.
Usage: python -m tests.email_run_diag [alert|monitor|both]
These are the same functions the scheduler runs, so they may save jobs,
mark emails as read and send a notification, like a normal daily run.
"""
import inspect
import os
import re
import sys
import time
import traceback
from pathlib import Path

env_file = Path(".env")
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

which = sys.argv[1].lower() if len(sys.argv) > 1 else "both"


def clean(s, n=1500):
    text = re.sub(r"https?://\S+", "<url>", str(s))
    return text.encode("ascii", "replace").decode("ascii")[:n]


def run(label, fn):
    print("=== " + label + " ===")
    sig = inspect.signature(fn)
    print("signature:", clean(sig))
    required = [
        p.name for p in sig.parameters.values()
        if p.default is inspect.Parameter.empty
        and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)
    ]
    if required:
        print("[SKIP] needs arguments:", required)
        return
    start = time.time()
    try:
        result = fn()
        print("[OK] finished in", round(time.time() - start, 1), "s")
        print("result:", clean(repr(result), 1200))
    except Exception:
        print("[FAIL] full error:")
        print(clean(traceback.format_exc(), 4000))


def load_and_run(label, module, name):
    try:
        mod = __import__(module, fromlist=[name])
        fn = getattr(mod, name)
    except Exception:
        print("[FAIL] import " + label)
        print(clean(traceback.format_exc(), 3000))
        return
    run(label, fn)


if which in ("alert", "both"):
    load_and_run("alert_reader.run_alert_reader", "app.services.alert_reader", "run_alert_reader")
if which in ("monitor", "both"):
    load_and_run("email_monitor.check_emails", "app.services.email_monitor", "check_emails")
