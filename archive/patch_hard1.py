with open("lazy_beam.py", "r", encoding="utf-8") as f:
    src = f.read()

old = """                    n_cross = n_same = 0
                    for j in exc_order[c]:           # kalime strukturore, të ndara sipas llojit
                        if (U >> j) & 1 and LB[c, j] > dv_max and okj(j):
                            if bool(low[j]) != bool(low[c]):
                                if n_cross < M_EXC:
                                    cl.append((j, 1))
                                    n_cross += 1
                            elif n_same < 3:
                                cl.append((j, 1))
                                n_same += 1
                            if n_cross >= M_EXC and n_same >= 3:
                                break
"""
new = """                    n_same = 0
                    cross_c = []
                    for j in exc_order[c]:           # kalime strukturore, të ndara sipas llojit
                        if (U >> j) & 1 and LB[c, j] > dv_max and okj(j):
                            if bool(low[j]) != bool(low[c]):
                                cross_c.append(j)
                            elif n_same < 3:
                                cl.append((j, 1))
                                n_same += 1
                    if SWEEP and low[c]:             # dalja nga grupi i ulët: drejt shkallës pranë frontit
                        cross_c.sort(key=lambda j: sweep_key[j] - front)
                    for j in cross_c[:M_EXC]:
                        cl.append((j, 1))
"""
if src.count(old) != 1:
    print("STOP: blloku nuk u gjet saktësisht një herë. Asgjë nuk u ndryshua.")
    raise SystemExit(1)
with open("lazy_beam.py", "w", encoding="utf-8") as f:
    f.write(src.replace(old, new))
print("OK: lazy_beam.py u përditësua (dalja nga grupi i ulët drejt frontit të shkallës).")