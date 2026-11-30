"""Write the public corpus (corpus/) from the manifests.

Each benchmark becomes one self-contained JSON line, without the harness's
own fields (pin policies, fuel-edge rows, engine lists, packed-term
plumbing): see corpus/README.md for the format. Run after `bench.gen`, so the
corpus never drifts from what `bench.check` checks:

    python3 -m bench.export
"""

from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

from . import engines as E  # noqa: F401  (puts the canonical aviary first on sys.path)
from . import termstore
from .families import f_shapes
from .gen import ROOT, _nf_ref

OUT = ROOT / "corpus"
FAMILIES = ["A", "B", "C", "D0", "D1", "D2", "D3", "D4", "D5", "E", "F", "G"]
GZIP = {"D2"}  # its packed terms come to ~37 MB, mostly the repeated show term

#: F's terms and normal forms too large to write, as construction recipes.
F_TERM = {
    "left": "`I` written n times, then `x`: I I ... I x (left-associated)",
    "right": "n nested `I`s around `x`: I (I (... (I x)))",
    "snorm": "n nested `S`s around `K`: S (S (... (S K)))",
    "wide": "`x` followed by n arguments `(I y)`: x (I y) (I y) ... (I y)",
    "dup": "n nested `S I I` around `x`: S I I (S I I (... (S I I x)))",
    "dupki": "n nested `S I I` around `K I`: S I I (S I I (... (S I I (K I))))",
    "wi": "n nested `W I` around `x`: W I (W I (... (W I x)))",
}
F_NF = {
    "snorm": "the term itself",
    "wide": "`x` followed by n `y`s: x y y ... y",
    "dup": "the full binary tree of 2^n `x`s: N_0 = x, N_k = N_(k-1) N_(k-1)",
    "wi": "the full binary tree of 2^n `x`s: N_0 = x, N_k = N_(k-1) N_(k-1)",
}


def _stores():
    cache = {}

    def get(path):
        if path not in cache:
            cache[path] = termstore.load(ROOT / path)
        return cache[path]
    return get


def _row(r, get):
    out = {"id": r["id"], "family": r["family"], "basis": r["basis"], "mode": r["mode"]}
    if r.get("term_ref"):
        shape, n = f_shapes._shape(r["term_ref"])
        out["term"] = None
        out["term_recipe"] = F_TERM[shape]
        out["n"] = n
    elif r.get("term_from"):
        src = r["term_from"]
        prog = {p["key"]: p for p in get(src["file"])["programs"]}[src["key"]]
        out["term"] = src.get("wrap", "%T").replace("%T", prog["term"])
    else:
        out["term"] = r["term"]
    if r.get("store") and out["term"] and "@" in out["term"]:
        out["defs"] = r["store"]
    out["fuel"] = r["fuel"]
    exp = r["expect"]
    e = {"status": exp["status"]}
    if exp.get("nf_ref"):
        ref = exp["nf_ref"]
        if ref.startswith("f."):
            shape, n = f_shapes._shape(ref)
            e["nf_recipe"] = F_NF[shape]
        else:
            e["nf"] = _nf_ref(ref)
    elif exp.get("numeral") is not None:
        e["numeral"] = exp["numeral"]
    elif exp.get("nf") is not None:
        e["nf"] = exp["nf"]
    for k in ("leaves", "head"):
        if exp.get(k) is not None:
            e[k] = exp[k]
    e["steps"] = r["pin"]["steps"] if r.get("pin") else None
    if r.get("pin") is None and r.get("share_ref") is not None:
        e["share_steps"] = r["share_ref"]
    out["expect"] = e
    out["note"] = r.get("note", "")
    out["source"] = r.get("source", "")
    return out


def birds():
    """The rule of every bird family B's native rows name."""
    from aviary_kernel import birds as Bd
    toks = set()
    for line in (ROOT / "manifests" / "B.jsonl").open():
        r = json.loads(line)
        if r["expect_src"] != "fuel-edge":
            toks |= set(re.findall(r"[^ ()]+", r["term"]))
    names = sorted(t for t in toks if t in Bd.BY_NAME and t not in {"S", "K", "I", "B", "C", "W"})
    lines = ["# Birds named in family B's native rows (aviary's table): `name args = result`.",
             "# An engine that does not implement a bird can skip the rows that name it",
             "# (their ids end in .native); the .ski, .sk and .bckw rows translate it."]
    for n in ["S", "K", "I", "B", "C", "W"] + names:
        b = Bd.BY_NAME[n]
        args = "abcdefgh"[:b.arity]
        lines.append(f"{n} {' '.join(args)} = {E.aviary_pretty(b.rule)}    ({b.bird_name})")
    return "\n".join(lines) + "\n"


def main():
    OUT.mkdir(exist_ok=True)
    get = _stores()
    total = 0
    for fam in FAMILIES:
        path = ROOT / "manifests" / f"{fam}.jsonl"
        rows = [json.loads(l) for l in path.open()]
        # fuel-edge rows are derived from a pin; by tag, not id (D0 has ids with ".fuel")
        rows = [_row(r, get) for r in rows if r["expect_src"] != "fuel-edge"]
        text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        if fam in GZIP:
            with gzip.open(OUT / f"{fam}.jsonl.gz", "wt", encoding="utf-8") as f:
                f.write(text)
        else:
            (OUT / f"{fam}.jsonl").write_text(text)
        total += len(rows)
        print(f"{fam}: {len(rows)} benchmarks")
    (OUT / "birds.txt").write_text(birds())
    print(f"wrote {total} benchmarks to {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
