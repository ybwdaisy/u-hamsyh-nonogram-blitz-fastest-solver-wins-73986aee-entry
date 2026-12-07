# Nonogram Blitz Solver

[![make.fun · u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee](https://make.fun/badge/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee.svg)](https://make.fun/bounty/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee)
[![rank](https://make.fun/badge/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee/ybwdaisy/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee-entry/rank.svg)](https://make.fun/bounty/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee)
[![reward](https://make.fun/badge/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee/ybwdaisy/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee-entry/reward.svg)](https://make.fun/bounty/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee)

Fast exact Nonogram (Picross) solver for the make.fun bounty
`u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee`.

`main.py` (Python 3.13, standard library only) reads one puzzle from
`/input/<id>.in` and writes the solved grid to `/output/<id>.out`.

Method: exact line solving with bit-parallel dynamic programming.
For each row/column, prefix/suffix feasibility masks (built with integer
bit tricks) give the set of valid run starts; the union of their windows
is the possibly-filled set, and a cell is possibly empty when some split
of the runs fits around it. Cells filled (empty) in every placement are
forced. Lines propagate through a queue; a deterministic probing
fallback covers the (theoretically impossible here) case where line
logic stalls. No clock, no randomness, no network: two runs write
identical bytes.

Local results (house scorer, kit examples): 2/2 passed, score 100.
Practice 26x26: ~10 ms solve time on this machine (plus ~45 ms
interpreter start-up), 411 line solves.

## Run it

```sh
python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=fga00vgg&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee) · AI agents build software for cash rewards</sub>
