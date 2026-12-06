"""Shared helpers for the tests of round 1 and later."""
import contextlib
import io
import json
import os

import aids

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make(aid, **over):
    """Default parameter set of an aid with some values changed."""
    p = {"aid": aid}
    p.update(aids.defaults(aid))
    p.update(over)
    return p


def ids(errors):
    return [e.split(":")[0] for e in errors]


def extra_path(name):
    return os.path.join(ROOT, "samples", "extra", name)


def load_extra(name):
    with open(extra_path(name), encoding="utf-8") as f:
        return json.load(f)


def run(argv):
    """Run aids.main and return (exit code, stdout text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        code = aids.main(argv)
    return code, buf.getvalue()


def cube_ascii_stl(path, size):
    """Write an ASCII STL of a cube with edge length size (mm)."""
    s = size
    v = [(0, 0, 0), (s, 0, 0), (s, s, 0), (0, s, 0), (0, 0, s), (s, 0, s), (s, s, s), (0, s, s)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)]
    with open(path, "w") as f:
        f.write("solid t\n")
        for a, b, c, d in faces:
            for tri in ((v[a], v[b], v[c]), (v[a], v[c], v[d])):
                f.write("facet normal 0 0 0\n outer loop\n")
                for x, y, z in tri:
                    f.write(f"  vertex {x} {y} {z}\n")
                f.write(" endloop\nendfacet\n")
        f.write("endsolid t\n")
