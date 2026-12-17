#!/usr/bin/env python3
"""Exact minimum vertex cover size for a batch of undirected graphs.

Reads a batch from the sole file in /input (file mode) or from stdin
(stdio mode), and writes one integer per graph: the exact size of a
minimum vertex cover.

Input format:
    line 1: T (number of graphs)
    per graph: line "N M", then M lines "u v" (undirected edges)

Strategy (per graph):
  * deduplicate edges, drop isolated vertices;
  * split into connected components and sum the answers;
  * per component, pick the solver by density:
      - dense:  answer = k - (maximum independent set), found as a
        maximum clique in the complement graph via Tomita's MCQ
        branch and bound with a greedy-coloring bound;
      - sparse: memoized branch and bound on the vertex cover itself
        with degree-0/1 reductions, component splitting, a bipartite
        shortcut (Koenig: MVC = maximum matching), and branching on a
        maximum-degree vertex (include it, or exclude it and take all
        its neighbors).
"""

import os
import sys


# --------------------------------------------------------------------------
# bit helpers


def iter_bits(mask):
    while mask:
        lsb = mask & -mask
        yield lsb.bit_length() - 1
        mask ^= lsb


def components_of(mask, adj):
    """Connected components (as bitmasks) of the subgraph induced by mask."""
    comps = []
    rest = mask
    while rest:
        seed = rest & -rest
        comp = seed
        frontier = seed
        while frontier:
            nxt = 0
            for v in iter_bits(frontier):
                nxt |= adj[v] & rest & ~comp
            comp |= nxt
            frontier = nxt
        comps.append(comp)
        rest &= ~comp
    return comps


# --------------------------------------------------------------------------
# bipartite maximum matching (Kuhn's algorithm), vertices are local 0..k-1


def bipartite_mvc(mask, adj, color):
    """MVC size of a bipartite induced subgraph = max matching size."""
    left = [v for v in iter_bits(mask) if color[v] == 0]
    match_r = {}

    def try_augment(u, seen):
        for w in iter_bits(adj[u] & mask):
            if w in seen:
                continue
            seen.add(w)
            if w not in match_r or try_augment(match_r[w], seen):
                match_r[w] = u
                return True
        return False

    matching = 0
    for u in left:
        if try_augment(u, set()):
            matching += 1
    return matching


def bipartition(mask, adj):
    """Return a dict vertex->0/1 coloring if bipartite, else None."""
    color = {}
    for start in iter_bits(mask):
        if start in color:
            continue
        color[start] = 0
        stack = [start]
        while stack:
            v = stack.pop()
            for w in iter_bits(adj[v] & mask):
                if w not in color:
                    color[w] = color[v] ^ 1
                    stack.append(w)
                elif color[w] == color[v]:
                    return None
    return color


# --------------------------------------------------------------------------
# Tomita maximum clique (for the dense path, on the complement graph)


def max_clique_size(n, adj):
    """Exact maximum clique size via MCQ branch and bound."""
    best = [0]

    def color_sort(p_list):
        order = []
        bounds = []
        uncolored = list(p_list)
        color = 0
        while uncolored:
            color += 1
            avail = list(uncolored)
            while avail:
                v = avail.pop(0)
                order.append(v)
                bounds.append(color)
                uncolored.remove(v)
                av = adj[v]
                avail = [x for x in avail if not (av >> x) & 1]
        return order, bounds

    def expand(size, p_list):
        order, bounds = color_sort(p_list)
        for i in range(len(order) - 1, -1, -1):
            if size + bounds[i] <= best[0]:
                return
            v = order[i]
            av = adj[v]
            new_p = [x for x in order[:i] if (av >> x) & 1]
            if new_p:
                expand(size + 1, new_p)
            elif size + 1 > best[0]:
                best[0] = size + 1

    expand(0, list(range(n)))
    return best[0]


# --------------------------------------------------------------------------
# sparse path: memoized branch and bound with reductions


