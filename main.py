#!/usr/bin/env python3
"""Exact 0/1 knapsack solver.

Reads a batch of cases and writes one maximum total value per case.

Input format: first integer T, then for each case N and W, then N lines
of (weight, value).  Weights are >= 1, values >= 0, capacities >= 0.

Per case the solver picks the cheapest exact method that the case's
bounds make fast:

* every usable item fits -> their total value;
* DP over capacity when n * W is small;
* DP over value when n * total value is small;
* meet in the middle when n <= 30;
* a Pareto-frontier DP only as a last-resort fallback (the task
  guarantees one of the four bounds above always holds, so this
  path should never be needed on a valid test).

File mode (the graded mode): read /input/<id>.in, write
/output/<id>.out.  MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR override
those directories when set.  With no input directory present, fall
back to stdin/stdout, which is handy for local testing.

Standard library only, no network.
"""

import os
import sys
from bisect import bisect_right

LIMIT = 2_000_000
INF = 10 ** 30


def dp_capacity(items, W):
    """Max value with capacity W; 1-D DP over capacity."""
    n = len(items)
    # Many items, tiny capacity: for a fixed weight w at most W // w
    # items of that weight can ever be taken, and among them only the
    # highest-valued ones.  Keeping only those is exact and can cut
    # a 20,000-item / W=60 case down to a few hundred items.
    if n >= 1000 and W <= 2000:
        groups = {}
        for wt, val in items:
            group = groups.get(wt)
            if group is None:
                groups[wt] = [val]
            else:
                group.append(val)
        pruned = []
        for wt, vals in groups.items():
            k = W // wt
            if len(vals) > k:
                vals.sort(reverse=True)
                vals = vals[:k]
            pruned.extend((wt, v) for v in vals)
        items = pruned

    if W <= 256:
        # Small capacity: a plain descending loop is fastest here.
        dp = [0] * (W + 1)
        for wt, val in items:
            for w in range(W, wt - 1, -1):
                nv = dp[w - wt] + val
                if nv > dp[w]:
                    dp[w] = nv
        return dp[W]

    # Larger capacity: a list comprehension per item beats the
    # explicit loop (the right-hand side is fully built before the
    # slice assignment, so the old row is what is read).
    dp = [0] * (W + 1)
    for wt, val in items:
        a = dp[wt:]
        b = dp[: W + 1 - wt]
        dp[wt:] = [x if x >= y + val else y + val for x, y in zip(a, b)]
    return dp[W]


def dp_value(items, total_value, W):
    """Max value with capacity W; DP over value.

    dp[v] = minimum weight achieving total value v (INF if impossible).
    """
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    reach = 0
    for wt, val in items:
        # Only values reachable so far need scanning.
        for v in range(reach, -1, -1):
            d = dp[v]
            if d != INF:
                nv = d + wt
                if nv < dp[v + val]:
                    dp[v + val] = nv
        reach += val
    for v in range(total_value, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def _frontier(part, W):
    """All Pareto-optimal (weight, value) pairs for one half.

    Built incrementally: after each item the frontier is pruned to
    its non-dominated pairs, so it stays small instead of doubling
    to 2**len(part) subsets.  On random n=30 halves this is about
    100x faster than enumerating all subsets first and pruning once.
    """
    front = [(0, 0)]
    for wt, val in part:
        cand = [(w + wt, v + val) for w, v in front if w + wt <= W]
        front = _prune(front + cand)
    return front


def _prune(pairs):
    """Drop dominated (weight, value) pairs; keep weight ascending
    with strictly increasing value."""
    pairs.sort(key=lambda p: (p[0], -p[1]))
    out = []
    best = -1
    for w, v in pairs:
        if v > best:
            out.append((w, v))
            best = v
    return out


def meet_in_middle(items, W):
    """Exact meet in the middle for n <= 30."""
    half = len(items) // 2
    left = _frontier(items[:half], W)
    right = _frontier(items[half:], W)
    weights = [w for w, _ in right]
    values = [v for _, v in right]
    ans = 0
    for w1, v1 in left:
        i = bisect_right(weights, W - w1) - 1
        if i >= 0:
            tot = v1 + values[i]
            if tot > ans:
                ans = tot
    return ans


def pareto_fallback(items, W):
    """Sparse Pareto-frontier DP.

    Only used when no DP bound holds and n > 30, which the task
    guarantees never happens on a valid test.  Kept as a safety net
    rather than failing outright.
    """
    front = [(0, 0)]
    for wt, val in items:
        cand = [(w + wt, v + val) for w, v in front if w + wt <= W]
        if not cand:
            continue
        merged = sorted(front + cand)
        new = []
        best = -1
        for w, v in merged:
            if v > best:
                new.append((w, v))
                best = v
        front = new
    return front[-1][1] if front else 0


def solve_case(items, W, total_w, total_v):
    n = len(items)
    if n == 0 or W == 0:
        return 0
    if total_w <= W:
        return total_v
    cost_cap = n * W
    cost_val = n * total_v
    if cost_cap <= LIMIT and cost_val <= LIMIT:
        # Both fit: use the smaller table.
        if W <= total_v:
            return dp_capacity(items, W)
        return dp_value(items, total_v, W)
    if cost_cap <= LIMIT:
        return dp_capacity(items, W)
    if cost_val <= LIMIT:
        return dp_value(items, total_v, W)
    if n <= 30:
        return meet_in_middle(items, W)
    # Should not happen on a valid test.  If the smaller table is
    # still of manageable size, use it; otherwise fall back to the
    # sparse frontier.
    if W <= 5_000_000 or total_v <= 5_000_000:
        if W <= total_v:
            return dp_capacity(items, W)
        return dp_value(items, total_v, W)
    return pareto_fallback(items, W)


def solve(data):
    """Solve a whole batch given as bytes; return answer bytes."""
    if not data:
        return b""
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    t = nums[0]
    idx = 1
    out = []
    for _ in range(t):
        if idx + 1 >= len(nums):
            break
        n_in = nums[idx]
        W = nums[idx + 1]
        idx += 2
        items = []
        total_w = 0
        total_v = 0
        for _ in range(n_in):
            wt = nums[idx]
            val = nums[idx + 1]
            idx += 2
            # Items heavier than W can never be used; value-0 items
            # can never raise the answer.
            if wt <= W and val > 0:
                items.append((wt, val))
                total_w += wt
                total_v += val
        out.append(str(solve_case(items, W, total_w, total_v)))
    return ("\n".join(out) + "\n").encode() if out else b""


def _find_input(in_dir):
    try:
        names = sorted(os.listdir(in_dir))
    except OSError:
        return None
    for name in names:
        if name.endswith(".in"):
            return os.path.join(in_dir, name), name[:-3] + ".out"
    return None


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if in_dir is None and os.path.isdir("/input"):
        in_dir = "/input"
    if in_dir is not None and out_dir is None:
        out_dir = "/output"

    found = _find_input(in_dir) if in_dir is not None else None
    if found is not None:
        in_path, out_name = found
        with open(in_path, "rb") as f:
            data = f.read()
        result = solve(data)
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, out_name), "wb") as f:
            f.write(result)
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.buffer.write(solve(data))


if __name__ == "__main__":
    main()
