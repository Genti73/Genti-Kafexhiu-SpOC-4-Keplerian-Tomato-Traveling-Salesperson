"""Permireson nje zgjidhje ekzistuese te hard: ri-optimizon dy shkallet (beam B=1 me penalitet per domatet e lena pas,
disa variante parametrash, mban me te miren) dhe rindërton pjeset e tjera me greedy.
Perdorim: python improve.py best_fast_hard.json best_improved_hard.json [sekonda_per_thirrje]"""
import sys, os, json, time, pickle
import numpy as np
import fastsweep as fs
from fastsweep import *
import beamstair as bsm
from beamstair import BS, beam_phase, replay

IN, OUT = sys.argv[1], sys.argv[2]
SECS = float(sys.argv[3]) if len(sys.argv) > 3 else 270
K = 305                                    # prefiksi (low0 + cluster high 0) mbahet nga zgjidhja ekzistuese
VARIANTS = [(0.12, 0.14, 0.3), (0.10, 0.12, 0.3), (0.12, 0.14, 0.2), (0.10, 0.12, 0.0)]
CK = OUT.replace(".json", "_state.pkl")
T_END = time.time() + SECS
fs.DEADLINE[0] = T_END
lowg, hic, stair = groups()
lo_st = [i for i in stair if INC[i] < np.pi / 2 - 0.1]
mid_st = [i for i in stair if np.pi / 2 - 0.1 <= INC[i] < np.pi - 0.1]


def init_state():
    x = json.load(open(IN))["x"]
    times = x[:N - 1]; tofs = x[N - 1:2 * N - 2]; order = [int(v) for v in x[2 * N - 2:]]
    S = State(); S.path = order[:K]
    S.legs = [(times[i], tofs[i], u.compute_transfer(order[i], order[i + 1], times[i], tofs[i])) for i in range(K - 1)]
    S.t = times[K - 2] + tofs[K - 2]
    S.un = set(range(N)) - set(S.path)
    S.exc = sum(1 for l in S.legs if l[2] > 100.0)
    S.stage = 0; S.seg_res = {}
    return S


def save(S):
    pickle.dump(S, open(CK, "wb"))


def stair_stage(S, nodes, tag):
    rem = [j for j in nodes if j in S.un]
    for v in VARIANTS:
        key = (S.stage, v)
        if key in S.seg_res: continue
        if time.time() + 100 > T_END: return False
        bsm.LAM[0] = v[2]
        beam = [BS(S.t, list(S.path), list(S.legs), set(S.un))]
        beam, done = beam_phase(beam, rem, 1, v[0], v[1], time.time() + 150, tag=tag)
        S.seg_res[key] = (beam[0].t, [int(j) for j in beam[0].path[len(S.path):]]) if done else None
        print(f"  {tag} varianti {v} -> {None if not done else round(beam[0].t, 2)}", flush=True)
        save(S)
    cand = [r for r in S.seg_res.values() if r is not None and set(r[1]) == set(rem)]
    best = min(cand, key=lambda r: r[0])
    if time.time() + 60 > T_END: return False
    replay(S, best[1])
    print(f"  {tag} rendi i zgjedhur, t pas replay = {S.t:.3f}", flush=True)
    S.seg_res = {}
    return True


S = pickle.load(open(CK, "rb")) if os.path.exists(CK) else init_state()
plan = [
    ("shkalla 1",      lambda: stair_stage(S, lo_st + hic[0], "ST1")),
    ("X2 ->lowmid",    lambda: cross(S, lowg[1], "X2")),
    ("P3 lowmid",      lambda: greedy_phase(S, lowg[1], tag="P3 lowmid")),
    ("X3 ->himid",     lambda: cross(S, hic[1], "X3")),
    ("P4 himid",       lambda: greedy_phase(S, hic[1], tag="P4 himid")),
    ("shkalla 2",      lambda: stair_stage(S, mid_st, "ST2")),
    ("P5 hipi",        lambda: greedy_phase(S, hic[2], tag="P5 hipi")),
    ("X4 ->lowpi",     lambda: cross(S, lowg[2], "X4")),
    ("P6 lowpi",       lambda: greedy_phase(S, lowg[2], tag="P6 lowpi")),
]
while S.stage < len(plan):
    ok = plan[S.stage][1]()
    if ok is False:
        print("... afati i kohes, ruaj dhe rinis komanden per te vazhduar"); break
    S.stage += 1
    save(S)
save(S)
print("stage", S.stage, "/", len(plan), " vizituar", len(S.path), "/", N, " t =", round(S.t, 3), " perjashtime", S.exc)
if S.stage == len(plan) and (len(S.path) != N or len(set(S.path)) != N):
    print("GABIM: nuk jane vizituar te gjitha domatet", len(S.path), "/", N)
elif S.stage == len(plan):
    json.dump({"x": [float(v) for v in fs.to_x(S)], "f": float(S.t)}, open(OUT, "w"))
    print("U ruajt", OUT, " f =", S.t)
