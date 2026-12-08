"""Pipeline i ri per hard: shkallet zgjidhen si TSP me kosto STATIKE (kohezgjatja e kalimit A->B eshte e qendrueshme ne kohe):
kosto per cifte (Lambert), DP/beam mbi kostot, replay real; 2 kalime (kalimi 2 rillogarit kostot ne kohet reale te kalimit 1).
Pjesa tjeter (klasteret, grupet e uleta, kalimet me perjashtim) si me pare, me greedy.
Perdorim: python static_pipeline.py HYRJE.json DALJE.json [sekonda_per_thirrje] [procese]
HYRJE = nje zgjidhje ekzistuese (mbahen 305 domatet e para). Mund te nderpritet dhe rinisur: vazhdon nga <DALJE>_state.pkl."""
import sys, os, json, time, pickle
import numpy as np
from multiprocessing import Pool
import fastsweep as fs
from fastsweep import *
import beamstair as bsm
import staticdp as sd

K = 305
PASSES = int(os.environ.get("KTTSP_PASSES", 2))


def copy_state(S):
    C = State(); C.path = list(S.path); C.legs = list(S.legs); C.t = S.t; C.un = set(S.un); C.exc = S.exc
    return C


def run_costs(pool, tasks, costs, T_END, ck_obj):
    """Llogarit kostot e munguara (paralel nese ka pool). Kthen True kur mbaron, False nese mbaron koha."""
    pend = [t for t in tasks if (t[0], t[1]) not in costs]
    step = 200 if pool else 40
    while pend:
        if time.time() > T_END: return False
        chunk = pend[:step]; pend = pend[step:]
        args = [(t[2], t[3], t[4]) for t in chunk]
        res = pool.map(sd.pair_cost_star, args) if pool else [sd.pair_cost_star(a) for a in args]
        for t, r in zip(chunk, res): costs[(t[0], t[1])] = r
        ck_obj()
    return True


def static_stair(S, nodes, tag, T_END, pool, ck):
    sub = S.sub.setdefault(S.stage, {})
    if "R" not in sub:
        sub["R"] = sorted([j for j in nodes if j in S.un], key=lambda i: INC[i])
        sub["pass"] = 1; sub["best_t"] = 1e18
    R = sub["R"]; m = len(R); c0 = S.path[-1]; t0 = S.t
    lowg, hic, stair = groups()
    if "sc" not in sub:
        sc = {}
        for a in range(min(m, 10)):
            if LB[c0, R[a]] <= LIM:
                r = earliest(c0, R[a], t0, LIM, t0 + 8, wmax=0.6, ds=0.1, ts=0.05, tof_max=5.0)
                sc[a] = None if r is None else r[0] - t0
        sub["sc"] = sc
        # nyjet e lejuara si te fundit
        if INC[R[-1]] > 2.0:
            targ = hic[2]
            sub["end_ok"] = {a for a in range(m) if min(LB[R[a], z] for z in targ) <= 90.0}
        else:
            sub["end_ok"] = {a for a in range(m) if INC[R[a]] >= INC[R[-1]] - 0.12}
    while sub["pass"] <= PASSES:
        p = sub["pass"]; key = f"costs{p}"; costs = sub.setdefault(key, {})
        if p == 1:
            tref = lambda a, b: t0 + 1.5 * min(a, b)
        else:
            arr = sub["arr"]; tref = lambda a, b: min(arr.get(R[a], t0), arr.get(R[b], t0))
        tasks = [(a, b, R[a], R[b], tref(a, b)) for a in range(m) for b in range(m)
                 if a != b and LB[R[a], R[b]] <= sd.D_LB]
        if not run_costs(pool, tasks, costs, T_END, ck):
            return False
        order, val = sd.dp_order(m, costs, sub["sc"], W=9, beam=20000, end_ok=sub["end_ok"])
        if order is None:
            print(f"  {tag}: DP pa zgjidhje ne kalimin {p}"); sub["pass"] += 1; continue
        C = copy_state(S)
        bsm.replay(C, [R[a] for a in order])
        print(f"  {tag}: kalimi {p}: parashikim {val:.2f} d, REAL t = {C.t:.3f}", flush=True)
        if C.t < sub["best_t"]:
            sub["best_t"] = C.t; sub["best_order"] = [R[a] for a in order]
            arr = {}
            for idx in range(len(S.legs), len(C.legs)):
                arr[C.path[idx + 1]] = C.legs[idx][0] + C.legs[idx][1]
            arr[c0] = t0; sub["arr"] = arr
        sub["pass"] += 1; ck()
    if "best_order" not in sub:   # fallback: beam B=1 me penalitet
        print(f"  {tag}: fallback beam"); bsm.LAM[0] = 0.3
        beam = [bsm.BS(S.t, list(S.path), list(S.legs), set(S.un))]
        beam, done = bsm.beam_phase(beam, R, 1, 0.12, 0.14, time.time() + 900, tag=tag)
        sub["best_order"] = [int(j) for j in beam[0].path[len(S.path):]]
    bsm.replay(S, sub["best_order"])
    print(f"  {tag}: zgjedhur, t = {S.t:.3f}", flush=True)
    S.sub.pop(S.stage, None)
    return True


