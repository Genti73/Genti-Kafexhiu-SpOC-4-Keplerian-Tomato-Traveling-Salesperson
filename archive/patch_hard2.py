with open("lazy_beam.py", "r", encoding="utf-8") as f:
    src = f.read()


def replace_once(s, old, new, label):
    if s.count(old) != 1:
        print(f"STOP: blloku '{label}' nuk u gjet saktësisht një herë. Asgjë nuk u ndryshua.")
        raise SystemExit(1)
    return s.replace(old, new)


src = replace_once(
    src,
    "START_TOL = float(sys.argv[10]) if len(sys.argv) > 10 else 0.08\n",
    "START_TOL = float(sys.argv[10]) if len(sys.argv) > 10 else 0.08\n"
    "CROSS_DINC = float(sys.argv[11]) if len(sys.argv) > 11 else 0.35\n",
    "parametri CROSS_DINC")
src = replace_once(
    src,
    "                            if bool(low[j]) != bool(low[c]):\n                                cross_c.append(j)\n",
    "                            if bool(low[j]) != bool(low[c]):\n"
    "                                if abs(float(inc[c]) - float(inc[j])) <= CROSS_DINC:\n"
    "                                    cross_c.append(j)\n",
    "filtri i kalimeve ulët<->lartë")
with open("lazy_beam.py", "w", encoding="utf-8") as f:
    f.write(src)
print("OK: lazy_beam.py u përditësua (kalime ulët<->lartë vetëm me diferencë inklinimi <= 0.35).")