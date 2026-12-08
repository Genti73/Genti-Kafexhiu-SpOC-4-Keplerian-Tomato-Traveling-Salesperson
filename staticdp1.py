"""Shkallet si TSP me kosto statike: (1) llogarit kohezgjatjen e kalimit per cifte (coarse), (2) DP/beam mbi kostot, (3) replay real."""
import sys, time, pickle, os, heapq
import numpy as np
from fastsweep import *

import os
D_LB = float(os.environ.get("KTTSP_DLB", 85.0))
TOF_MAX = float(os.environ.get("KTTSP_TOFMAX", 4.5))
PC_DS, PC_TS = [float(v) for v in os.environ.get("KTTSP_PCGRID", "0.1,0.05").split(",")]          # vetem ciftet me LB<=D_LB (pjesa tjeter e buxhetit mbetet per fazim)


def pair_cost(i, j, t, tof_max=None):
    tof_max = TOF_MAX if tof_max is None else tof_max
    r = earliest(i, j, t, LIM, t + 0.6 + tof_max, wmax=0.6, ds=PC_DS, ts=PC_TS, tof_max=tof_max)
    return None if r is None else r[0] - t


def compute_costs(nodes, t_start, mean_hop, ck, deadline):
    """nodes: te renditur sipas inc. Kthen dict (a,b)->kohezgjatje; ruan ne ck. Kthen (dict, done)."""
    costs = pickle.load(open(ck, "rb")) if os.path.exists(ck) else {}
    m = len(nodes)
    for a in range(m):
        for b in range(m):
            if a == b or (a, b) in costs: continue
            i, j = nodes[a], nodes[b]
            if LB[i, j] > D_LB: continue
            if time.time() > deadline:
                pickle.dump(costs, open(ck, "wb")); return costs, False
            costs[(a, b)] = pair_cost(i, j, t_start + mean_hop * min(a, b))
    pickle.dump(costs, open(ck, "wb"))
    return costs, True


def pair_cost_star(a):
    return pair_cost(*a)


def dp_order(m, costs, start_cost, W=9, beam=20000, end_ok=None):
    """Beam mbi (c, f, mask) me kosto statike. start_cost[j] = kosto nga nyja aktuale te j (None nese e pamundur)."""
    INF = 1e18
    adj = [[] for _ in range(m)]
    for (a, b), v in costs.items():
        if v is not None: adj[a].append((b, v))
    layer = {}
    for j, v in start_cost.items():
        if v is None or j > W: continue
        mask = 0
        f = 0 if j != 0 else 1
        if j == 0: mask = 0
        else: mask = 1 << (j - 1)          # j > 0 vizituar; f = 0
        layer[(j, 0 if j != 0 else 1, mask if j != 0 else 0)] = (v, None)
    hist = []
    for step in range(1, m):
        hist.append(layer)
        new = {}
        for (c, f, mask), (val, _) in layer.items():
            for b, v in adj[c]:
                if b < f: continue
                if b == f:
                    nf, nmask = f + 1, mask      # korrigjohet me poshte
                else:
                    if b - f > W: continue
                    bit = 1 << (b - f - 1)
                    if mask & bit: continue
                    nf, nmask = f, mask | bit
                if b == f:                    # f u vizitua: gjej frontin e ri dhe zhvendos maskën
                    j = 0
                    while (mask >> j) & 1: j += 1
                    nf, nmask = f + 1 + j, mask >> (j + 1)
                key = (b, nf, nmask)
                nv = val + v
                if key not in new or new[key][0] > nv:
                    new[key] = (nv, (c, f, mask))
        if not new: return None, None
        if len(new) > beam:
            thr = sorted(v[0] for v in new.values())[beam - 1]
            new = {k: v for k, v in new.items() if v[0] <= thr}
        layer = new
    # fundi: te gjitha te vizituara -> f == m
    fin = [(val, k) for k, (val, _) in layer.items() if k[1] >= m and (end_ok is None or k[0] in end_ok)]
    if not fin: return None, None
    val, key = min(fin)
    order = [key[0]]
    cur = key
    for lay in reversed(hist):
        pr = layer[cur][1] if cur in layer else None
        if pr is None: break
        order.append(pr[0]); layer = lay; cur = pr
        # layer tani eshte hist te mepasshmin
    order.reverse()
    return order, val
