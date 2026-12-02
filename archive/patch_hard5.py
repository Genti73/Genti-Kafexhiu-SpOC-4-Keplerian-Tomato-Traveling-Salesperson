with open("lazy_beam.py", "r", encoding="utf-8") as f:
    src = f.read()


def replace_once(s, old, new, label):
    if s.count(old) != 1:
        print(f"STOP: blloku '{label}' nuk u gjet saktësisht një herë. Asgjë nuk u ndryshua.")
        raise SystemExit(1)
    return s.replace(old, new)


src = replace_once(
    src,
    "CROSS_DINC = float(sys.argv[11]) if len(sys.argv) > 11 else 0.35\n",
    "CROSS_DINC = float(sys.argv[11]) if len(sys.argv) > 11 else 0.35\n"
    "STRAGGLE = float(sys.argv[12]) if len(sys.argv) > 12 else 0.10\n",
    "parametri STRAGGLE")
src = replace_once(
    src,
    "            front_ = max((float(inc[u]) for u in bits(vh_)), default=-1e9)\n",
    """            front_ = max((float(inc[u]) for u in bits(vh_)), default=-1e9)
            lim_ = bisect.bisect_left(inc_sorted, front_ - STRAGGLE)
            if lim_ > 0 and (prefix[lim_] & U):
                return False                 # një domate e lartë mbeti shumë mbrapa frontit: nuk vizitohet më
""",
    "prerja e domateve të mbetura mbrapa")
with open("lazy_beam.py", "w", encoding="utf-8") as f:
    f.write(src)
print("OK: lazy_beam.py u përditësua (prerje për domate të mbetura mbrapa frontit).")