def main():
    IN, OUT = sys.argv[1], sys.argv[2]
    SECS = float(sys.argv[3]) if len(sys.argv) > 3 else 270
    NP = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    CK = OUT.replace(".json", "_state.pkl")
    T_END = time.time() + SECS
    fs.DEADLINE[0] = T_END
    lowg, hic, stair = groups()
    lo_st = [i for i in stair if INC[i] < np.pi / 2 - 0.1] + list(hic[0])
    mid_st = [i for i in stair if np.pi / 2 - 0.1 <= INC[i] < np.pi - 0.1]
    if os.path.exists(CK):
        S = pickle.load(open(CK, "rb"))
    else:
        if IN == "-":                      # nis nga zero (p.sh. medium): low0 -> kalim -> klasteri high 0
            S = State(); S.start(lowg[0][int(os.environ.get("KTTSP_START", 0))]); S.stage = 0; S.sub = {}; S.exc = 0
        else:
            x = json.load(open(IN))["x"]
            times = x[:N - 1]; tofs = x[N - 1:2 * N - 2]; order = [int(v) for v in x[2 * N - 2:]]
            S = State(); S.path = order[:K]
            S.legs = [(times[i], tofs[i], u.compute_transfer(order[i], order[i + 1], times[i], tofs[i])) for i in range(K - 1)]
            S.t = times[K - 2] + tofs[K - 2]; S.un = set(range(N)) - set(S.path)
            S.exc = sum(1 for l in S.legs if l[2] > 100.0); S.stage = 0; S.sub = {}
    save = lambda: pickle.dump(S, open(CK, "wb"))
    pool = Pool(NP) if NP > 1 else None
    head = [("greedy", lowg[0], "P1 low0"), ("cross", hic[0], "X1"), ("greedy", hic[0], "P2 high0")] if IN == "-" else []
    plan = head + [("stair", lo_st, "ST1"), ("cross", lowg[1], "X2"), ("greedy", lowg[1], "P3 low-mes"),
            ("cross", hic[1], "X3"), ("greedy", hic[1], "P4 high-mes"), ("stair", mid_st, "ST2"),
            ("greedy", hic[2], "P5 high-pi"), ("cross", lowg[2], "X4"), ("greedy", lowg[2], "P6 low-pi")]
    try:
        while S.stage < len(plan):
            kind, nodes, tag = plan[S.stage]
            if kind == "stair": ok = static_stair(S, nodes, tag, T_END, pool, save)
            elif kind == "cross": cross(S, nodes, tag); ok = True
            else: ok = greedy_phase(S, nodes, tag=tag)
            if ok is False:
                save(); print("... afati i kohes, rinis te njejten komande per te vazhduar"); return
            S.stage += 1; save()
    finally:
        if pool: pool.close()
    print("vizituar", len(S.path), "/", N, " t =", round(S.t, 3), " perjashtime", S.exc)
    if len(S.path) != N or len(set(S.path)) != N:
        print("GABIM: nuk jane vizituar te gjitha domatet"); return
    json.dump({"x": [float(v) for v in fs.to_x(S)], "f": float(S.t)}, open(OUT, "w"))
    print("U ruajt", OUT, " f =", S.t)


if __name__ == "__main__":
    main()
