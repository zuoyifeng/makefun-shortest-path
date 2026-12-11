"""Shortest Path Blitz: exact shortest-path answers, tuned for speed.

Input   <input>/<id>.in :  "N M Q", then M lines "u v w" (directed edge
        u -> v of weight w >= 0), then Q lines "s t".
Output  <output>/<id>.out: Q lines, the least total weight of a path s -> t
        as an exact decimal integer, or -1 when t is unreachable from s.
        s == t answers 0.  Directories default to /input and /output and can
        be overridden with MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR.

Algorithm
---------
Queries are grouped by source, so each distinct source is searched once.

* Many queries share a source: one Dijkstra from the source, stopped the
  moment every distinct target of that source has been settled.  The
  distance array is allocated once and only the touched entries are reset,
  so a case costs its total reach, not N per source.
* A source with very few distinct targets on a sizeable graph: a
  bidirectional Dijkstra per distinct (s, t) pair, which meets in the
  middle instead of sweeping the source's whole reach.  A work budget
  guards it: if a pair's search outgrows the budget the source falls back
  to the plain Dijkstra above.

The priority queue packs (distance, node) into one integer
``distance << bits | node`` so heapq compares plain integers, which is
faster than comparing tuples.  All sums are exact Python integers; no
float ever touches a distance.  Standard library only, Python 3.13.
"""

from os import environ, listdir
from heapq import heappush, heappop

INF = 1 << 62

# A source is searched bidirectionally per pair only when it has at most
# this many distinct targets and the graph has at least MIN_BIDIR_N nodes.
MAX_BIDIR_TARGETS = 32
MIN_BIDIR_N = 2000
# Bidirectional work budget per source (heap pops plus edge relaxations);
# a source that exceeds it finishes with one plain Dijkstra instead.
BIDIR_BUDGET = 25000
# Sources above this count are the "many small graphs" shape, where one
# Dijkstra per source is cheaper than searching to each target separately.
MAX_BIDIR_SOURCES = 16


def _dijkstra_source(s, adj, dist, tmark, touched, stamp, remaining, bits, mask):
    """Dijkstra from s until `remaining` distinct targets (tmark == stamp)
    are settled; leaves dist filled and touched listing written entries.
    Returns True when every target was settled (False on an empty queue)."""
    push = heappush
    pop = heappop
    dist[s] = 0
    touched.append(s)
    heap = [s]
    while heap:
        x = pop(heap)
        d = x >> bits
        u = x & mask
        if d != dist[u]:
            continue
        if tmark[u] == stamp:
            tmark[u] = 0
            remaining -= 1
            if remaining == 0:
                return True
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                touched.append(v)
                push(heap, (nd << bits) | v)
    return False


def _bidir(s, t, adj, radj, dF, dB, tF, tB, bits, mask, budget):
    """Return (exact distance s -> t, work done), or None when the work
    budget ran out.  Work counts heap pops and edge relaxations.

    Both searches use the same packed-integer heap; dF/dB are reset through
    their touched lists on every exit path."""
    push = heappush
    pop = heappop
    dF[s] = 0
    tF.append(s)
    hf = [s]
    dB[t] = 0
    tB.append(t)
    hb = [t]
    best = INF
    work = 0
    while hf and hb:
        xf = hf[0]
        xb = hb[0]
        df = xf >> bits
        db = xb >> bits
        if df + db >= best:
            break
        if df <= db:
            x = pop(hf)
            d = x >> bits
            u = x & mask
            work += 1
            if d == dF[u]:
                b = dB[u]
                if b != INF:
                    c = d + b
                    if c < best:
                        best = c
                for v, w in adj[u]:
                    nd = d + w
                    work += 1
                    if nd < dF[v]:
                        dF[v] = nd
                        tF.append(v)
                        push(hf, (nd << bits) | v)
                        b = dB[v]
                        if b != INF:
                            c = nd + b
                            if c < best:
                                best = c
        else:
            x = pop(hb)
            d = x >> bits
            u = x & mask
            work += 1
            if d == dB[u]:
                f = dF[u]
                if f != INF:
                    c = d + f
                    if c < best:
                        best = c
                for v, w in radj[u]:
                    nd = d + w
                    work += 1
                    if nd < dB[v]:
                        dB[v] = nd
                        tB.append(v)
                        push(hb, (nd << bits) | v)
                        f = dF[v]
                        if f != INF:
                            c = nd + f
                            if c < best:
                                best = c
        if work > budget:
            for v in tF:
                dF[v] = INF
            for v in tB:
                dB[v] = INF
            tF.clear()
            tB.clear()
            return None
    for v in tF:
        dF[v] = INF
    for v in tB:
        dB[v] = INF
    tF.clear()
    tB.clear()
    return (best if best < INF else -1), work


