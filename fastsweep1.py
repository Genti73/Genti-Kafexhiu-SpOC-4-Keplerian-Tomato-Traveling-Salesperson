"""Greedy me kandidatet e plote + struktura e instances hard (low0 -> high0 -> shkalla -> low_mes -> high_mes -> shkalla -> high_pi -> low_pi)."""
import sys, time, json, pickle, numpy as np
from utils_users import TomatoProblem

import os
INST = os.environ.get("KTTSP_INST", "problems/hard.kttsp")
LIM, LIM_EXC = 99.9, 599.9
u = TomatoProblem(INST)
P = np.array(u.tomato_orbital_parameters)
A, E, INC, RAAN = P[:, 0], P[:, 1], P[:, 2], P[:, 3]
N = len(A)
LOWM = A < 8e6
MU = 4.9048695e12
nvec = np.stack([np.sin(INC) * np.sin(RAAN), -np.sin(INC) * np.cos(RAAN), np.cos(INC)], 1)
H = nvec * np.sqrt(MU * A * (1 - E ** 2))[:, None]
APO = A * (1 + E)
LB = np.linalg.norm(H[:, None] - H[None], axis=2) / np.maximum(APO[:, None], APO[None])


def earliest(c, j, t, lim, ub, wmax, ds, ts, tof_max):
    """Mbritja me e hershme c->j (dep>=t) me dv<=lim dhe mbritje < ub. Kthen (arr,dep,tof,dv) ose None."""
    best = ub
    res = None
    k = 0
    while True:
        dep = t + k * ds
        if dep > t + wmax + 1e-12 or dep + ts >= best - 1e-9:
            break
        tof = ts
        while dep + tof < best - 1e-9 and tof <= tof_max:
            dv = u.compute_transfer(c, j, dep, tof)
            if dv <= lim:
                best = dep + tof
                res = (best, dep, tof, dv)
                break
            tof += ts
        k += 1
    return res


def rank_cands(c, t, cands):
    """Rend kandidatet sipas shpejtesise se nevojshme per t'u arritur (heuristike e lire)."""
    rc, _ = u.tomatoes[c].eph(t)
    rc = np.array(rc)
    sc = []
    for j in cands:
        m = 1e18
        for tau in (0.03, 0.08, 0.15, 0.3):
            rj, _ = u.tomatoes[j].eph(t + tau)
            m = min(m, np.linalg.norm(np.array(rj) - rc) / tau)
        sc.append(m)
    return [cands[i] for i in np.argsort(sc)]


GRID = [0.02, 0.01]


def best_next(c, t, cands, lim=LIM, wmax=0.4, ds=None, ts=None, tof_max=1.2):
    ds = GRID[0] if ds is None else ds
    ts = GRID[1] if ts is None else ts
    cands = [j for j in cands if LB[c, j] <= lim]
    ub = t + wmax + tof_max
    bestj, bestr = None, None
    for j in rank_cands(c, t, cands):
        r = earliest(c, j, t, lim, ub, wmax, ds, ts, tof_max)
        if r is not None:
            ub = r[0]; bestj, bestr = j, r
    return bestj, bestr


class State:
    def __init__(self):
        self.path = []      # nodes
        self.legs = []      # (dep, tof, dv)
        self.t = 0.0
        self.exc = 0
        self.un = set(range(N))

    def start(self, node, t=0.0):
        self.path = [node]; self.t = t; self.un.discard(node)

    def add(self, j, r):
        arr, dep, tof, dv = r
        self.legs.append((dep, tof, dv)); self.path.append(j); self.t = arr; self.un.discard(j)
        if dv > 100.0: self.exc += 1


DEADLINE = [None]


def greedy_phase(S, allowed, sweep=False, wfwd=0.10, force=0.12, tag="", report=25):
    allowed = set(allowed) & S.un
    t0 = time.time(); n0 = len(S.path)
    while allowed & S.un:
        if DEADLINE[0] and time.time() > DEADLINE[0]:
            return False
        c = S.path[-1]
        un = [j for j in allowed if j in S.un]
        if sweep:
            mn = min(INC[j] for j in un)
            if INC[c] - mn > force:
                cands = [j for j in un if INC[j] <= mn + 0.02]
            else:
                cands = [j for j in un if INC[j] <= mn + wfwd]
        else:
            cands = un
        wmax, tof_max = 0.4, 1.2
        while True:
            j, r = best_next(c, S.t, cands, wmax=wmax, tof_max=tof_max)
            if j is not None: break
            wmax *= 2; tof_max *= 1.5
            if wmax > 30:
                raise RuntimeError(f"{tag}: ngec ne {c}, t={S.t:.2f}, {len(un)} te mbetura")
        S.add(j, r)
        if (len(S.path) - n0) % report == 0:
            print(f"  {tag} {len(S.path)-n0:4d} te vizituara  t={S.t:8.3f}  ({time.time()-t0:.0f}s)", flush=True)
    return True


def cross(S, dest, tag="", ts=0.02):
    c = S.path[-1]
    dest = [j for j in dest if j in S.un]
    ub = S.t + 6.0
    bj, br = None, None
    for j in dest:
        r = earliest(c, j, S.t, LIM_EXC, ub, wmax=1.5, ds=0.05, ts=ts, tof_max=2.5)
        if r is not None:
            ub = r[0]; bj, br = j, r
    if bj is None:
        raise RuntimeError(f"{tag}: asnje kalim perjashtimi nga {c}")
    S.add(bj, br)
    print(f"  {tag} kalim perjashtimi {c}->{bj}  dv={br[3]:.1f}  t={S.t:.3f}", flush=True)


def groups():
    low = np.where(LOWM)[0]
    hi = np.where(~LOWM)[0]
    cent = {0: 0.0, 1: np.pi / 2, 2: np.pi}
    lowg = {k: [i for i in low if abs(INC[i] - cent[k]) < 0.1] for k in cent}
    hic = {k: [i for i in hi if abs(INC[i] - cent[k]) < 0.1] for k in cent}
    stair = [i for i in hi if all(abs(INC[i] - cent[k]) >= 0.1 for k in cent)]
    return lowg, hic, stair


def save(S, fn):
    pickle.dump(S, open(fn, "wb"))


def to_x(S):
    n = len(S.path)
    times = [l[0] for l in S.legs]; tofs = [l[1] for l in S.legs]
    return times + tofs + [int(v) for v in S.path]
