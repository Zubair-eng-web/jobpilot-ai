from contextlib import contextmanager

from app.database import session_scope


@contextmanager
def db_session():
    with session_scope() as s:
        yield s


def g(obj, *names, default=None):
    for n in names:
        if hasattr(obj, n):
            v = getattr(obj, n)
            if v is not None:
                return v
    return default
