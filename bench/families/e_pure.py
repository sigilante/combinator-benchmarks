"""Family E: pure S, terms with exotic behaviour.

Closed terms built from S alone (with a free atom where a paper uses one as
an inert marker), whose outcomes are theorems or published computations in
N. E. Davis's preprints on the combinator S
(https://github.com/sigilante/paper-combinators, "paper-combinators" below)
and two drafts not yet there ("Dichotomy I", "Prolegomena"). Four groups:

- `e.clock.*` (whnf): the countdown terms of paper-combinators s10, "Clock
  Closure on Head Runs of the Combinator S, and a Uniform Countdown"
  (mechanized in lean-ski). A head step *fires* when its first argument is
  the marker F = S tw8 tw8. The countdown reader with m program layers and
  register g first fires at head step 22 + (5m+13)g (its Theorem 1); the
  capsules K4 and C6 at steps 5g+1 and 7g+1 (its capsule theorem). Here F
  is the free atom `f`. A head run opens only the first argument of each
  step (its "seat"), and the run with `f` in its place makes the same steps
  provided (i) no seat before the firing is an application headed by F
  (which the true run would open and the `f` run would stop at) and (ii) the
  first seat equal to F is a copy of the marker, not an S tw8 tw8 built by
  the run. Both hold: F enters only through BOT, which stays in the register
  below its top KCAP (never opened, by s10) until the fixed exit segments
  (s10's segment lemma (b), (e), (f) and the capsule lemmas' base cases),
  whose free variables are never seats; and a simulation of both runs (true
  F and f) for m = 0..3, g up to 100 and both capsules agreed (Wizard
  review, 2026-11-30). The firing step S f y z -> f z (y z) then
  leaves a weak head normal form with head `f`. So each row expects WHNF,
  head f, after exactly the theorem's number of contractions (pin_policy
  "given", the pin's source naming the theorem). The program's tags are
  arbitrary S-terms in the theorem; rows use prefixes of TAGS.
- `e.mbb.<n>` (nf): the marker busy beaver of Dichotomy I (Davis, draft;
  released for this suite): mbb(n) is the most leftmost-outermost steps in
  which X a normalizes, over normal forms X of at most n leaves, `a` an inert
  atom. Its values mbb(8..11) = 28, 44, 2,923, 3,623 and mbb(12) >= 202,328
  are given pins. The witnesses are the paper's for n = 12 and, for 8 to 11,
  the unique maximizers found by running X a for every pure-S normal form X
  of n leaves (Avon copy mode, fuel 10^4; 2026-11-30), which reproduced the
  paper's values. The paper gives no normal form, so each row expects the
  normal form's leaf count as Avon and mini agreed on it at that run (`expect_src: "paper+run"`).
- `e.cold.*` (nf): cold engines of Dichotomy I: normal forms X such that X Y
  has no normal form for every Y. X0 = S(S(S(S(SS))(S(SS))))S is its
  theorem "The first cold engine", X2 = S(S(S(S(SS))(SSS)))S its theorem "A
  period-two engine", and T X0 (T = SS) one by its lift lemma. Each is applied to
  the atom a, to S, to SS and to X0, and must run out of fuel
  (`expect_src: "theorem"`). (The draft's statement of the first theorem
  writes X0 as S(S(A A))S with A = S(SS): nine leaves, against its own "ten
  leaves", and that term applied to a normalizes, so it is no cold engine.
  The term of the draft's scripts and of this suite, S(S(S A A))S, has ten
  and is the one its proof fits.)
- `e.hnf.<n>.<i>` (whnf): every closed S-term of n <= HNF_ALL leaves, and
  the terms of HNF_ALL + 1 leaves that have no head normal form. By
  paper-combinators s1, "Head Normal Forms of the Combinator S" (mechanized
  in lean-ski), a closed S-term has a head normal form (S, S X or S X Y: a
  weak head normal form here) iff its fold into the 38-block model is not the
  block bottom (36). The table is vendored in data/e/blocktable.json from
  lean-ski. Rows the table accepts expect WHNF (count pinned by the auto
  policy); rows it rejects expect FUEL at HNF_FUEL (`expect_src: "theorem"`).

BB_S(10) = 1107 (Prolegomena) is not repeated here: its witness
SS(SS)(SSS)SSS is family G's g.sk.10.
"""

