# The corpus: benchmarks for combinator reducers, in plain files

This directory is the whole benchmark suite in one plain format, for use
without the rest of this repository's harness. Each benchmark is a term, how
far to reduce it, and what a correct reducer must report: its status, its
result, and how many reduction steps it took. Every expectation here is met
by the suite's reducers, each where it can run: aviary, Avon in copy and
share modes, and `bench/mini.py`, a small reducer written separately from the
textbook rules (see the main README's "Engines" and `BENCHMARKS.md`).

It is generated from `manifests/` by `python3 -m bench.export`; do not edit
it by hand.

## Files

| file | benchmarks | what |
|---|---:|---|
| `A.jsonl` | 84 | each rule on fresh atoms, laziness traps, divergence, Church booleans and pairs |
| `B.jsonl` | 220 | Smullyan's birds, natively and as S K I, S K and B C K W translations |
| `C.jsonl` | 85 | Church-numeral arithmetic: add, mul, exp, pred, sub, factorial, Fibonacci, Ackermann, Collatz |
| `D0.jsonl` .. `D5.jsonl` | 3,042 | compiled programs (SKIjack, SKIlark's Joy, Hoon through Nock, the Reduceron suite) |
| `E.jsonl` | 836 | pure S: countdown clocks, a marker busy beaver, cold engines, head normal forms |
| `F.jsonl` | 36 | shape stressors: very deep, long and wide terms, exponential copying |
| `G.jsonl` | 15 | busy-beaver champions from the BusyBeaverWiki |
| `birds.txt` | | the rule of every bird that family B names |
| `verify.py` | | load the corpus and check a reducer's results (standard library only) |

`D2.jsonl.gz` is gzipped (read it with `gzip -dc`): its terms repeat a large
read-back term and come to 37 MB written out. The main README has a section
per family on where the terms come from and why the expectations hold.

## One benchmark

Each line of a `.jsonl` file is one JSON object:

```json
{"id": "c.add.3.4.bckw", "family": "C", "basis": "bckw", "mode": "nf",
 "term": "B (B W) (B B (B C (B B))) (W (B (C B) (W B))) (W (B (C B) (W (B (C B) (W B))))) f x",
 "fuel": 1050,
 "expect": {"status": "NORMAL", "numeral": 7, "steps": 25},
 "note": "...", "source": "..."}
```

| field | meaning |
|---|---|
| `id` | unique name |
| `basis` | the combinators the term uses: `ski`, `sk`, `bckw`, or `native` birds (family B) |
| `mode` | `nf`: reduce to normal form; `whnf`: reduce only the head, to weak head normal form |
| `term` | the term (see "Terms" below); `null` when `term_recipe` describes it instead |
| `defs` | when present, the term names stored subterms, kept in this gzipped file (see below) |
| `term_recipe`, `n` | family F's largest terms, by construction (`verify.build` writes them out) |
| `fuel` | at most this many steps; `null`: no limit is needed (the expected result is reached) |
| `expect.status` | `NORMAL` (normal form reached), `WHNF` (weak head normal form reached), or `FUEL` (the fuel ran out first) |
| `expect.steps` | the number of steps to reach the result, or the fuel for `FUEL`; `null` for a few rows only a sharing reducer can finish |
| `expect.nf` | the expected result, exactly (up to redundant parentheses and spacing) |
| `expect.numeral` | the result is the Church readback of this number: `f (f (... (f x)))`, n `f`s (`x` for 0) |
| `expect.nf_recipe` | family F: the result by construction (`verify.build` writes it out) |
| `expect.leaves` | the result must be printed whole and have exactly this many atoms (when the result itself is not given) |
| `expect.head` | the result's head (its leftmost atom) |
| `expect.share_steps` | the step count of a sharing (graph) reducer, for rows with no copy count; informational |
| `note`, `source` | what the benchmark is, and where its term and expectation come from |

A benchmark with only `status` (and perhaps `head`) checks the status, the
step count and the head; the rest of the result is not compared.

## Terms

A term is atoms and applications, written as usual: application associates
to the left (`S K K x` is `((S K) K) x`), parentheses group, a single space
separates. The combinators are

    S a b c = a c (b c)      K a b = a      I a = a
    B a b c = a (b c)        C a b c = a c b       W a b = a b b

and, in family B's `native` rows, the birds of `birds.txt`. Every other atom
(`x`, `f`, `v_val`, `r_RVal`, ...) is free: it has no rule and never reduces.
Free atoms are how a result is read: a Church numeral is applied to `f` and
`x` and must normalize to `f (f (... x))`; a compiled program is wrapped so
that its normal form spells its answer in such atoms.

**Stored subterms.** In families D2, D3 and D5 a term may contain `@name`
tokens. The row's `defs` file (`data/d2/store.json.gz` and so on, a gzipped
JSON object `{"name": "term", ...}`) gives each name's term, which may itself
contain `@name`s. Replace each `@name` by `(` its term `)`, recursively, to get
the plain term (`verify.expand` does this). Written out, a D2 term can be tens
of megabytes.

## What counts as a step

One step is one contraction of a redex by one of the rules above. Counts are
those of **normal-order reduction on trees, without sharing**: always
contract the leftmost-outermost redex, and copy arguments when a rule
duplicates them (`S`, `W`). In `nf` mode, reduce the head until no rule
applies to it, then reduce each argument of the head to normal form, left to
right; in `whnf` mode stop when no rule applies to the head (the head is an
atom with fewer arguments than its rule needs, or a free atom). A reducer
that shares subterms, or uses another order, can still check status and
result, but its step counts will differ (`share_steps` records one sharing
reducer's counts where it is the only one that finishes).

**Fuel.** With `fuel` F, a run that has made F steps stops and reports
`FUEL`, even if the result is reached exactly then: reaching the result in c
steps needs fuel at least c + 1. So for an expected count c you can also
check that fuel c gives `FUEL` and fuel c + 1 the same result (the suite's
own harness does).

## Checking a reducer

```python
import sys; sys.path.insert(0, "corpus")
from verify import benchmarks, problems

for b in benchmarks("A"):
    status, steps, result = my_reducer(b["term"], b["mode"], b["fuel"])
    print(b["id"], problems(b, status, steps, result) or "ok")
```

`python3 corpus/verify.py [FAMILY ...]` does this with the suite's small
reference reducer (`bench/mini.py`, about 200 lines, standard library only),
skipping terms over 10^6 characters, counts over 10^5 or missing (rows only
a sharing reducer finishes), and birds it does not implement.

## Licences

Terms derived from Avon's corpus and its Reduceron ports (D0, D4) and from
SKInock (D3) are MIT (see `data/d0/`, `data/d4/`, `data/d3/`); family G's
terms are from the BusyBeaverWiki (CC BY 4.0); family E's block table is
from lean-ski (MIT, `data/e/`). See the main README for each family's source.
