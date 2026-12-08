import sys, os, time, pickle
import fastsweep as fs
from fastsweep import *
SECS = float(sys.argv[1]) if len(sys.argv) > 1 else 270
CK = sys.argv[2] if len(sys.argv) > 2 else "fs_state.pkl"
fs.DEADLINE[0] = time.time() + SECS
lowg, hic, stair = groups()
lo_st = [i for i in stair if INC[i] < np.pi/2 - 0.1]
mid_st = [i for i in stair if np.pi/2 - 0.1 <= INC[i] < np.pi - 0.1]
if os.path.exists(CK):
    S = pickle.load(open(CK, "rb"))
else:
    S = State(); S.start(lowg[0][0]); S.stage = 0
plan = [
    ("P1 low0",      lambda: greedy_phase(S, lowg[0], tag="P1 low0")),
    ("X1 low0->hi0", lambda: cross(S, hic[0], "X1")),
    ("P2 sweep",     lambda: greedy_phase(S, hic[0] + lo_st, sweep=True, tag="P2 sweep")),
    ("X2 ->lowmid",  lambda: cross(S, lowg[1], "X2")),
    ("P3 lowmid",    lambda: greedy_phase(S, lowg[1], tag="P3 lowmid")),
    ("X3 ->himid",   lambda: cross(S, hic[1], "X3")),
    ("P4 himid+st",  lambda: greedy_phase(S, hic[1] + mid_st, sweep=True, tag="P4 himid")),
    ("P5 hipi",      lambda: greedy_phase(S, hic[2], tag="P5 hipi")),
    ("X4 ->lowpi",   lambda: cross(S, lowg[2], "X4")),
    ("P6 lowpi",     lambda: greedy_phase(S, lowg[2], tag="P6 lowpi")),
]
while S.stage < len(plan):
    name, fn = plan[S.stage]
    ok = fn()
    if ok is False:
        print("... afati i kohes, ruaj dhe vazhdo me rishtarje"); break
    S.stage += 1
    pickle.dump(S, open(CK, "wb"))
pickle.dump(S, open(CK, "wb"))
print("stage", S.stage, "/", len(plan), " vizituar", len(S.path), "/", N, " t =", round(S.t, 3), " perjashtime", S.exc)
