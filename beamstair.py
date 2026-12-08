"""Beam search per segmentet e shkalles (domate te vetme). Perdor kandidate te shumte dhe mban B gjendjet me te mira."""
import sys, time, pickle, copy
import numpy as np
import fastsweep as fs
from fastsweep import *


def earliest_coarse(c, j, t, lim, ub, wmax, ds=0.04, ts=0.02, tof_max=3.0):
    return earliest(c, j, t, lim, ub, wmax, ds, ts, tof_max)


class BS:
    __slots__ = ("t", "path", "legs", "un")
    def __init__(self, t, path, legs, un):
        self.t, self.path, self.legs, self.un = t, path, legs, un


def expand(bs, allowed_un, wfwd, force, wmax=3.0, kmax=12, tof_max=3.0):
    c = bs.path[-1]
    un = [j for j in allowed_un if j in bs.un]
    mn = min(INC[j] for j in un)
    if INC[c] - mn > force:
        cands = [j for j in un if INC[j] <= mn + 0.02]
    else:
        cands = [j for j in un if INC[j] <= mn + wfwd]
    cands = [j for j in cands if LB[c, j] <= LIM]
    # kufizo ne kmax me te afertit sipas inc
    cands = sorted(cands, key=lambda j: abs(INC[j] - INC[c]))[:kmax]
    out = []
    ub = bs.t + wmax + tof_max
    for j in cands:
        r = earliest_coarse(c, j, bs.t, LIM, ub, wmax, tof_max=tof_max)
        if r is not None:
            out.append((j, r))
    return out


LAM = [0.0]


def beam_phase(beam, allowed, B, wfwd, force, deadline, tag=""):
    allowed = set(allowed)
    t0 = time.time()
    while True:
        rem = allowed & beam[0].un
        if not rem:
            return beam, True
        if time.time() > deadline:
            return beam, False
        children = {}
        for bs in beam:
            exp = expand(bs, rem, wfwd, force)
            for wm, tm in ((8.0, 6.0), (20.0, 12.0), (40.0, 25.0)):
                if exp: break
                exp = expand(bs, rem, wfwd, force, wmax=wm, tof_max=tm)
            for j, r in exp:
                arr, dep, tof, dv = r
                key = (j, frozenset(bs.un - {j}) if len(bs.un) < 0 else (j, len(bs.un), hash(frozenset(rem - {j}))))
                if key not in children or children[key][0] > arr:
                    children[key] = (arr, bs, j, r)
        if not children:
            raise RuntimeError("beam bosh ne " + tag)
        def pen(z):
            arr, bs, j, r = z
            behind = sum(1 for k in rem if k != j and INC[k] < INC[j])
            return arr + LAM[0] * behind
        best = sorted(children.values(), key=pen)[:B]
        nb = []
        for arr, bs, j, r in best:
            un = set(bs.un); un.discard(j)
            nb.append(BS(arr, bs.path + [j], bs.legs + [(r[1], r[2], r[3])], un))
        beam = nb
        left = len(rem) - 1
        if left % 5 == 0:
            print(f"  {tag} mbeten {left:3d}  t_best={beam[0].t:8.3f}  ({time.time()-t0:.0f}s)", flush=True)


def replay(S, order, lim=LIM):
    """Rillogarit kohet me rrjete te imet (ds=0.02, ts=0.01) per nje rend te dhene te nyjeve."""
    for j in order:
        c = S.path[-1]
        wmax = 0.6; tmax = 2.0
        while True:
            r = earliest(c, j, S.t, lim, S.t + wmax + tmax, wmax, 0.02, 0.01, tmax)
            if r: break
            wmax *= 2; tmax *= 1.5
            if wmax > 40: raise RuntimeError("replay ngec")
        S.add(j, r)
