# The corpus: benchmarks for combinator reducers, in plain files

This directory is the whole benchmark suite in one plain format, for use
without the rest of this repository's harness. Each benchmark is a term, how
far to reduce it, and what a correct reducer must report: its status, its
result, and how many reduction steps it took. Every expectation here is met
by the suite's reducers, each where it can run: aviary, Avon in copy mode,
and `bench/mini.py`, a small reducer written separately from the textbook
rules, on status, result and step count; Avon's sharing mode on status and
result (its counts differ by design). See the main README's "Engines" and
`BENCHMARKS.md`.

Two things before you start. Terms in D2, D3 and D5 name subterms stored in
`../data/d2`, `d3` and `d5`, so use this directory inside the repository (or
copy those files with it). And some results are enormous: a weak head normal
form that only has its head checked can run to gigabytes printed, and D2's
terms come to about 5.5 GB written out. `verify.py` lets you skip by size and
step count before expanding anything, and says which results to print whole.

It is generated from `manifests/` by `python3 -m bench.export`; do not edit
it by hand.

## Files

| file | benchmarks | what |
|---|---:|---|
| `A.jsonl` | 84 | each rule on fresh atoms, laziness traps, divergence, Church booleans and pairs |
| `B.jsonl` | 220 | Smullyan's birds, natively and as S K I, S K and B C K W translations |
| `C.jsonl` | 85 | Church-numeral arithmetic: add, mul, exp, pred, sub, factorial, Fibonacci, Ackermann, Collatz |
| `D0.jsonl` .. `D5.jsonl` | 3,050 | compiled programs (SKIjack, SKIlark's Joy, Hoon through Nock, the Reduceron suite) |
| `E.jsonl` | 836 | pure S: countdown clocks, a marker busy beaver, cold engines, head normal forms |
| `F.jsonl` | 36 | shape stressors: very deep, long and wide terms, exponential copying |
| `G.jsonl` | 15 | busy-beaver champions from the BusyBeaverWiki |
| `birds.txt` | | the rule of every bird that family B names |
| `verify.py` | | load the corpus and check a reducer's results (standard library only) |

`D2.jsonl.gz` is gzipped (read it with `gzip -dc`): with its stored
subterms still as references it is 38 MB, mostly a large read-back term
repeated. Families A, C, D0 to D5, E, F and G use only S, K, I, B, C and W
besides free atoms; only family B's `native` rows name other birds. The main README has a section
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
| `fuel` | at most this many steps (always given; for the 41 benchmarks without a step count it is in the billions) |
| `expect.status` | `NORMAL` (normal form reached), `WHNF` (weak head normal form reached), or `FUEL` (the fuel ran out first) |
| `expect.steps` | the number of steps to reach the result, or the fuel for `FUEL`; `null` for 41 benchmarks (C 5, D4 10, D5 24, F 2) that only a sharing reducer has finished: a copying reducer would need billions of steps, so skip them unless you share |
| `expect.nf` | the expected result, exactly (up to redundant parentheses and spacing) |
| `expect.numeral` | the result is the Church readback of this number: `f (f (... (f x)))`, n `f`s (`x` for 0) |
| `expect.nf_recipe` | family F: the result by construction (`verify.build` writes it out) |
| `expect.leaves` | the result must be printed whole and have exactly this many atoms (when the result itself is not given) |
| `expect.head` | the result's head (its leftmost atom) |
| `expect.share_steps` | the step count of a sharing (graph) reducer, for rows with no copy count; informational |
| `note`, `source` | what the benchmark is, and where its term and expectation come from |

A benchmark with only `status` (and perhaps `head`) checks the status, the
step count and the head; the rest of the result is not compared, so print
only its first few atoms (`verify.needs_whole_result`): such results, weak
head normal forms above all, can be gigabytes long written out.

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
the plain term (`verify.expand` does this; `verify.expanded_size` gives the
length without expanding). Written out, a D2 term can be up to 64 MB, and
702 of them exceed 1 MB.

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
steps needs fuel at least c + 1, and a term already in normal form reports
`FUEL` at fuel 0. So for an expected count c you can also check that fuel c
gives `FUEL` and fuel c + 1 the same result (the suite's own harness does).

## Checking a reducer

```python
import sys; sys.path.insert(0, "corpus")
from verify import benchmarks, problems, needs_whole_result

# skip, before expanding, terms over 10^6 characters and counts over 10^6 or missing
for b in benchmarks("A", max_chars=10**6, max_steps=10**6):
    status, steps, result = my_reducer(b["term"], b["mode"], b["fuel"],
                                       print_all=needs_whole_result(b))
    print(b["id"], problems(b, status, steps, result) or "ok")
```

`status` is `NORMAL`, `WHNF` or `FUEL`; `result` is the printed term (only
its first atoms are needed when `needs_whole_result(b)` is false).

`python3 corpus/verify.py [FAMILY ...]` does this with the suite's small
reference reducer (`bench/mini.py`, about 200 lines, standard library only),
skipping terms over 10^6 characters, counts over 10^5 or missing (rows only
a sharing reducer finishes), and birds it does not implement.

## Licences

Families A, B, C, E and F are built by this suite. The compiled programs come
from MIT-licensed projects: Avon's conformance corpus and Reduceron ports
(D0, D4; `data/d0/`, `data/d4/`), SKIjack (D1), SKIlark (D2, D5), and SKInock
with urbit/benchmark's Hoon programs (D3; `data/d3/`). Family G's terms are
from the BusyBeaverWiki (CC BY 4.0), and family E's block table from lean-ski
(MIT, `data/e/`). See the main README for each family's source.
