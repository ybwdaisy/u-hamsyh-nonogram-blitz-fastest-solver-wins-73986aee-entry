"""Nonogram Blitz solver.

Reads one puzzle from /input/<id>.in, writes the solved grid to
/output/<id>.out.  Pure standard library, deterministic, no I/O besides
the input/output files, no clock, no randomness.

Method: exact line solving with bit-parallel dynamic programming.
For each line (row/column) with clue runs and known filled/empty cells,
two prefix/suffix feasibility masks are built with integer bit tricks:

  PFx[j][p] -- first j runs fit in the first p cells, all known-filled
               cells in [0, p) covered by a run.
  SFx[j][p] -- runs j..k-1 fit in cells [p, n), all known-filled cells
               in [p, n) covered by a run.

A run start is forward/backward valid when the prefix/suffix fits around
it; the union of the windows of all valid starts is the possibly-filled
set, and a cell is possibly empty when some split (j runs before it, the
rest after it) fits.  Cells filled in every placement are forced filled,
cells empty in every placement are forced empty.  This is the complete
line-solve: no placement enumeration, O(n*k) small-int ops per line.

Lines are propagated through a queue (only lines touching a newly fixed
cell are re-solved).  The hidden puzzles are guaranteed line-solvable,
but a deterministic probing fallback (try filled, then empty) is kept in
case propagation ever stalls.
"""

import os
import sys
from collections import deque


def solve_line(runs, F, E, n, full):
    """Exact line solve.

    runs: list of run lengths for this line.
    F: bitmask of known-filled cells (bit p = cell p).
    E: bitmask of known-empty cells.
    n: line length. full: (1 << n) - 1.
    Returns (new_filled, new_empty) masks of newly forced cells,
    or None when no placement is consistent with the known cells.
    """
    k = len(runs)
    nmask = (1 << (n + 1)) - 1  # indices 0..n

    # spreadF: bit t set iff F has a bit <= t (t in 0..n).
    S = F
    S |= S << 1
    S |= S << 2
    S |= S << 4
    S |= S << 8
    S |= S << 16
    S &= nmask
    # B0: bit p set iff no filled-known cell in [0, p).
    B0 = (((~S) << 1) | 1) & nmask
    # spreadR: bit p set iff F has a bit >= p.
    SR = F
    SR |= SR >> 1
    SR |= SR >> 2
    SR |= SR >> 4
    SR |= SR >> 8
    SR |= SR >> 16
    # BA: bit p set iff no filled-known cell in [p, n).
    BA = (~SR) & nmask

    # noFm: bit p set iff cells [p, p+m) hold no filled-known cell.
    noF1 = (~F) & full
    noF2 = noF1 & (noF1 >> 1)
    noF4 = noF2 & (noF2 >> 2)
    noF8 = noF4 & (noF4 >> 4)
    noF16 = noF8 & (noF8 >> 8)

    # noE[j]: bit s set iff the window [s, s+L) holds no empty-known cell.
    noE = []
    for L in runs:
        W = 0
        e = E
        for _ in range(L):
            W |= e
            e >>= 1
        noE.append((~W) & ((1 << (n - L + 1)) - 1))

    # PFx[j]: bit p set iff first j runs fit in first p cells.
    PFx = [0] * (k + 1)
    PFx[0] = B0
    for j in range(1, k + 1):
        L = runs[j - 1]
        H = (PFx[j - 1] << 1) & ~(F << 1) & noE[j - 1]
        if j == 1:
            H |= noE[0] & 1
        Y = (H << L) & nmask
        Y |= (Y & noF1) << 1
        Y |= (Y & noF2) << 2
        Y |= (Y & noF4) << 4
        Y |= (Y & noF8) << 8
        Y |= (Y & noF16) << 16
        PFx[j] = Y & nmask
    if not (PFx[k] >> n) & 1:
        return None  # no placement fits at all

    # SFx[j]: bit p set iff runs j.. fit in cells [p, n); bit n+1 is a
    # sentinel meaning "empty suffix always fits".
    top = 1 << (n + 1)
    SFx = [0] * (k + 1)
    SFx[k] = BA | top
    for j in range(k - 1, -1, -1):
        L = runs[j]
        H = (SFx[j + 1] >> (L + 1)) & ~(F >> L) & noE[j]
        Y = H
        Y |= (Y >> 1) & noF1
        Y |= (Y >> 2) & noF2
        Y |= (Y >> 4) & noF4
        Y |= (Y >> 8) & noF8
        Y |= (Y >> 16) & noF16
        SFx[j] = Y & nmask  # note: no sentinel bit here; bit n+1 == 1
        # is only valid for SFx[k] (zero runs left to place)

    # Possibly-filled: union of the windows of all valid run starts.
    PF = 0
    for j in range(k):
        L = runs[j]
        Fj = (PFx[j] << 1) & ~(F << 1) & noE[j] & ~(F >> L)
        if j == 0:
            Fj |= noE[0] & ~(F >> L) & 1
        Bj = (SFx[j + 1] >> (L + 1)) & ~(F >> L) & noE[j]
        V = Fj & Bj
        for _ in range(L):
            PF |= V
            V <<= 1
    PF &= full

    # Possibly-empty: some split (j runs before, rest after) fits.
    PE = 0
    for j in range(k + 1):
        PE |= PFx[j] & (SFx[j] >> 1)
    PE &= full
    PE &= ~F

    newF = PF & ~PE & ~F & ~E
    newE = PE & ~PF & ~E & ~F
    return (newF, newE)


