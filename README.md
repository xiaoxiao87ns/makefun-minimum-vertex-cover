# Minimum Vertex Cover: Fast Exact Graph Kernel

[![make.fun · u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![rank](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/xiaoxiao87ns/makefun-minimum-vertex-cover/rank.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![reward](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/xiaoxiao87ns/makefun-minimum-vertex-cover/reward.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)

An exact minimum vertex cover solver for batches of undirected graphs
(up to 40 vertices each, up to 64 graphs per batch), written in pure
Python 3 standard library. It prints one integer per graph: the size of
a minimum vertex cover. Ranking is by CPU time, so the solver is built
for speed as well as exactness.

Bounty: [Minimum Vertex Cover: Fast Exact Graph Kernel](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)

## How it works

Per graph: edges are deduplicated, isolated vertices dropped, and the
graph is split into connected components whose answers are summed.
Each component is solved by whichever method fits its density:

- **Dense components** — the answer is `k - (maximum independent set)`,
  and the maximum independent set is found as a maximum clique in the
  complement graph with Tomita's MCQ branch and bound (greedy-coloring
  bound). Complete and near-complete graphs collapse almost instantly.
- **Sparse components** — a memoized branch and bound on the cover
  itself with degree-0/1 reductions (a leaf's neighbor is always in
  some optimal cover), component re-splitting after each reduction,
  a bipartite shortcut via Koenig's theorem (MVC = maximum matching,
  solved exactly with Kuhn's algorithm), and branching on a
  maximum-degree vertex: include it, or exclude it and take all of
  its neighbors.

Candidate algorithms compared and the v1 → v2 revision reasoning are
in [docs/candidates.md](docs/candidates.md).

## Run locally

Python 3.13 standard library only, no dependencies, no network:

```sh
python3 -P -s main.py < sample.txt
```

Sample input (C5, K4, P4):

```text
3
5 5
0 1
1 2
2 3
3 4
4 0
4 6
0 1
0 2
0 3
1 2
1 3
2 3
4 3
0 1
1 2
2 3
```

Expected output:

```text
3
3
2
```

Input format: first line `T`, then per graph a line `N M` followed by
`M` lines `u v` (undirected edges, may repeat). In grading, the batch
is read from the sole file in `/input` and answers are written to
`/output/<id>.out`; otherwise the program reads stdin and writes
stdout.

## Tests

Verified against brute force on 1,500+ random graphs (N ≤ 14, all
densities, plus empty/complete/matching/path/cycle/bipartite cases)
with zero mismatches. A stress batch of 64 mixed N=40 graphs
(dense p=0.5, sparse p=0.1, bipartite, complete, empty) finishes in
about 0.1 s, far under the 1.9 s cap.
