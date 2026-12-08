import sys, json, pickle
import fastsweep as fs
S = pickle.load(open(sys.argv[1], "rb"))
x = fs.to_x(S)
json.dump({"x": [float(v) for v in x], "f": float(S.t)}, open(sys.argv[2], "w"))
print("ruajtur", sys.argv[2], "f =", S.t)
