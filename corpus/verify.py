"""Load the corpus and check a reducer's results against it.

Standard library only. As a library:

    from verify import benchmarks, problems, needs_whole_result
    for b in benchmarks("C", max_chars=10**6, max_steps=10**6):
        status, steps, result = my_reducer(b["term"], b["mode"], b["fuel"],
                                           print_all=needs_whole_result(b))
        print(b["id"], problems(b, status, steps, result) or "ok")

`benchmarks` yields each benchmark with its term written out in full (stored
references expanded, family F's recipes built), so `b["term"]` is plain text.
`max_chars` and `max_steps` skip, before anything is expanded, terms longer
than that and benchmarks with a larger or no step count (no count: only a
sharing reducer finishes them; their fuel is in the billions).
`needs_whole_result(b)` is False when only the status, steps and head are
compared: such results (weak head normal forms above all) can run to
gigabytes printed, so print only the first few atoms.
`problems` returns how a result misses the expectation ([] when it meets it).

D2, D3 and D5 terms name subterms stored in ../data/d2, d3, d5 (the row's
`defs`): the corpus needs those files beside it. Written out, D2's terms come
to about 5.5 GB in all (up to 64 MB each); expanded subterms are cached up to
CACHE_MAX characters.

As a script it runs the suite's small reference reducer (../bench/mini.py,
the textbook rules, normal order) on every benchmark it can, as a check of
this file and an example of its use:

    python3 corpus/verify.py [FAMILY ...] [--max-chars N] [--max-steps N]
"""

from __future__ import annotations

import gzip
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


# --- reading the corpus ------------------------------------------------------

def _lines(family):
    plain, packed = HERE / f"{family}.jsonl", HERE / f"{family}.jsonl.gz"
    if plain.exists():
        return plain.read_text(encoding="utf-8").splitlines()
    with gzip.open(packed, "rt", encoding="utf-8") as f:
        return f.read().splitlines()


_DEFS: dict = {}
CACHE_MAX = 200_000_000  # characters of expanded subterms kept between rows


def expand(term, defs_path):
    """Write out a term that uses stored subterms: every `@name` becomes the
    stored term for `name` in parentheses, recursively. `defs_path` (a row's
    `defs`) is a gzipped JSON object {name: term} under the repository root."""
    if defs_path not in _DEFS:
        with gzip.open(ROOT / defs_path, "rt", encoding="utf-8") as f:
            _DEFS[defs_path] = (json.load(f), {})
    defs, done = _DEFS[defs_path]
    if sum(map(len, done.values())) > CACHE_MAX:
        done.clear()

    def full(name):
        if name not in done:
            done[name] = sub(defs[name])
        return done[name]

    def sub(text):
        return re.sub(r"@([0-9a-f]+)", lambda m: f"({full(m.group(1))})", text)
    return sub(term)


def _nest(n, f, x):
    inner = f"{f} {x}" if " " not in x else f"{f} ({x})"
    return f"{f} (" * (n - 1) + inner + ")" * (n - 1)


def _tree(n):
    t = "x"
    for _ in range(n):
        t = f"{t} ({t})" if " " in t else f"{t} {t}"
    return t


def build(b):
    """Family F's terms (and normal forms) too large to store, from the
    benchmark's shape (its id, f.<shape>.<n>) and n."""
    shape, n = b["id"].split(".")[1], b["n"]
    term = {"left": lambda: "I " * n + "x", "right": lambda: _nest(n, "I", "x"),
            "snorm": lambda: _nest(n, "S", "K"), "wide": lambda: "x" + " (I y)" * n,
            "dup": lambda: _nest(n, "S I I", "x"), "dupki": lambda: _nest(n, "S I I", "K I"),
            "wi": lambda: _nest(n, "W I", "x")}[shape]()
    nf = {"snorm": lambda: term, "wide": lambda: "x" + " y" * n,
          "dup": lambda: _tree(n), "wi": lambda: _tree(n)}.get(shape)
    return term, (nf() if nf else None)


_SIZES: dict = {}


def expanded_size(term, defs_path):
    """The length `expand` would give, without expanding."""
    if defs_path not in _DEFS:
        expand("", defs_path)
    defs = _DEFS[defs_path][0]
    sizes = _SIZES.setdefault(defs_path, {})

    def size(name):  # iterative: stored terms nest deeply
        stack = [name]
        while stack:
            n = stack[-1]
            refs = [r for r in re.findall(r"@([0-9a-f]+)", defs[n]) if r not in sizes]
            if refs:
                stack += refs
                continue
            stack.pop()
            sizes[n] = _flat(defs[n], sizes)
        return sizes[name]
    for r in set(re.findall(r"@([0-9a-f]+)", term)):
        size(r)
    return _flat(term, sizes)


def _flat(text, sizes):
    refs = re.findall(r"@([0-9a-f]+)", text)
    return len(text) + sum(sizes[r] + 2 - len(r) - 1 for r in refs)


def _size(b):
    if b["term"] is None:
        return b["n"] * 6  # family F's recipes: a few characters per step of n
    return expanded_size(b["term"], b["defs"]) if b.get("defs") else len(b["term"])


