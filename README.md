# 0/1 Knapsack Blitz — exact solver

Exact 0/1 knapsack solver in Python 3.13, standard library only, no
network. Built for the make.fun competition
`u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313`.

## How it works

`main.py` reads a batch of cases — `T`, then per case `N W` followed by
`N` lines of `weight value` — and writes one maximum total value per
case. Per case it picks the cheapest exact method the case's bounds
make fast:

- every usable item fits: return their total value;
- DP over capacity when `n * W` is small;
- DP over value when `n * total value` is small;
- meet in the middle when `n <= 30`;
- a Pareto-frontier DP only as a last-resort fallback.

Items heavier than `W` and value-0 items are skipped. For many items
with a tiny capacity, only the best `W // w` values per weight `w`
are kept, which is exact.

## Running

Graded mode (file in, file out):

```sh
python3.13 main.py   # reads /input/<id>.in, writes /output/<id>.out
```

`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` override those directories
when set. With no input directory present, it falls back to
stdin/stdout for local testing:

```sh
python3.13 main.py < input.txt > output.txt
```

## Files

- `main.py` — the solver (the entry point)
- `LICENSE` — MIT