from __future__ import annotations

import functools
import json
from pathlib import Path

PC = "github.com/sigilante/paper-combinators"
S10 = f"{PC} s10-clock-closure (Davis, Clock Closure on Head Runs of the Combinator S)"
S1 = f"{PC} s1-head-normal-forms (Davis, Head Normal Forms of the Combinator S)"
D1 = "Davis, Dichotomy I (draft, not yet in paper-combinators; released for this suite)"
TABLE = Path(__file__).resolve().parent.parent.parent / "data" / "e" / "blocktable.json"


def _p(t):
    return t if " " not in t else f"({t})"


def tw(n):
    """The right comb of n leaves: tw0 = tw1 = S, tw(n+2) = S tw(n+1)."""
    return "S" if n <= 1 else f"S {_p(tw(n - 1))}"


# s10's terms, with the marker F = S tw8 tw8 as the atom f.
F = "f"
A = "S S S"
FOD = "S S (S S)"
G1 = f"S (S S ({FOD}))"
RD = f"S ({G1})"
KCAP = "S (S S) (S (S (S S)))"
BOT = f"S {F} {F}"
PADS = f"{_p(tw(7))} (S {_p(tw(4))} {_p(tw(7))}) {_p(tw(8))}"
K4 = f"S ({A})"
C6 = f"S (S (S ({A})))"
TAGS = ["S", "S S", "S (S S)", "S S S"]


def _layer(w, s):
    return f"S (S S) (S S {_p(w)}) {_p(s)}"


def _prog(ws):
    return A if not ws else _layer(ws[0], _prog(ws[1:]))


def _tower(c, g):
    """c (c (... (c BOT))), g c's: the register rho_g (c = KCAP) or C^(g)."""
    return f"{c} (" * g + BOT + ")" * g


def reader(m, g):
    """s10's countdown reader rd(W_1..W_m, g), tags TAGS[:m]."""
    return f"S S ({_tower(KCAP, g)} ({RD} ({_prog(TAGS[:m])}))) {PADS}"


def capsule(c, g):
    """s10's capsule(C, g) = C^(g) A tw7 (S tw4 tw7) tw8 tw5."""
    return f"{_tower(c, g)} ({A}) {PADS} {_p(tw(5))}"


X0 = "S (S (S (S (S S)) (S (S S)))) S"
X2 = "S (S (S (S (S S)) (S S S))) S"
COLD = {"x0": X0, "x2": X2, "tx0": f"S S ({X0})"}
COLD_ARGS = {"a": "a", "s": "S", "ss": "(S S)", "x0": f"({X0})"}
COLD_FUEL = [10**4, 10**5]
#: X a is run at 10^4 only: its term grows with the inert wake of `a`s, and
#: mini needs 0.6 GB by 3 * 10^4 (applied to a closed term it stays small)
ATOM_FUEL = [10**4]

#: n: (witness X, mbb(n), leaves of the normal form of X a)
MBB = {
    8: ("S (S (S (S S) S)) (S S)", 28, 189),
    9: ("S (S (S (S S) S)) (S (S S))", 44, 262),
    10: ("S (S (S (S (S S S)) S)) (S S)", 2923, 33882),
    11: ("S (S (S (S (S S (S S))) S)) (S S)", 3623, 29263),
    12: ("S (S (S (S S S) (S (S (S S) S)))) S", 202328, 4350659),
}

HNF_ALL = 8
HNF_FUEL = 1000

CLOCK_G = [0, 1, 2, 5, 20, 100, 1000, 10000]
AVIARY_G = 100  # clocks with larger g are marked skip_aviary (it is quadratic in term size);
# at g = 100 gen's 10 s aviary timeout drops it from the readers, not the capsules


@functools.lru_cache(None)
def _terms(n):
    """Every closed S-term of n leaves, with its block."""
    T = json.loads(TABLE.read_text())["table"]
    if n == 1:
        return (("S", 0),)
    out = []
    for k in range(1, n):
        for a, ba in _terms(k):
            for b, bb in _terms(n - k):
                out.append((f"{a} {_p(b)}", T[ba][bb]))
    return tuple(out)