def solve(n, m, q, vals):
    """Answers for the case tokenised in vals (N M Q then the edges and
    queries), as a list of Q exact integers (or -1)."""
    adj = [[] for _ in range(n)]
    k = 3
    end = 3 + 3 * m
    while k < end:
        u = vals[k]
        v = vals[k + 1]
        w = vals[k + 2]
        k += 3
        adj[u].append((v, w))

    by_src = {}
    for i in range(q):
        s = vals[k]
        t = vals[k + 1]
        k += 2
        group = by_src.get(s)
        if group is None:
            by_src[s] = [(t, i)]
        else:
            group.append((t, i))

    ans = [0] * q
    bits = (n - 1).bit_length()
    mask = (1 << bits) - 1
    dist = [INF] * n
    tmark = [0] * n
    touched = []
    stamp = 0
    radj = None
    dB = None
    tB = []
    use_bidir = len(by_src) <= MAX_BIDIR_SOURCES and n >= MIN_BIDIR_N

    for s, group in by_src.items():
        stamp += 1
        uniq = []
        n_targets = 0
        for t, i in group:
            if t == s:
                ans[i] = 0
            else:
                n_targets += 1
                if tmark[t] != stamp:
                    tmark[t] = stamp
                    uniq.append(t)
        if n_targets == 0:
            continue

        if use_bidir and len(uniq) <= MAX_BIDIR_TARGETS:
            if dB is None:
                dB = [INF] * n
                radj = [[] for _ in range(n)]
                for u in range(n):
                    for v, w in adj[u]:
                        radj[v].append((u, w))
            budget = BIDIR_BUDGET
            values = {}
            done = True
            for t in uniq:
                r = _bidir(s, t, adj, radj, dist, dB, touched, tB,
                           bits, mask, budget)
                if r is None:
                    done = False
                    break
                values[t], work = r
                budget -= work
            if done:
                for t, i in group:
                    if t != s:
                        ans[i] = values[t]
                continue
            # Budget exceeded: one plain search answers the whole source.

        _dijkstra_source(s, adj, dist, tmark, touched, stamp,
                         len(uniq), bits, mask)
        # settled targets have tmark reset to 0; unsettled ones keep stamp
        for t, i in group:
            if t != s:
                d = dist[t]
                ans[i] = d if d < INF else -1
        for v in touched:
            dist[v] = INF
        touched.clear()

    return ans


def main():
    in_dir = environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = environ.get("MAKEFUN_OUTPUT_DIR") or "/output"

    name = None
    for f in listdir(in_dir):
        if f.endswith(".in"):
            name = f
            break
    if name is None:
        return
    with open(in_dir + "/" + name, "rb") as fh:
        vals = list(map(int, fh.read().split()))

    n = vals[0]
    m = vals[1]
    q = vals[2]
    if m == 0:
        # No edges: s == t costs 0, every other pair is unreachable.
        k = 3
        out = []
        for _ in range(q):
            out.append("0" if vals[k] == vals[k + 1] else "-1")
            k += 2
        text = "\n".join(out)
    else:
        ans = solve(n, m, q, vals)
        text = "\n".join(map(str, ans)) + "\n"

    with open(out_dir + "/" + name[:-3] + ".out", "wb") as fh:
        fh.write(text.encode())


if __name__ == "__main__":
    main()
