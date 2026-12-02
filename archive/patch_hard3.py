with open("lazy_beam.py", "r", encoding="utf-8") as f:
    src = f.read()


def replace_once(s, old, new, label):
    if s.count(old) != 1:
        print(f"STOP: blloku '{label}' nuk u gjet saktësisht një herë. Asgjë nuk u ndryshua.")
        raise SystemExit(1)
    return s.replace(old, new)


src = replace_once(
    src,
    "    allowed_starts = [s for s in range(N) if sweep_key[s] <= min(sweep_key) + START_TOL]\n",
    """    allowed_starts = [s for s in range(N) if sweep_key[s] <= min(sweep_key) + START_TOL]
    compmasks = [0] * len(small)
    for i in range(N):
        if sigbit[i]:
            compmasks[sigbit[i].bit_length() - 1] |= 1 << i
""",
    "maskat e grupeve të vogla")
src = replace_once(
    src,
    "    def feasible(U, c, left):\n        if DELTA > 0:\n",
    """    def feasible(U, c, left):
        # kufi i saktë për përjashtimet: çdo grup i ulët që nuk është i fundit kërkon hyrje dhe dalje
        k_small = 0
        for m_, cm_ in enumerate(compmasks):
            if (U & cm_) and sigbit[c] != (1 << m_):
                k_small += 1
        if k_small > 0:
            need_exc = 2 * k_small - 1 + (1 if sigbit[c] else 0)
        elif sigbit[c] and (U & highmask):
            need_exc = 1
        else:
            need_exc = 0
        if need_exc > left:
            return False
        if DELTA > 0:
""",
    "kufiri i përjashtimeve")
with open("lazy_beam.py", "w", encoding="utf-8") as f:
    f.write(src)
print("OK: lazy_beam.py u përditësua (kufi i saktë për përjashtimet e grupeve të ulëta).")