def _base(id_, term, mode, note, source):
    return {"id": id_, "family": "E", "basis": "sk", "term": term, "source": source,
            "mode": mode, "note": note}


def rows():
    out = []
    for m in range(4):
        for g in CLOCK_G:
            k = 22 + (5 * m + 13) * g
            r = _base(f"e.clock.reader.m{m}.g{g}", reader(m, g), "whnf",
                      f"countdown reader, {m} layers (tags {TAGS[:m]}), register {g}: "
                      f"first fires at head step 22 + (5m+13)g = {k}", S10)
            r.update(fuel=2 * k + 1000, expect={"status": "WHNF", "nf": None, "head": "f"},
                     expect_src="theorem", pin_policy="given",
                     pin={"steps": k, "source": "s10 Theorem 1: 22 + (5m+13)g"})
            r["print_budget"] = 12 * g + 200  # the result's spine is about 11g + 13 long
            if g > AVIARY_G:
                r["skip_aviary"] = True
            out.append(r)
    for name, c, per in (("k4", K4, 5), ("c6", C6, 7)):
        for g in CLOCK_G:
            k = per * g + 1
            r = _base(f"e.clock.{name}.g{g}", capsule(c, g), "whnf",
                      f"capsule {name.upper()}, g = {g}: first fires at head step {per}g+1 = {k}", S10)
            r.update(fuel=2 * k + 1000, expect={"status": "WHNF", "nf": None, "head": "f"},
                     expect_src="theorem", pin_policy="given",
                     pin={"steps": k, "source": f"s10 capsule theorem: {per}g+1"},
                     print_budget=4 * g + 200)  # the result's spine is about 2g (K4), 3g (C6)
            if g > AVIARY_G:
                r["skip_aviary"] = True
            out.append(r)
    for n, (x, k, leaves) in MBB.items():
        r = _base(f"e.mbb.{n}", f"{x} a", "nf",
                  f"marker busy beaver: X a normalizes in mbb({n}) = {k} steps"
                  + (" (a lower bound on mbb(12): the record)" if n == 12 else "")
                  + f"; normal form of {leaves} leaves (recorded from Avon and mini)", D1)
        r.update(fuel=2 * k + 1000, expect={"status": "NORMAL", "nf": None, "leaves": leaves},
                 expect_src="paper+run", pin_policy="given",
                 pin={"steps": k, "source": f"Dichotomy I, mbb({n})"})
        if k > 10**5:
            r["skip_aviary"] = True
        out.append(r)
    for xn, x in COLD.items():
        for yn, y in COLD_ARGS.items():
            for fuel in (ATOM_FUEL if yn == "a" else COLD_FUEL):
                r = _base(f"e.cold.{xn}.{yn}.{fuel}", f"{x} {y}", "nf",
                          f"cold engine {xn.upper()} applied to {y}: no normal form", D1)
                r.update(fuel=fuel, expect={"status": "FUEL", "nf": None},
                         expect_src="theorem", pin_policy="given",
                         pin={"steps": fuel, "source": "Dichotomy I: a cold engine applied to anything diverges"})
                if fuel > 10**4:
                    r["skip_aviary"] = True
                out.append(r)
    for n in range(1, HNF_ALL + 2):
        for i, (t, b) in enumerate(_terms(n)):
            if n > HNF_ALL and b != 36:
                continue
            r = _base(f"e.hnf.{n}.{i}", t, "whnf",
                      f"block {b}: " + ("has a head normal form" if b != 36 else "no head normal form"), S1)
            if b == 36:
                r.update(fuel=HNF_FUEL, expect={"status": "FUEL", "nf": None}, expect_src="theorem",
                         pin_policy="given", pin={"steps": HNF_FUEL, "source": "s1: block bottom, no head normal form"})
            else:
                r.update(fuel=None, expect={"status": "WHNF", "nf": None}, expect_src="theorem",
                         pin_policy="auto")
            out.append(r)
    return out