def benchmarks(family, max_chars=None, max_steps=None):
    """The family's benchmarks, terms written out in full; with `max_chars`
    or `max_steps`, only those within them (see the module docstring)."""
    for line in _lines(family):
        b = json.loads(line)
        steps = b["expect"]["steps"]
        if max_steps is not None and (steps is None or steps > max_steps):
            continue
        if max_chars is not None and _size(b) > max_chars:
            continue
        if b["term"] is None:
            b["term"], nf = build(b)
            if nf is not None:
                b["expect"]["nf"] = nf
        elif b.get("defs"):
            b["term"] = expand(b["term"], b["defs"])
        yield b


# --- checking a result -------------------------------------------------------

def _tokens(text):
    return re.findall(r"\(|\)|[^\s()]+", text)


def _apply(items):
    t = items[0]
    for a in items[1:]:
        t = (t, a)
    return t


def canon(text):
    """A printed term with redundant parentheses and spacing removed, so two
    printings of one term compare equal. Raises ValueError if not a term."""
    stack = [[]]  # one list of items per open parenthesis
    for tok in _tokens(text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            items = stack.pop()
            if not items or not stack:
                raise ValueError("unbalanced")
            stack[-1].append(_apply(items))
        else:
            stack[-1].append(tok)
    if len(stack) != 1 or not stack[0]:
        raise ValueError("unbalanced")
    t = _apply(stack[0])

    out, stack = [], [t]
    while stack:  # print iteratively: normal forms can be deep
        x = stack.pop()
        if isinstance(x, str) and x in ("(", ")", " "):
            out.append(x)
            continue
        args = []
        while isinstance(x, tuple):
            args.append(x[1])
            x = x[0]
        out.append(x)
        for a in args:  # last argument first: pushed first, printed last
            stack += ([")", a, "("] if isinstance(a, tuple) else [a]) + [" "]
    return "".join(out)


def expected_nf(expect):
    if expect.get("numeral") is not None:
        n = expect["numeral"]
        return "x" if n == 0 else "f (" * (n - 1) + "f x" + ")" * (n - 1)
    return expect.get("nf")


def needs_whole_result(b):
    """Whether benchmark `b` compares the whole result (a normal form, a
    numeral or a leaf count), not only its status, steps and head."""
    e = b["expect"]
    return any(e.get(k) is not None for k in ("nf", "numeral", "leaves"))


def problems(b, status, steps, result):
    """How (status, steps, printed result) misses benchmark `b`; [] if it meets it.
    `steps` may be None to skip the count."""
    e, out = b["expect"], []
    if status != e["status"]:
        out.append(f"status {status} != {e['status']}")
    if steps is not None and e.get("steps") is not None and steps != e["steps"]:
        out.append(f"steps {steps} != {e['steps']}")
    want = expected_nf(e)
    if want is not None:
        try:
            if canon(result) != canon(want):
                out.append("normal form differs")
        except ValueError:
            out.append("result is not a term")
    if e.get("head") is not None:
        toks = _tokens(result or "")
        head = next((t for t in toks if t != "("), None)
        if head != e["head"]:
            out.append(f"head {head!r} != {e['head']!r}")
    if e.get("leaves") is not None:
        if (result or "").endswith("..."):
            out.append("result cut off, so its leaves cannot be counted")
        n = sum(1 for t in _tokens(result or "") if t not in "()")
        if n != e["leaves"]:
            out.append(f"leaves {n} != {e['leaves']}")
    return out


# --- the example: the reference reducer on every benchmark it can run --------

def main(argv):
    sys.path.insert(0, str(ROOT))
    from bench import mini  # the suite's reference reducer (standard library only)

    max_chars, max_steps = 1_000_000, 100_000
    fams = []
    it = iter(argv)
    for a in it:
        if a == "--max-chars":
            max_chars = int(next(it))
        elif a == "--max-steps":
            max_steps = int(next(it))
        else:
            fams.append(a)
    fams = fams or ["A", "B", "C", "D0", "D1", "D2", "D3", "D4", "D5", "E", "F", "G"]
    # birds mini does not know (it implements S K I B C W): rows naming one are skipped
    named = {l.split()[0] for l in (HERE / "birds.txt").read_text(encoding="utf-8").splitlines()
             if l and not l.startswith("#")} - set(mini.RULES)
    bad = 0
    for fam in fams:
        total, ran, fails = len(_lines(fam)), 0, 0
        for b in benchmarks(fam, max_chars=max_chars, max_steps=max_steps):
            if named & set(_tokens(b["term"])):
                continue
            reduce = mini.reduce if b["mode"] == "nf" else mini.reduce_whnf
            status, steps, t = reduce(mini.parse(b["term"]), b["fuel"])
            # a result can unfold to millions of atoms: print all of it only to compare it
            p = problems(b, status, steps, mini.show(t) if needs_whole_result(b) else mini.show(t, budget=64))
            ran += 1
            if p:
                fails += 1
                print(f"  FAIL {b['id']}: {'; '.join(p)}")
        print(f"{fam}: {ran} ran, {fails} failed, {total - ran} skipped "
              f"(over the limits, no copy count, or birds mini lacks)", flush=True)
        bad += fails
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
