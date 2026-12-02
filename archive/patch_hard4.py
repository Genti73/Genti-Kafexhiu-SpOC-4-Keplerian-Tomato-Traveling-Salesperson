with open("lazy_beam.py", "r", encoding="utf-8") as f:
    src = f.read()


def replace_once(s, old, new, label):
    if s.count(old) != 1:
        print(f"STOP: blloku '{label}' nuk u gjet saktësisht një herë. Asgjë nuk u ndryshua.")
        raise SystemExit(1)
    return s.replace(old, new)


src = replace_once(
    src,
    "    compmasks = [0] * len(small)\n    for i in range(N):\n        if sigbit[i]:\n            compmasks[sigbit[i].bit_length() - 1] |= 1 << i\n",
    """    compmasks = [0] * len(small)
    for i in range(N):
        if sigbit[i]:
            compmasks[sigbit[i].bit_length() - 1] |= 1 << i
    compband = []
    for m_ in range(len(small)):
        incs_m = [float(inc[i]) for i in range(N) if (compmasks[m_] >> i) & 1]
        compband.append((min(incs_m), max(incs_m)))
""",
    "brezat e grupeve të vogla")
src = replace_once(
    src,
    "        if need_exc > left:\n            return False\n        if DELTA > 0:\n",
    """        if need_exc > left:
            return False
        if SWEEP == 1:
            # çdo grup i ulët i pavizituar (ose ai ku jemi) duhet të ketë ende një domate të lartë për hyrje/dalje
            vh_ = (full & ~U) & highmask
            front_ = max((float(inc[u]) for u in bits(vh_)), default=-1e9)
            for m_, cm_ in enumerate(compmasks):
                in_c = sigbit[c] == (1 << m_)
                if in_c:
                    if not (U & highmask):
                        continue
                elif not (U & cm_):
                    continue
                lo_b, hi_b = compband[m_]
                if (not in_c) and (not low[c]) and lo_b - CROSS_DINC <= inc[c] <= hi_b + CROSS_DINC:
                    continue
                l_ = bisect.bisect_left(inc_sorted, max(lo_b - CROSS_DINC, front_ - BACK))
                r_ = bisect.bisect_right(inc_sorted, hi_b + CROSS_DINC)
                if r_ <= l_ or not ((prefix[r_] & ~prefix[l_]) & U):
                    return False
        if DELTA > 0:
""",
    "kushti i hyrjes/daljes")
with open("lazy_beam.py", "w", encoding="utf-8") as f:
    f.write(src)
print("OK: lazy_beam.py u përditësua (kusht hyrjeje/daljeje për grupet e ulëta).")