def sparse_mvc(k, adj):
    """Exact MVC size for a connected sparse graph on vertices 0..k-1."""
    cache = {}
    full = (1 << k) - 1

    def solve(mask):
        if mask in cache:
            return cache[mask]
        taken = 0
        m = mask
        # Degree-0 / degree-1 reductions.
        while True:
            reduced = False
            for v in iter_bits(m):
                nbrs = adj[v] & m
                d = nbrs.bit_count()
                if d == 0:
                    m &= ~(1 << v)
                    reduced = True
                    break
                if d == 1:
                    u = (nbrs & -nbrs).bit_length() - 1
                    taken += 1
                    m &= ~((1 << v) | (1 << u))
                    reduced = True
                    break
            if not reduced:
                break
        if m == 0:
            result = taken
        else:
            comps = components_of(m, adj)
            if len(comps) > 1:
                result = taken + sum(solve(c) for c in comps)
            else:
                color = bipartition(m, adj)
                if color is not None:
                    result = taken + bipartite_mvc(m, adj, color)
                else:
                    # Branch on a maximum-degree vertex.
                    bv, bd = -1, -1
                    for v in iter_bits(m):
                        d = (adj[v] & m).bit_count()
                        if d > bd:
                            bv, bd = v, d
                    nbr_mask = adj[bv] & m
                    include = 1 + solve(m & ~(1 << bv))
                    exclude = bd + solve(m & ~((1 << bv) | nbr_mask))
                    result = taken + min(include, exclude)
        cache[mask] = result
        return result

    return solve(full)


# --------------------------------------------------------------------------
# per-graph driver


def mvc_size(n, edges):
    adj = [0] * n
    for u, v in edges:
        if u == v or not (0 <= u < n) or not (0 <= v < n):
            continue
        adj[u] |= 1 << v
        adj[v] |= 1 << u
    active = 0
    for v in range(n):
        if adj[v]:
            active |= 1 << v
    if not active:
        return 0
    total = 0
    for comp in components_of(active, adj):
        verts = list(iter_bits(comp))
        k = len(verts)
        if k == 1:
            continue
        # Remap to local labels 0..k-1.
        index = {v: i for i, v in enumerate(verts)}
        ladj = [0] * k
        ecount = 0
        for v in verts:
            i = index[v]
            mask = 0
            for w in iter_bits(adj[v] & comp):
                mask |= 1 << index[w]
            ladj[i] = mask
            ecount += mask.bit_count()
        ecount //= 2
        if ecount * 4 > k * (k - 1):
            # Dense: MIS via max clique on the complement.
            all_mask = (1 << k) - 1
            cadj = [all_mask ^ ladj[i] ^ (1 << i) for i in range(k)]
            total += k - max_clique_size(k, cadj)
        else:
            total += sparse_mvc(k, ladj)
    return total


def solve_text(data):
    """Parse the whole batch text and return the output lines."""
    nums = [int(x) for x in data.split()]
    if not nums:
        return []
    pos = 0
    t = nums[pos]
    pos += 1
    out = []
    for _ in range(t):
        if pos + 1 >= len(nums) + 1 or pos >= len(nums):
            break
        n = nums[pos]
        m = nums[pos + 1] if pos + 1 < len(nums) else 0
        pos += 2
        edges = []
        for _ in range(m):
            if pos + 1 >= len(nums):
                break
            edges.append((nums[pos], nums[pos + 1]))
            pos += 2
        out.append(str(mvc_size(n, edges)))
    return out


def main():
    # File mode: /input exists and contains a file -> read it, write /output.
    if os.path.isdir("/input"):
        files = sorted(f for f in os.listdir("/input") if f.endswith(".in"))
        if files:
            name = files[0]
            with open(os.path.join("/input", name), "r") as fh:
                lines = solve_text(fh.read())
            os.makedirs("/output", exist_ok=True)
            out_name = name[:-3] + ".out"
            with open(os.path.join("/output", out_name), "w") as fh:
                fh.write("\n".join(lines))
                if lines:
                    fh.write("\n")
            return
    # Stdio mode.
    lines = solve_text(sys.stdin.read())
    sys.stdout.write("\n".join(lines))
    if lines:
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