def propagate(runs_r, runs_c, rF, rE, cF, cE, n):
    """Queue propagation to a fixed point.  Mutates the masks in place.
    Returns False on contradiction, True otherwise."""
    full = (1 << n) - 1
    q = deque()
    inq_r = [False] * n
    inq_c = [False] * n
    for i in range(n):
        q.append((0, i))
        inq_r[i] = True
    for j in range(n):
        q.append((1, j))
        inq_c[j] = True
    while q:
        is_col, idx = q.popleft()
        if is_col:
            inq_c[idx] = False
            F = cF[idx]
            E = cE[idx]
            # NOTE: no "skip when fully known" shortcut here. A line can
            # become fully known through perpendicular updates, and only
            # a solve verifies its final assignment against its clue.
            res = solve_line(runs_c[idx], F, E, n, full)
            if res is None:
                return False
            nf, ne = res
            if not (nf | ne):
                continue
            cF[idx] = F | nf
            cE[idx] = E | ne
            ch = nf
            while ch:
                b = ch & -ch
                r = b.bit_length() - 1
                ch ^= b
                rF[r] |= 1 << idx
                if not inq_r[r]:
                    q.append((0, r))
                    inq_r[r] = True
            ch = ne
            while ch:
                b = ch & -ch
                r = b.bit_length() - 1
                ch ^= b
                rE[r] |= 1 << idx
                if not inq_r[r]:
                    q.append((0, r))
                    inq_r[r] = True
        else:
            inq_r[idx] = False
            F = rF[idx]
            E = rE[idx]
            res = solve_line(runs_r[idx], F, E, n, full)
            if res is None:
                return False
            nf, ne = res
            if not (nf | ne):
                continue
            rF[idx] = F | nf
            rE[idx] = E | ne
            ch = nf
            while ch:
                b = ch & -ch
                c = b.bit_length() - 1
                ch ^= b
                cF[c] |= 1 << idx
                if not inq_c[c]:
                    q.append((1, c))
                    inq_c[c] = True
            ch = ne
            while ch:
                b = ch & -ch
                c = b.bit_length() - 1
                ch ^= b
                cE[c] |= 1 << idx
                if not inq_c[c]:
                    q.append((1, c))
                    inq_c[c] = True
    return True


def search(runs_r, runs_c, rF, rE, cF, cE, n):
    """Propagate; if cells stay unknown, probe deterministically.
    Returns (rF, rE, cF, cE) solved, or None when unsatisfiable."""
    rF = rF[:]
    rE = rE[:]
    cF = cF[:]
    cE = cE[:]
    if not propagate(runs_r, runs_c, rF, rE, cF, cE, n):
        return None
    full = (1 << n) - 1
    for i in range(n):
        u = full & ~(rF[i] | rE[i])
        if u:
            b = u & -u
            j = b.bit_length() - 1
            a = rF[:]
            a[i] |= b
            cc = cF[:]
            cc[j] |= 1 << i
            s = search(runs_r, runs_c, a, rE, cc, cE, n)
            if s is not None:
                return s
            a = rE[:]
            a[i] |= b
            cc = cE[:]
            cc[j] |= 1 << i
            return search(runs_r, runs_c, rF, a, cF, cc, n)
    return (rF, rE, cF, cE)


def parse_clue(s):
    s = s.strip()
    return [] if not s else [int(x) for x in s.split()]


def main():
    if len(sys.argv) >= 3:
        inp, outp = sys.argv[1], sys.argv[2]
    else:
        names = sorted(x for x in os.listdir('/input') if x.endswith('.in'))
        name = names[0]
        inp = os.path.join('/input', name)
        outp = os.path.join('/output', name[:-3] + '.out')
    with open(inp, 'r') as f:
        lines = f.read().split('\n')
    n = int(lines[0].strip())
    while len(lines) < 2 * n + 1:
        lines.append('')
    runs_r = [parse_clue(s) for s in lines[1:1 + n]]
    runs_c = [parse_clue(s) for s in lines[1 + n:1 + 2 * n]]

    rF = [0] * n
    rE = [0] * n
    cF = [0] * n
    cE = [0] * n
    res = search(runs_r, runs_c, rF, rE, cF, cE, n)
    if res is None:
        # No solution exists (cannot happen for valid puzzles); emit an
        # empty grid rather than crashing so the run still writes output.
        out = '\n'.join('.' * n for _ in range(n)) + '\n'
    else:
        rF = res[0]
        out = '\n'.join(
            ''.join('#' if (rF[i] >> j) & 1 else '.' for j in range(n))
            for i in range(n)
        ) + '\n'
    od = os.path.dirname(outp)
    if od:
        os.makedirs(od, exist_ok=True)
    with open(outp, 'w') as f:
        f.write(out)


if __name__ == '__main__':
    main()
