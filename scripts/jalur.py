"""Learning paths (data/jalur/<id>.json): answer generators and validation. Format: specs/jalur-spec.md.

Every generated variant stores its parameters in `p`. GEN[name](p) recomputes the fields that must not drift
(kunci, opsi, salah, langkah keys, cek_ap, satuan); validate_jalur() compares them with the stored variant, so a
hand edit that changes a number without changing its key stops the build. Numbers are handled as Decimal from
strings with a decimal comma, so no float rounding enters a key.

Usage:  python scripts/jalur.py            # validate every path and print a summary
"""
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORMATS = ("isian", "bertahap", "bertahap-pg", "pilihan-ganda", "pilihan-ganda-kompleks", "benar-salah")
STEPPED = ("bertahap", "bertahap-pg")  # formats a unit's "bersama" card may use
STATUSES = ("pilot", "draf")  # draf: written, not yet tried with students; pilot: in a classroom trial
BLOCKS = ("p", "li", "tabel", "contoh", "jebakan")
WIDGETS = ("satuan", "mistar", "jangka-sorong", "mikrometer", "angka-penting", "hitung-ap", "geser-koma", "awalan", "dimensi",
           "panah", "jumlah-vektor", "rute", "acuan", "lintasan", "jejak", "grafik", "dua-benda", "konversi",
           "pangkat", "akar", "logaritma", "daerah", "barisan", "komposisi",
           "newton", "bidang-miring", "dua-balok", "hidrostatis", "hidrolik", "archimedes",
           "atom", "konfigurasi")
FIGURES = ("mistar", "jangka-sorong", "mikrometer", "vektor", "garis", "grafik", "daerah")
CHECKED = ("kunci", "opsi", "salah", "cek_ap", "satuan", "toleransi")
SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


# ---------- numbers ----------

def D(x):
    """Decimal from a number or a string with a decimal comma ("2,47", "−3")."""
    if isinstance(x, Decimal):
        return x
    return Decimal(str(x).replace("−", "-").replace(",", ".").replace(" ", ""))


def fmt(x, dp=None):
    """Indonesian decimal text: comma separator, no exponent, trailing zeros dropped unless dp is given."""
    x = D(x)
    if dp is not None:
        x = x.quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP)
        s = f"{x:f}"
    else:
        s = f"{x.normalize():f}" if x != 0 else "0"
        if "." in s:
            s = s.rstrip("0").rstrip(".")
    return s.replace("-", "−").replace(".", ",")


def fmt_keep(x):
    """Decimal text that keeps the trailing zeros of a rounded value (4.0 -> "4,0")."""
    return f"{D(x):f}".replace("-", "−").replace(".", ",")


def num(x):
    """A Decimal as a JSON number (int when whole)."""
    x = D(x)
    return int(x) if x == x.to_integral_value() else float(x)


def pow10(n):
    return "10" + str(n).translate(SUP)


def sci(m, e):
    """'m × 10ⁿ' text."""
    return f"{fmt(m)} × {pow10(e)}"


def normalize(x):
    """(mantissa, exponent) with 1 <= |mantissa| < 10."""
    x = D(x)
    if x == 0:
        return Decimal(0), 0
    e = x.copy_abs().adjusted()
    return (x.scaleb(-e)).normalize(), e


def sig_figs(text):
    """Significant figures of a written number ("0,00520" -> 3). Integers with trailing zeros are ambiguous and
    rejected, as are signs and exponents: write such numbers in scientific notation instead (specs/jalur-spec.md 5)."""
    s = text.replace("−", "").replace(" ", "")
    if not re.fullmatch(r"\d+(,\d+)?", s):
        raise ValueError(f"not a plain decimal number: {text!r}")
    if "," not in s and len(s.lstrip("0")) > 1 and s.endswith("0"):
        raise ValueError(f"trailing zeros of an integer are ambiguous: {text!r}")
    digits = s.replace(",", "").lstrip("0")
    return len(digits) if digits else 1


def decimals(text):
    s = str(text).replace(".", ",")
    return len(s.split(",")[1]) if "," in s else 0


def _check_tie(x, quantum):
    """Refuse a rounding whose dropped part is exactly half a unit: textbooks round such a 5 differently."""
    rem = (D(x).copy_abs() / quantum) % 1
    if rem == Decimal("0.5"):
        raise ValueError(f"rounding {x} at {quantum} drops exactly a 5; choose other numbers")


def round_sig(x, n, strict=True):
    x = D(x)
    if x == 0:
        return x
    quantum = Decimal(1).scaleb(x.copy_abs().adjusted() - n + 1)
    if strict:
        _check_tie(x, quantum)
    return x.quantize(quantum, rounding=ROUND_HALF_UP)


def round_dp(x, dp, strict=True):
    quantum = Decimal(1).scaleb(-dp)
    if strict:
        _check_tie(x, quantum)
    return D(x).quantize(quantum, rounding=ROUND_HALF_UP)


def written_sig(x):
    """Significant figures of a Decimal as written (its exponent keeps trailing zeros: 7.40 -> 3)."""
    t = D(x).as_tuple()
    digits = "".join(map(str, t.digits)).lstrip("0")
    return max(1, len(digits))


# ---------- generators ----------

def _salah(*pairs, avoid=()):
    """[{nilai, m}] for each (value, misconception), skipping values equal to the key or to an earlier entry."""
    out, seen = [], {D(a) for a in avoid}
    for value, m in pairs:
        v = D(value)
        if v not in seen:
            out.append({"nilai": num(v), "m": m})
            seen.add(v)
    return out


def _rotate(options, pos):
    """Options with the first (correct) one moved to index pos; returns (opsi, kunci, mapping old -> new)."""
    k = len(options)
    order = list(range(1, k))
    order.insert(pos, 0)
    return [options[i] for i in order], pos, {old: new for new, old in enumerate(order)}


def _choice(entries, pos):
    """entries: [(text, misconception or None)], correct first. -> {opsi, kunci, salah}."""
    texts = [t for t, _ in entries]
    if len(set(texts)) != len(texts):
        raise ValueError(f"duplicate options: {texts}")
    opsi, kunci, where = _rotate(texts, pos)
    salah = {str(where[i]): m for i, (_, m) in enumerate(entries) if i and m}
    return {"opsi": opsi, "kunci": kunci, "salah": dict(sorted(salah.items()))}


def g_konversi(p):
    """Unit conversion by a power of ten: p {nilai, kali} -> nilai × kali."""
    return {"kunci": num(D(p["nilai"]) * D(p["kali"]))}


def g_bulat(p):
    """Rounding: p {nilai, dp}."""
    return {"kunci": num(round_dp(p["nilai"], p["dp"]))}


def g_satuan_tak_baku(p):
    """n non-standard units of u cm, answered in metres: p {u, n}."""
    cm = D(p["u"]) * D(p["n"])
    m = cm / 100
    return {"kunci": num(m), "satuan": "m", "salah": _salah((cm, "M03"), (cm / 10, "M03"), avoid=[m])}


def g_satuan_tahap(p):
    cm = D(p["u"]) * D(p["n"])
    return {"langkah": [{"kunci": num(cm)}, {"kunci": num(cm / 100), "salah": _salah((cm, "M03"), avoid=[cm / 100])}]}


TOL_CM_RULER = 0.04     # ruler read to 0,1 cm: only the exact reading passes
TOL_CM_CALIPER = 0.004  # caliper read to 0,01 cm
TOL_MM_MICRO = 0.004    # micrometer read to 0,01 mm


def g_mistar(p):
    """Object from a mm to b mm on a ruler: its length, in mm or (p.satuan "cm") in cm."""
    a, b = D(p["a"]), D(p["b"])
    L = b - a
    if p.get("satuan") == "cm":
        pairs = [(L, "M06")] + ([(b / 10, "M05")] if a else [])
        return {"kunci": num(L / 10), "satuan": "cm", "toleransi": TOL_CM_RULER, "salah": _salah(*pairs, avoid=[L / 10])}
    pairs = [(L / 10, "M06")] + ([(b, "M05")] if a else [])
    return {"kunci": num(L), "satuan": "mm", "salah": _salah(*pairs, avoid=[L])}


def g_mistar_tahap(p):
    a, b = D(p["a"]), D(p["b"])
    if p.get("satuan") == "cm":
        t = TOL_CM_RULER
        return {"langkah": [{"kunci": num(a / 10), "toleransi": t}, {"kunci": num(b / 10), "toleransi": t},
                            {"kunci": num((b - a) / 10), "toleransi": t,
                             "salah": _salah((b / 10, "M05"), (b - a, "M06"), avoid=[(b - a) / 10])}]}
    return {"langkah": [{"kunci": num(a)}, {"kunci": num(b)},
                        {"kunci": num(b - a), "salah": _salah((b, "M05"), ((b - a) / 10, "M06"), avoid=[b - a])}]}


def g_titik_nol(p):
    """Scale shows z before loading (negative: below zero) and r when loaded: true value r − z."""
    z, r = D(p["z"]), D(p["r"])
    true = r - z
    return {"kunci": num(true), "satuan": "kg", "salah": _salah((r, "M08"), (r + z, "M09"), avoid=[true])}


def _js(p):
    return D(p["mm"]) + D(p["k"]) / 10


def g_jangka_sorong(p):
    """Vernier caliper: main scale mm (line before the vernier zero), vernier line k (10 divisions, 0,1 mm = 0,01 cm)."""
    mm, k = D(p["mm"]), D(p["k"])
    x = _js(p)
    wrong = [(mm + k, "M10"), (mm + k / 100, "M11"), (mm + 1 + k / 10, "M12")]
    if p.get("satuan", "mm") == "cm":
        return {"kunci": num(x / 10), "satuan": "cm", "toleransi": TOL_CM_CALIPER,
                "salah": _salah((x, "M06"), *[(v / 10, m) for v, m in wrong], avoid=[x / 10])}
    return {"kunci": num(x), "satuan": "mm", "salah": _salah(*wrong, avoid=[x])}


def g_jangka_sorong_tahap(p):
    """Steps of a caliper reading. In cm (p.satuan "cm"): the cm number, the small lines after it, the vernier line,
    the result. In mm: the main scale, the vernier line, the result."""
    mm, k = D(p["mm"]), D(p["k"])
    x = _js(p)
    if p.get("satuan") == "cm":
        cm, ticks = mm // 10, mm % 10
        return {"langkah": [{"kunci": num(cm)}, {"kunci": num(ticks), "salah": _salah((ticks + 1, "M12"), avoid=[ticks])},
                            {"kunci": num(k)},
                            {"kunci": num(x / 10), "toleransi": TOL_CM_CALIPER,
                             "salah": _salah(((mm + k) / 10, "M10"), ((mm + k / 100) / 10, "M11"), (x, "M06"), avoid=[x / 10])}]}
    return {"langkah": [{"kunci": num(mm), "salah": _salah((mm + 1, "M12"), avoid=[mm])}, {"kunci": num(k)},
                        {"kunci": num(x), "salah": _salah((mm + k, "M10"), (mm + k / 100, "M11"), avoid=[x])}]}


def _mk(p):
    s, t = D(p["s"]), D(p["t"])
    if s % Decimal("0.5") or not (0 < t < 50):
        raise ValueError(f"micrometer needs s in steps of 0,5 and 0 < t < 50: {p}")
    return s, t, s + t / 100


def g_mikrometer(p):
    """Micrometer: sleeve reading s (with the half-millimetre line), thimble division t (50 divisions, 0,01 mm)."""
    s, t, x = _mk(p)
    half = s - Decimal("0.5") if s % 1 else s + Decimal("0.5")
    return {"kunci": num(x), "satuan": "mm", "toleransi": TOL_MM_MICRO,
            "salah": _salah((half + t / 100, "M14"), (s + t / 10, "M15"), avoid=[x])}


def g_mikrometer_tahap(p):
    """Steps of a micrometer reading: the last millimetre line, the half-millimetre line (0 or 0,5), the thimble line,
    the result."""
    s, t, x = _mk(p)
    whole, half = s // 1, s % 1
    return {"langkah": [{"kunci": num(whole)},
                        {"kunci": num(half), "toleransi": 0.04, "salah": _salah((Decimal("0.5") - half, "M14"), avoid=[half])},
                        {"kunci": num(t)},
                        {"kunci": num(x), "toleransi": TOL_MM_MICRO,
                         "salah": _salah((s + t / 10, "M15"), (x - half + (Decimal("0.5") - half), "M14"), avoid=[x])}]}


def g_ap_hitung(p):
    """Count the significant figures of p.x."""
    x = p["x"]
    n = sig_figs(x)
    digits = x.replace(",", "")
    pairs = []
    if x.startswith("0"):
        pairs.append((len(digits), "M17"))
    if "," in x and x.endswith("0"):
        pairs.append((len(digits.lstrip("0").rstrip("0")) or 1, "M18"))
    return {"kunci": n, "satuan": "angka penting", "salah": _salah(*pairs, avoid=[n])}


def g_ap_hitung_tahap(p):
    """Two steps: how many leading zeros (not significant), then how many significant figures."""
    x = p["x"]
    digits = x.replace(",", "")
    lead = len(digits) - len(digits.lstrip("0"))
    n = sig_figs(x)
    return {"langkah": [{"kunci": lead}, {"kunci": n, "salah": _salah((len(digits), "M17"), avoid=[n])}]}


def g_ap_pilih(p):
    """Which written number has exactly p.n significant figures. A wrong option is keyed to M17 when counting its
    leading zeros would give n, and to M18 when dropping its trailing decimal zeros would give n."""
    counts = [sig_figs(x) for x in p["opsi"]]
    if counts.count(p["n"]) != 1:
        raise ValueError(f"exactly one option must have {p['n']} significant figures: {counts}")
    k = counts.index(p["n"])
    salah = {}
    for i, x in enumerate(p["opsi"]):
        d = x.replace(",", "")
        if i == k:
            continue
        if x.startswith("0") and len(d) == p["n"]:
            salah[str(i)] = "M17"
        elif "," in x and x.endswith("0") and len(d.lstrip("0").rstrip("0")) == p["n"]:
            salah[str(i)] = "M18"
    return {"opsi": list(p["opsi"]), "kunci": k, "salah": salah}


OPS = {"×": lambda a, b: a * b, ":": lambda a, b: a / b, "+": lambda a, b: a + b, "−": lambda a, b: a - b}


def _ap_kali(p):
    a, b = p["a"], p["b"]
    exact = OPS[p["op"]](D(a), D(b))
    n = min(sig_figs(a), sig_figs(b))
    return exact, n, round_sig(exact, n)


def g_ap_kali(p):
    """Multiplication or division written to the fewest significant figures."""
    exact, n, key = _ap_kali(p)
    out = {"kunci": num(key), "cek_ap": n}
    if p.get("pg"):
        most = max(sig_figs(p["a"]), sig_figs(p["b"]))
        wrong = [(round_sig(exact, most, False), "M21"), (round_sig(exact, most + 1, False), "M19"),
                 (exact.normalize(), "M19")]
        if n > 1:
            wrong.append((round_sig(exact, n - 1, False), "M32"))
        entries = [(fmt_keep(key) + p.get("satuan_teks", ""), None)]
        for v, m in wrong:
            text = fmt_keep(v) + p.get("satuan_teks", "")
            whole_zero = v == v.to_integral_value() and fmt(v).endswith("0")  # ambiguous count: leave it out
            if text not in [t for t, _ in entries] and not whole_zero:
                entries.append((text, m))
        return _choice(entries, p["pg"]["posisi"])
    out["salah"] = _salah((exact, "M19"), (round_sig(exact, max(sig_figs(a) for a in (p["a"], p["b"])), False), "M21"),
                          avoid=[key])
    return out


def g_ap_kali_tahap(p):
    exact, n, key = _ap_kali(p)
    return {"langkah": [{"kunci": sig_figs(p["a"])}, {"kunci": sig_figs(p["b"])},
                        {"kunci": num(key), "salah": _salah((exact, "M19"), avoid=[key])}]}


def g_ap_tambah(p):
    """Addition or subtraction written to the fewest decimal places."""
    exact = OPS[p["op"]](D(p["a"]), D(p["b"]))
    dp = min(decimals(p["a"]), decimals(p["b"]))
    key = round_dp(exact, dp)
    by_sig = round_sig(exact, min(sig_figs(p["a"]), sig_figs(p["b"])), False)
    return {"kunci": num(key), "cek_ap": written_sig(key),
            "salah": _salah((exact, "M19"), (by_sig, "M20"), avoid=[key])}


def g_notasi(p):
    """Write p.x as a × 10ⁿ: two steps, a and n."""
    m, e = normalize(p["x"])
    if e == 0:
        raise ValueError("choose a number that needs a power of ten")
    return {"langkah": [{"kunci": num(m), "salah": _salah((m * 10, "M24"), (m / 10, "M24"), avoid=[m])},
                        {"kunci": e, "salah": _salah((-e, "M22"), (e + 1, "M23"), (e - 1, "M23"), avoid=[e])}]}


def g_notasi_tahap(p):
    """Three steps: how many places the comma moves, the mantissa a, the exponent n."""
    m, e = normalize(p["x"])
    if e == 0:
        raise ValueError("choose a number that needs a power of ten")
    return {"langkah": [{"kunci": abs(e)}, {"kunci": num(m), "salah": _salah((m * 10, "M24"), (m / 10, "M24"), avoid=[m])},
                        {"kunci": e, "salah": _salah((-e, "M22"), (e + 1, "M23"), (e - 1, "M23"), avoid=[e])}]}


def _sci_parts(p):
    (m1, e1), (m2, e2) = p["a"], p["b"]
    m1, m2 = D(m1), D(m2)
    if p["op"] == "×":
        raw_m, raw_e, bad_e = m1 * m2, e1 + e2, e1 * e2
    else:
        raw_m, raw_e, bad_e = m1 / m2, e1 - e2, e1 + e2
    m, shift = normalize(raw_m)
    return raw_m, raw_e, bad_e, m, raw_e + shift


def g_notasi_kali(p):
    """(m1 × 10^e1) op (m2 × 10^e2) in standard form, as a choice: correct, not normalized or exponent off by the
    normalising shift, exponent rule broken."""
    raw_m, raw_e, bad_e, m, e = _sci_parts(p)
    entries = [(sci(m, e), None)]
    if raw_m != m:
        entries.append((sci(raw_m, raw_e), "M24"))
        entries.append((sci(m, raw_e), "M23"))
    else:
        entries.append((sci(m, e + 1), "M23"))
        entries.append((sci(m, -e) if e else sci(m, e - 1), "M22"))
    entries.append((sci(m, bad_e + (e - raw_e)), "M25"))
    return _choice(entries, p["posisi"])


def g_notasi_kali_tahap(p):
    (m1, e1), (m2, e2) = p["a"], p["b"]
    raw_m, raw_e, bad_e, m, e = _sci_parts(p)
    return {"langkah": [{"kunci": num(raw_m)}, {"kunci": raw_e, "salah": _salah((bad_e, "M25"), avoid=[raw_e])},
                        {"kunci": e, "salah": _salah((raw_e, "M24"), avoid=[e])}]}


PREFIX = {"G": 9, "M": 6, "k": 3, "c": -2, "m": -3, "μ": -6, "n": -9, "p": -12}
NEIGHBOUR = {"G": "M", "M": "k", "k": "M", "c": "m", "m": "μ", "μ": "m", "n": "μ", "p": "n"}


def g_awalan(p):
    """p.nilai with prefix p.awalan, in base units, standard form, as a choice."""
    v, a, u = D(p["nilai"]), p["awalan"], p["satuan"]
    m, e = normalize(v * Decimal(10) ** PREFIX[a])
    m2, e2 = normalize(v * Decimal(10) ** PREFIX[NEIGHBOUR[a]])
    entries = [(f"{sci(m, e)} {u}", None), (f"{sci(m2, e2)} {u}", "M26")]
    if v != m:
        entries.append((f"{sci(v, PREFIX[a])} {u}", "M24"))
    entries.append((f"{sci(m, -e)} {u}", "M22"))
    return _choice(entries, p["posisi"])


def _solve_dims(target, factors):
    """Exponents x, y with factor1^x · factor2^y having the dimensions of target (dicts {dim: power})."""
    dims = sorted(set(target) | set(factors[0]) | set(factors[1]))
    rows = [(Fraction(factors[0].get(d, 0)), Fraction(factors[1].get(d, 0)), Fraction(target.get(d, 0))) for d in dims]
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            (a, b, c), (d, e, f) = rows[i], rows[j]
            det = a * e - b * d
            if det:
                x, y = (c * e - b * f) / det, (a * f - c * d) / det
                if all(r[0] * x + r[1] * y == r[2] for r in rows):
                    return x, y
                raise ValueError(f"no consistent exponents for {target} from {factors}")
    raise ValueError("dimensions do not determine the exponents")


def g_dimensi_pangkat(p):
    """Exponent p.tanya (0 = x, 1 = y) in target = k · f1ˣ · f2ʸ."""
    xy = _solve_dims(p["target"], p["faktor"])
    return {"kunci": num(Decimal(xy[p["tanya"]].numerator) / Decimal(xy[p["tanya"]].denominator)), "satuan": "(pangkat)"}


def g_tka_pipa(p):
    """Inner diameter of a pipe from a caliper reading of the outer diameter and a micrometer reading of the wall:
    which rods fit (strictly smaller)."""
    outer = _js(p["luar"])
    s, t, wall = _mk(p["tebal"])
    inner = outer - 2 * wall
    half = s - Decimal("0.5") if s % 1 else s + Decimal("0.5")
    wrong_half = outer - 2 * (half + t / 100)
    once = outer - wall
    values = [inner - Decimal("0.5"), inner - Decimal("0.1"), inner + Decimal("0.2"), wrong_half, once]
    if len(set(values)) != 5 or wrong_half < inner + Decimal("0.2") or once < wrong_half:
        raise ValueError(f"pipe numbers give overlapping options: {values}")
    order = sorted(range(5), key=lambda i: values[i])
    opsi = [fmt(values[i], 2) + " mm" for i in order]
    kunci = [n for n, i in enumerate(order) if values[i] < inner]
    names = {3: "M14", 4: "M31"}
    salah = {str(n): names[i] for n, i in enumerate(order) if i in names}
    return {"opsi": opsi, "kunci": kunci, "salah": salah}


def g_tka_kedalaman(p):
    """Depth read with the caliper's depth rod; a bolt of length p.baut (mm) is pushed in: how much sticks out.
    Options in mm, or in cm when p.satuan is "cm"."""
    depth, bolt = _js(p), D(p["baut"])
    mm, k = D(p["mm"]), D(p["k"])
    out = bolt - depth
    if out <= 0:
        raise ValueError("the bolt must stick out")
    cm = p.get("satuan") == "cm"
    show = (lambda v, dp: fmt(v / 10, dp + 1) + " cm") if cm else (lambda v, dp: fmt(v, dp) + " mm")
    entries = [(show(out, 1), None)]
    misread = mm + k
    entries.append(("Baut tidak menonjol" if misread >= bolt else show(bolt - misread, 1), "M10"))
    entries.append((show(bolt - (mm + 1 + k / 10), 1), "M12"))
    entries.append((show(bolt - (mm + k / 100), 2), "M11"))
    return _choice(entries, p["posisi"])


GEN = {
    "konversi": g_konversi, "bulat": g_bulat,
    "satuan-tak-baku": g_satuan_tak_baku, "satuan-tahap": g_satuan_tahap,
    "mistar": g_mistar, "mistar-tahap": g_mistar_tahap, "titik-nol": g_titik_nol,
    "jangka-sorong": g_jangka_sorong, "jangka-sorong-tahap": g_jangka_sorong_tahap,
    "mikrometer": g_mikrometer, "mikrometer-tahap": g_mikrometer_tahap,
    "ap-hitung": g_ap_hitung, "ap-hitung-tahap": g_ap_hitung_tahap, "ap-pilih": g_ap_pilih, "ap-kali": g_ap_kali, "ap-kali-tahap": g_ap_kali_tahap, "ap-tambah": g_ap_tambah,
    "notasi": g_notasi, "notasi-tahap": g_notasi_tahap, "notasi-kali": g_notasi_kali, "notasi-kali-tahap": g_notasi_kali_tahap, "awalan": g_awalan,
    "dimensi-pangkat": g_dimensi_pangkat, "tka-pipa": g_tka_pipa, "tka-kedalaman": g_tka_kedalaman,
}


# ---------- vectors (data/jalur/vektor.json) ----------
# Convention: i points east (+x), j points north (+y). Grid figures use whole squares; p.kotak is the length of one
# square in p.satuan (default 1), so components in real units are grid components × kotak.

TOL_VEK = 0.01  # magnitudes and quotients are given exactly or to two decimals


def vfmt(x, y, unit=""):
    """Vector text '8i − 6j m/s' with unit coefficients written as i and −i, zero components left out."""
    def term(c, sym, first):
        c = D(c)
        if c == 0:
            return ""
        sign = "−" if c < 0 else ("" if first else "+")
        mag = "" if abs(c) == 1 else fmt(abs(c))
        return (sign + mag + sym) if first else f" {sign} {mag}{sym}"
    s = term(x, "i", True)
    s += term(y, "j", s == "")
    s = s.strip() or "0"
    return s + (" " + unit if unit else "")


def _mag(x, y):
    """(magnitude, exact): the exact root when x² + y² has one within two decimals (5, 12,5), else rounded to two decimals."""
    s = D(x) ** 2 + D(y) ** 2
    r = s.sqrt()
    q = r.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if q * q == s:
        return (q.to_integral_value() if q == q.to_integral_value() else q.normalize()), True
    return q, False


def _quot(a, b):
    """a / b, exact when it terminates within two decimals, else rounded to two decimals."""
    q = D(a) / D(b)
    r = q.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return (q.normalize() if q == r else r)


def _resultant(p):
    """Net grid displacement of p: from p.dari to p.ke, the sum of p.legs, or p.a ± p.b."""
    if "legs" in p:
        return sum(D(l[0]) for l in p["legs"]), sum(D(l[1]) for l in p["legs"])
    if "a" in p:
        s = 1 if p.get("op", "+") == "+" else -1
        return D(p["a"][0]) + s * D(p["b"][0]), D(p["a"][1]) + s * D(p["b"][1])
    return D(p["ke"][0]) - D(p["dari"][0]), D(p["ke"][1]) - D(p["dari"][1])


def g_operasi(p):
    """Plain arithmetic: p {a, b, op}; a division is rounded to two decimals when it does not terminate."""
    v = OPS[p["op"]](D(p["a"]), D(p["b"]))
    return {"kunci": num(_quot(v, 1) if p["op"] == ":" else v)}


def g_titik(p):
    """Coordinates of a point read from a grid, as a choice: correct, x and y swapped, a sign dropped."""
    x, y = int(p["x"]), int(p["y"])
    pt = lambda a, b: f"({fmt(a)}, {fmt(b)})"
    entries = [(pt(x, y), None), (pt(y, x), "M04"), (pt(-x, y) if x else pt(x, -y), "M03"), (pt(-x, -y), "M03")]
    seen, uniq = set(), []
    for t, m in entries:
        if t not in seen:
            uniq.append((t, m))
            seen.add(t)
    return _choice(uniq, p["posisi"])


def g_vek_komponen(p):
    """Steps: the i component, the j component (and with p.besar the magnitude), in real units."""
    k = D(p.get("kotak", 1))
    gx, gy = _resultant(p)
    x, y = gx * k, gy * k
    sx = [(-x, "M03"), (y, "M04")]
    sy = [(-y, "M03"), (x, "M04")]
    if "legs" in p:
        sx.append((sum(abs(D(l[0])) for l in p["legs"]) * k, "M09"))
        sy.append((sum(abs(D(l[1])) for l in p["legs"]) * k, "M09"))
    steps = [{"kunci": num(x), "salah": _salah(*sx, avoid=[x])}, {"kunci": num(y), "salah": _salah(*sy, avoid=[y])}]
    if p.get("besar"):
        m, _ = _mag(x, y)
        steps.append({"kunci": num(m), "toleransi": TOL_VEK, "salah": _salah((abs(x) + abs(y), "M05"), (x * x + y * y, "M06"), avoid=[m])})
    return {"langkah": steps}


def g_vek_besar(p):
    """Magnitude of a vector given by components p.x, p.y (or a figure's dari/ke/legs)."""
    if "x" in p:
        x, y = D(p["x"]), D(p["y"])
    else:
        k = D(p.get("kotak", 1))
        gx, gy = _resultant(p)
        x, y = gx * k, gy * k
    m, _ = _mag(x, y)
    return {"kunci": num(m), "toleransi": TOL_VEK, "salah": _salah((abs(x) + abs(y), "M05"), (x * x + y * y, "M06"), avoid=[m])}


def g_vek_besar_tahap(p):
    x, y = D(p["x"]), D(p["y"])
    m, _ = _mag(x, y)
    return {"langkah": [{"kunci": num(x * x)}, {"kunci": num(y * y)},
                        {"kunci": num(m), "toleransi": TOL_VEK, "salah": _salah((abs(x) + abs(y), "M05"), (x * x + y * y, "M06"), avoid=[m])}]}


ARAH = {(1, 0): "ke timur", (-1, 0): "ke barat", (0, 1): "ke utara", (0, -1): "ke selatan",
        (1, 1): "antara timur dan utara", (1, -1): "antara timur dan selatan",
        (-1, -1): "antara barat dan selatan", (-1, 1): "antara barat dan utara"}


def _sgn(v):
    v = D(v)
    return (v > 0) - (v < 0)


def g_vek_arah(p):
    """Direction of x·i + y·j in words, as a choice: correct, opposite (signs flipped), x and y swapped, one sign flipped."""
    x, y = D(p["x"]), D(p["y"])
    if x == 0 and y == 0:
        raise ValueError("the zero vector has no direction")
    key = (_sgn(x), _sgn(y))
    cands = [(ARAH[key], None), (ARAH[(-key[0], -key[1])], "M03")]
    swapped = (key[1], key[0])
    if ARAH[swapped] not in [c for c, _ in cands]:
        cands.append((ARAH[swapped], "M04"))
    for alt in [(key[0], -key[1]), (-key[0], key[1]), (1, 1), (-1, -1), (1, -1), (-1, 1)]:
        if len(cands) == 4:
            break
        if alt != (0, 0) and ARAH[alt] not in [c for c, _ in cands]:
            cands.append((ARAH[alt], "M03" if alt in [(key[0], -key[1]), (-key[0], key[1])] else None))
    return _choice(cands, p["posisi"])


def g_vek_sama(p):
    """Which labelled arrow equals arrow p.tanya: options are the other labels in order. A wrong arrow with the same
    length but another direction, or the same direction but another length, is keyed to M02."""
    arrows = {a["label"]: (D(a["ke"][0]) - D(a["dari"][0]), D(a["ke"][1]) - D(a["dari"][1])) for a in p["panah"]}
    target = arrows[p["tanya"]]
    labels = [a["label"] for a in p["panah"] if a["label"] != p["tanya"]]
    equal = [l for l in labels if arrows[l] == target]
    if len(equal) != 1:
        raise ValueError(f"exactly one arrow must equal {p['tanya']}: {equal}")
    tm, _ = _mag(*target)
    salah = {}
    for i, l in enumerate(labels):
        if l == equal[0]:
            continue
        m, _ = _mag(*arrows[l])
        same_dir = (_sgn(arrows[l][0]), _sgn(arrows[l][1])) == (_sgn(target[0]), _sgn(target[1]))
        if m == tm or same_dir:
            salah[str(i)] = "M02"
    return {"opsi": [f"Panah {l}" for l in labels], "kunci": labels.index(equal[0]), "salah": salah}


def g_vek_jumlah(p):
    """Steps of A ± B: the i component, the j component, and with p.besar the magnitude."""
    (ax, ay), (bx, by) = [D(v) for v in p["a"]], [D(v) for v in p["b"]]
    plus = p.get("op", "+") == "+"
    x, y = (ax + bx, ay + by) if plus else (ax - bx, ay - by)
    wx = [(ax - bx, "M03")] if plus else [(bx - ax, "M08"), (ax + bx, "M03")]
    wy = [(ay - by, "M03")] if plus else [(by - ay, "M08"), (ay + by, "M03")]
    steps = [{"kunci": num(x), "salah": _salah(*wx, avoid=[x])}, {"kunci": num(y), "salah": _salah(*wy, avoid=[y])}]
    if p.get("besar"):
        m, _ = _mag(x, y)
        ma, _ = _mag(ax, ay)
        mb, _ = _mag(bx, by)
        steps.append({"kunci": num(m), "toleransi": TOL_VEK,
                      "salah": _salah((ma + mb, "M07"), (abs(x) + abs(y), "M05"), (x * x + y * y, "M06"), avoid=[m])})
    return {"langkah": steps}


def g_vek_pilih(p):
    """A ± B in i, j form as a choice: correct, the other operation or B − A, components crossed, magnitudes added."""
    (ax, ay), (bx, by) = [D(v) for v in p["a"]], [D(v) for v in p["b"]]
    plus = p.get("op", "+") == "+"
    x, y = (ax + bx, ay + by) if plus else (ax - bx, ay - by)
    u = p.get("satuan", "")
    entries = [(vfmt(x, y, u), None)]
    if plus:
        entries.append((vfmt(ax - bx, ay - by, u), "M08"))
    else:
        entries.append((vfmt(bx - ax, by - ay, u), "M08"))
        entries.append((vfmt(ax + bx, ay + by, u), "M08"))
    entries.append((vfmt(ax + (by if plus else -by), ay + (bx if plus else -bx), u), "M04"))
    seen, uniq = set(), []
    for t, m in entries:
        if t not in seen and len(uniq) < 4:
            uniq.append((t, m))
            seen.add(t)
    return _choice(uniq, p["posisi"])


def _rute(p):
    k = D(p.get("kotak", 1))
    legs = [(D(a) * k, D(b) * k) for a, b in p["legs"]]
    lengths = [_mag(a, b) for a, b in legs]
    if not all(exact for _, exact in lengths):
        raise ValueError("route legs must have exact lengths")
    dist = sum(m for m, _ in lengths)
    x, y = sum(a for a, _ in legs), sum(b for _, b in legs)
    disp, _ = _mag(x, y)
    return dist, x, y, disp, D(p["t"])


def g_vek_rute(p):
    """Steps of a route: distance, displacement magnitude, average speed, average velocity magnitude."""
    dist, x, y, disp, t = _rute(p)
    speed, vel = _quot(dist, t), _quot(disp, t)
    return {"langkah": [{"kunci": num(dist), "salah": _salah((disp, "M09"), avoid=[dist])},
                        {"kunci": num(disp), "toleransi": TOL_VEK, "salah": _salah((dist, "M09"), (abs(x) + abs(y), "M05"), avoid=[disp])},
                        {"kunci": num(speed), "toleransi": TOL_VEK, "salah": _salah((_quot(disp, t), "M10"), avoid=[speed])},
                        {"kunci": num(vel), "toleransi": TOL_VEK, "salah": _salah((_quot(dist, t), "M10"), (disp, "M14"), avoid=[vel])}]}


def g_vek_kecepatan(p):
    """Steps of average velocity from a displacement p.dx, p.dy in time p.t: v_x, v_y, |v|."""
    x, y, t = D(p["dx"]), D(p["dy"]), D(p["t"])
    vx, vy = _quot(x, t), _quot(y, t)
    m, _ = _mag(vx, vy)
    return {"langkah": [{"kunci": num(vx), "toleransi": TOL_VEK, "salah": _salah((x, "M14"), (-vx, "M03"), avoid=[vx])},
                        {"kunci": num(vy), "toleransi": TOL_VEK, "salah": _salah((y, "M14"), (-vy, "M03"), avoid=[vy])},
                        {"kunci": num(m), "toleransi": TOL_VEK, "salah": _salah((abs(vx) + abs(vy), "M05"), avoid=[m])}]}


def g_tka_drone(p):
    """A drone must fly straight from p.dari to p.ke (grid, p.kotak m per square) in p.t s: which velocity to set."""
    k, t = D(p["kotak"]), D(p["t"])
    gx, gy = _resultant(p)
    x, y = gx * k, gy * k
    vx, vy = _quot(x, t), _quot(y, t)
    m, _ = _mag(vx, vy)
    entries = [(vfmt(vx, vy, "m/s"), None), (vfmt(vy, vx, "m/s"), "M04"), (vfmt(-vx, -vy, "m/s"), "M03"),
               (fmt(m) + " m/s ke timur", "M12"), (vfmt(x, y, "m/s"), "M14")]
    return _choice(entries, p["posisi"])


def g_tka_dua_rute(p):
    """Two routes from the same start: truth of each claim in p.klaim (kinds below), for a Tepat / Tidak Tepat item."""
    def info(legs, t):
        return _rute({"legs": legs, "kotak": p["kotak"], "t": t})
    d1, x1, y1, r1, t1 = info(p["rute1"], p["t1"])
    d2, x2, y2, r2, t2 = info(p["rute2"], p["t2"])
    out = []
    for c in p["klaim"]:
        kind = c["jenis"]
        if kind == "perpindahan-sama":
            out.append((x1, y1) == (x2, y2))
        elif kind == "selisih-jarak":
            out.append(d2 - d1 == D(c["nilai"]))
        elif kind == "kelajuan-sama":
            out.append(d1 / t1 == d2 / t2)
        elif kind == "kecepatan-sama":
            out.append((x1 / t1, y1 / t1) == (x2 / t2, y2 / t2))
        elif kind == "waktu-agar-kecepatan-sama":
            out.append((x2 / D(c["nilai"]), y2 / D(c["nilai"])) == (x1 / t1, y1 / t1))
        else:
            raise ValueError(f"unknown claim {kind}")
    return {"kunci": out}


def g_tka_kurir(p):
    """Magnitude of average velocity in km/jam for legs in km and a time in minutes, as a choice."""
    dist, x, y, disp, t = _rute({"legs": p["legs"], "t": p["menit"]})
    hours = D(p["menit"]) / 60
    key = _quot(disp, hours)
    entries = [(fmt(key) + " km/jam", None), (fmt(_quot(dist, hours)) + " km/jam", "M10"),
               (fmt(_quot(disp, t)) + " km/jam", "M11"), (fmt(disp * t) + " km/jam", "M14")]
    return _choice(entries, p["posisi"])


GEN.update({
    "operasi": g_operasi, "titik": g_titik, "vek-komponen": g_vek_komponen, "vek-besar": g_vek_besar,
    "vek-besar-tahap": g_vek_besar_tahap, "vek-arah": g_vek_arah, "vek-sama": g_vek_sama, "vek-jumlah": g_vek_jumlah,
    "vek-pilih": g_vek_pilih, "vek-rute": g_vek_rute, "vek-kecepatan": g_vek_kecepatan,
    "tka-drone": g_tka_drone, "tka-dua-rute": g_tka_dua_rute, "tka-kurir": g_tka_kurir,
})



# ---------- gerak lurus (data/jalur/gerak.json) ----------
# Convention: positive = east (right). Positions in m (or km), times in s (or as stated), velocities with a sign.
# Graph items carry p.titik = [[t, y], ...]: a piecewise linear x-t or v-t graph; segment k joins points k and k+1
# and is called Ruas A, B, C, ... on the figure.

TOL_GR = 0.01
RUAS = "ABCDEFGH"


def _legs(p):
    return [D(l) for l in p["legs"]]


def g_gr_posisi(p):
    """Position of the point labelled p.benda measured from the reference p.acuan (a coordinate) on a line marked with
    p.titik [{di, label}] (the same keys as the 'garis' figure)."""
    t = {q["label"]: D(q["di"]) for q in p["titik"]}
    x = t[p["benda"]] - D(p["acuan"])
    return {"kunci": num(x), "salah": _salah((-x, "M02"), (t[p["benda"]], "M03"), avoid=[x])}


def _lintasan(p):
    legs, x0 = _legs(p), D(p.get("mulai", 0))
    dist, dx = sum(abs(l) for l in legs), sum(legs)
    return legs, x0, x0 + dx, dist, dx


def g_gr_lintasan_tahap(p):
    """Steps of a trip on a line from p.mulai with signed legs p.legs: final position, distance, displacement."""
    legs, x0, x1, dist, dx = _lintasan(p)
    return {"langkah": [
        {"kunci": num(x1), "salah": _salah((x0 + dist, "M05"), avoid=[x1])},
        {"kunci": num(dist), "salah": _salah((abs(dx), "M04"), (dx, "M05"), avoid=[dist])},
        {"kunci": num(dx), "salah": _salah((dist, "M04"), (abs(dx), "M05"), (x0 - x1, "M06"), avoid=[dx])}]}


def g_gr_lintasan(p):
    """Distance or displacement (p.tanya) of a trip on a line."""
    legs, x0, x1, dist, dx = _lintasan(p)
    if p["tanya"] == "jarak":
        return {"kunci": num(dist), "salah": _salah((abs(dx), "M04"), (dx, "M05"), avoid=[dist])}
    return {"kunci": num(dx), "salah": _salah((dist, "M04"), (abs(dx), "M05"), (x0 - x1, "M06"), (x1, "M03") if x0 else (dist, "M04"), avoid=[dx])}


def g_gr_dx(p):
    """Displacement from position p.awal to p.akhir."""
    a, b = D(p["awal"]), D(p["akhir"])
    dx = b - a
    return {"kunci": num(dx), "salah": _salah((a - b, "M06"), (abs(dx), "M05"), (b, "M03"), avoid=[dx])}


def g_gr_laju_tahap(p):
    """Steps of a trip with signed legs p.legs in time p.t: distance, displacement, average speed, average velocity."""
    legs, x0, x1, dist, dx = _lintasan(p)
    t = D(p["t"])
    sp, v = _quot(dist, t), _quot(dx, t)
    return {"langkah": [
        {"kunci": num(dist), "salah": _salah((abs(dx), "M04"), avoid=[dist])},
        {"kunci": num(dx), "salah": _salah((dist, "M04"), (abs(dx), "M05"), avoid=[dx])},
        {"kunci": num(sp), "toleransi": TOL_GR, "salah": _salah((_quot(abs(dx), t), "M07"), (dist * t, "M08"), avoid=[sp])},
        {"kunci": num(v), "toleransi": TOL_GR, "salah": _salah((sp, "M07"), (dx, "M08"), (abs(v), "M05"), avoid=[v])}]}


def g_gr_laju(p):
    """Average speed or average velocity (p.tanya) of a trip with signed legs in time p.t."""
    legs, x0, x1, dist, dx = _lintasan(p)
    t = D(p["t"])
    sp, v = _quot(dist, t), _quot(dx, t)
    if p["tanya"] == "kelajuan":
        return {"kunci": num(sp), "toleransi": TOL_GR, "salah": _salah((_quot(abs(dx), t), "M07"), (dist, "M08"), avoid=[sp])}
    return {"kunci": num(v), "toleransi": TOL_GR, "salah": _salah((sp, "M07"), (abs(v), "M05"), (dx, "M08"), avoid=[v])}


def g_gr_kmjam(p):
    """Speed conversion: p {v, ke}; ke 'ms' turns km/jam into m/s (÷ 3,6), ke 'kmjam' turns m/s into km/jam (× 3,6)."""
    v = D(p["v"])
    key, wrong = (_quot(v, D("3.6")), v * D("3.6")) if p["ke"] == "ms" else (v * D("3.6"), _quot(v, D("3.6")))
    return {"kunci": num(key), "toleransi": TOL_GR, "salah": _salah((wrong, "M09"), avoid=[key])}


def g_gr_jarak_menit(p):
    """Distance in km covered at p.v km/jam for p.menit minutes."""
    v, m = D(p["v"]), D(p["menit"])
    key = _quot(v * m, 60)
    return {"kunci": num(key), "toleransi": TOL_GR, "salah": _salah((v * m, "M20"), (_quot(v, m), "M08"), avoid=[key])}


def g_gr_kmjam_tahap(p):
    """Steps of km/jam to m/s from the definition: p.v km in metres, 1 jam in seconds, then m/s."""
    v = D(p["v"])
    ms = _quot(v, D("3.6"))
    return {"langkah": [{"kunci": num(v * 1000), "salah": _salah((v, "M09"), (v * 100, "M09"), avoid=[v * 1000])},
                        {"kunci": 3600, "salah": _salah((60, "M28"), avoid=[3600])},
                        {"kunci": num(ms), "toleransi": TOL_GR, "salah": _salah((v * D("3.6"), "M09"), avoid=[ms])}]}


def _ms(value, unit):
    v = D(value)
    return v / D("3.6") if unit == "km/jam" else v


def g_gr_banding(p):
    """Which of two speeds in different units is faster: p {a: [value, unit], b: [value, unit], nama: [A, B], posisi}.
    The option a student gets by comparing the bare numbers is keyed to M27 when it differs from the answer."""
    (va, ua), (vb, ub) = p["a"], p["b"]
    na, nb = p["nama"]
    sa, sb = _ms(va, ua), _ms(vb, ub)
    texts = [f"{na} lebih cepat", f"{nb} lebih cepat", "Keduanya sama cepat"]
    key = 0 if sa > sb else 1 if sb > sa else 2
    raw = 0 if D(va) > D(vb) else 1 if D(vb) > D(va) else 2
    entries = [(texts[key], None)] + [(texts[k], "M27" if k == raw else None) for k in range(3) if k != key]
    entries.append(("Tidak bisa dibandingkan karena satuannya berbeda", "M27"))
    return _choice(entries, p["posisi"])


def g_gr_jarak_ms(p):
    """Distance in m covered in p.t seconds at p.v km/jam: convert to m/s first."""
    v, t = D(p["v"]), D(p["t"])
    s = _quot(v * t, D("3.6"))
    return {"kunci": num(s), "toleransi": TOL_GR, "salah": _salah((v * t, "M09"), (v * D("3.6") * t, "M09"), avoid=[s])}


JENIS = ("bertambah cepat (dipercepat)", "bertambah lambat (diperlambat)", "kecepatan tetap")


def g_gr_jenis(p):
    """Speeding up, slowing down or constant velocity from the signs of p.v0 and p.a, as a choice."""
    v0, a = D(p["v0"]), D(p["a"])
    if v0 == 0:
        raise ValueError("v0 must not be zero")
    key = 2 if a == 0 else (0 if v0 * a > 0 else 1)
    entries = [(JENIS[key], None)]
    for k in range(3):
        if k != key:  # speeding up and slowing down swapped: the sign of a read as the effect; a = 0 confused with v
            entries.append((JENIS[k], "M10" if key != 2 and k != 2 else "M11"))
    return _choice(entries, p["posisi"])


def g_gr_tabel_a(p):
    """Acceleration from a velocity table p.v at equal steps p.dt (default 1 s)."""
    v, dt = [D(x) for x in p["v"]], D(p.get("dt", 1))
    steps = {v[k + 1] - v[k] for k in range(len(v) - 1)}
    if len(steps) != 1:
        raise ValueError("velocity must change by the same amount each step")
    a = _quot(steps.pop(), dt)
    T = dt * (len(v) - 1)
    return {"kunci": num(a), "toleransi": TOL_GR, "salah": _salah((_quot(v[-1], T), "M13"), (abs(a), "M05"), (v[-1] - v[0], "M08"), avoid=[a])}


def _v_ms(p, key):
    v = D(p[key])
    return _quot(v, D("3.6")) if p.get("kmjam") else v


def g_gr_a(p):
    """Acceleration a = (v1 − v0) / t; with p.kmjam the velocities are in km/jam and are converted first."""
    v0, v1, t = _v_ms(p, "v0"), _v_ms(p, "v1"), D(p["t"])
    a = _quot(v1 - v0, t)
    wrong = [(_quot(v0 - v1, t), "M12"), (_quot(v1, t), "M13"), (v1 - v0, "M08")]
    if p.get("kmjam"):
        wrong.append((_quot(D(p["v1"]) - D(p["v0"]), t), "M09"))
    return {"kunci": num(a), "toleransi": TOL_GR, "salah": _salah(*wrong, avoid=[a])}


def g_gr_a_tahap(p):
    """Steps: Δv, then a = Δv / t."""
    v0, v1, t = D(p["v0"]), D(p["v1"]), D(p["t"])
    dv, a = v1 - v0, _quot(v1 - v0, t)
    return {"langkah": [{"kunci": num(dv), "salah": _salah((v0 - v1, "M12"), (v1, "M13"), avoid=[dv])},
                        {"kunci": num(a), "toleransi": TOL_GR, "salah": _salah((_quot(v0 - v1, t), "M12"), (_quot(v1, t), "M13"), (dv, "M08"), avoid=[a])}]}


def g_gr_v1(p):
    """Final velocity v = v0 + a·t (signs carried)."""
    v0, a, t = D(p["v0"]), D(p["a"]), D(p["t"])
    v = v0 + a * t
    return {"kunci": num(v), "salah": _salah((v0 - a * t, "M05"), (a * t, "M13"), (v0 + a, "M08"), avoid=[v])}


def _pts(p, key="titik"):
    return [(D(t), D(y)) for t, y in p[key]]


def _seg(pts, k):
    (t0, y0), (t1, y1) = pts[k], pts[k + 1]
    return t0, y0, t1, y1


def _ruas_text(pts, k):
    t0, _, t1, _ = _seg(pts, k)
    return f"Ruas {RUAS[k]} (t = {fmt(t0)} s sampai {fmt(t1)} s)"


def _at(pts, t):
    t = D(t)
    for k in range(len(pts) - 1):
        t0, y0, t1, y1 = _seg(pts, k)
        if t0 <= t <= t1:
            return y0 + (y1 - y0) * (t - t0) / (t1 - t0)
    raise ValueError(f"t = {t} is outside the graph")


def g_graf_baca(p):
    """Value of the graph at time p.baca (exact to two decimals)."""
    pts = _pts(p)
    y = _at(pts, p["baca"])
    if _quot(y, 1) != y:
        raise ValueError("reading must be exact")
    return {"kunci": num(y), "salah": _salah((D(p["baca"]), "M21"), avoid=[y])}


def _slope_salah(pts, k):
    t0, y0, t1, y1 = _seg(pts, k)
    m = _quot(y1 - y0, t1 - t0)
    wrong = [(_quot(y1, t1), "M14")]
    if y1 != y0:
        wrong.append((_quot(t1 - t0, y1 - y0), "M15"))
    wrong.append((abs(m), "M05"))
    return m, _salah(*wrong, avoid=[m])


def g_graf_kemiringan(p):
    """Slope of segment p.ruas: velocity on an x-t graph, acceleration on a v-t graph."""
    m, sal = _slope_salah(_pts(p), p["ruas"])
    return {"kunci": num(m), "toleransi": TOL_GR, "salah": sal}


def g_graf_kemiringan_tahap(p):
    """Steps of the slope of segment p.ruas: Δy, Δt, slope."""
    pts = _pts(p)
    t0, y0, t1, y1 = _seg(pts, p["ruas"])
    m, sal = _slope_salah(pts, p["ruas"])
    return {"langkah": [{"kunci": num(y1 - y0), "salah": _salah((y1, "M14"), (y0 - y1, "M12"), avoid=[y1 - y0])},
                        {"kunci": num(t1 - t0), "salah": _salah((t1, "M14"), avoid=[t1 - t0])},
                        {"kunci": num(m), "toleransi": TOL_GR, "salah": sal}]}


def g_xt_jarak(p):
    """Distance (sum of |Δx|) or displacement (x_end − x_start) over a whole x-t graph (p.tanya)."""
    pts = _pts(p)
    dist = sum(abs(pts[k + 1][1] - pts[k][1]) for k in range(len(pts) - 1))
    dx = pts[-1][1] - pts[0][1]
    if p["tanya"] == "jarak":
        return {"kunci": num(dist), "salah": _salah((abs(dx), "M04"), (pts[-1][1], "M03"), avoid=[dist])}
    return {"kunci": num(dx), "salah": _salah((dist, "M04"), (pts[-1][1], "M03"), (abs(dx), "M05"), avoid=[dx])}


def _segments_matching(pts, test):
    return [k for k in range(len(pts) - 1) if test(*_seg(pts, k))]


def g_graf_pilih(p):
    """Which segment of the graph (p.jenis 'x-t' or 'v-t') answers p.tanya, as a choice of segments.
    x-t: diam (flat), mundur (x decreasing), tercepat (steepest). v-t: tetap (flat, v ≠ 0), dipercepat (|v| growing),
    diperlambat (|v| shrinking), diam (v = 0)."""
    pts, kind, q = _pts(p), p["jenis"], p["tanya"]
    tests = {
        ("x-t", "diam"): lambda t0, y0, t1, y1: y0 == y1,
        ("x-t", "mundur"): lambda t0, y0, t1, y1: y1 < y0,
        ("v-t", "tetap"): lambda t0, y0, t1, y1: y0 == y1 != 0,
        ("v-t", "diam"): lambda t0, y0, t1, y1: y0 == y1 == 0,
        ("v-t", "dipercepat"): lambda t0, y0, t1, y1: abs(y1) > abs(y0) and y0 * y1 >= 0,
        ("v-t", "diperlambat"): lambda t0, y0, t1, y1: abs(y1) < abs(y0) and y0 * y1 >= 0,
    }
    if (kind, q) == ("x-t", "tercepat"):
        slopes = [abs((y1 - y0) / (t1 - t0)) for t0, y0, t1, y1 in (_seg(pts, k) for k in range(len(pts) - 1))]
        found = [k for k, s in enumerate(slopes) if s == max(slopes)]
    else:
        found = _segments_matching(pts, tests[(kind, q)])
    if len(found) != 1:
        raise ValueError(f"exactly one segment must answer '{q}': {found}")
    mis = {"x-t": "M16", "v-t": "M19"}[kind]
    if (kind, q) == ("x-t", "tercepat"):
        mis = "M14"
    n = len(pts) - 1
    salah = {str(k): mis for k in range(n) if k != found[0]}
    return {"opsi": [_ruas_text(pts, k) for k in range(n)], "kunci": found[0], "salah": salah}


def _area(pts, k):
    t0, y0, t1, y1 = _seg(pts, k)
    return (y0 + y1) * (t1 - t0) / 2


def g_vt_luas(p):
    """Displacement from a v-t graph: the area under segments p.luas = [first, last] (inclusive)."""
    pts = _pts(p)
    a, b = p["luas"]
    area = sum(_area(pts, k) for k in range(a, b + 1))
    t0, t1 = pts[a][0], pts[b + 1][0]
    vend = pts[b + 1][1]
    vmax = max(y for _, y in pts[a:b + 2])
    return {"kunci": num(area), "toleransi": TOL_GR,
            "salah": _salah((vend * (t1 - t0), "M18"), (vmax * (t1 - t0), "M18"), (_quot(vend - pts[a][1], t1 - t0), "M22"), avoid=[area])}


def g_vt_tahap(p):
    """Steps for segment p.ruas of a v-t graph: acceleration, then the displacement in that segment."""
    pts = _pts(p)
    m, sal = _slope_salah(pts, p["ruas"])
    t0, y0, t1, y1 = _seg(pts, p["ruas"])
    area = _area(pts, p["ruas"])
    return {"langkah": [{"kunci": num(m), "toleransi": TOL_GR, "salah": sal},
                        {"kunci": num(area), "toleransi": TOL_GR, "salah": _salah((y1 * (t1 - t0), "M18"), (max(y0, y1) * (t1 - t0), "M18"), avoid=[area])}]}


def g_tka_dua_mobil(p):
    """Two cars start side by side at t = 0 (v-t graphs p.titik and p.titik2): gap between them at time p.t, as a choice."""
    A, B, t = _pts(p, "titik"), _pts(p, "titik2"), D(p["t"])

    def area_to(pts):
        out = D(0)
        for k in range(len(pts) - 1):
            t0, y0, t1, y1 = _seg(pts, k)
            if t0 >= t:
                break
            te = min(t1, t)
            out += (y0 + _at(pts, te)) * (te - t0) / 2
        return out
    sa, sb = area_to(A), area_to(B)
    gap = abs(sa - sb)
    va, vb = _at(A, t), _at(B, t)
    entries = [(fmt(gap) + " m", None), (fmt(abs(va - vb) * t) + " m", "M18"), (fmt(max(sa, sb)) + " m", "M26"), (fmt(abs(va - vb)) + " m", "M22")]
    return _choice(entries, p["posisi"])


def g_tka_henti(p):
    """Stopping distance from a v-t graph: reaction (constant v0 until p.reaksi) then braking to zero at p.henti."""
    v0, tr, th = D(p["v0"]), D(p["reaksi"]), D(p["henti"])
    react, brake = v0 * tr, v0 * (th - tr) / 2
    total = react + brake
    entries = [(fmt(total) + " m", None), (fmt(brake) + " m", "M23"), (fmt(v0 * th) + " m", "M18"), (fmt(react) + " m", "M23")]
    return _choice(entries, p["posisi"])


def g_tka_jadwal(p):
    """Tepat / Tidak Tepat per strategy: does a trip of p.km km finish within p.menit minutes?
    Each strategy is a list of [speed km/jam, minutes] parts, the last part lasting until arrival."""
    km, limit = D(p["km"]), D(p["menit"])
    out = []
    for parts in p["strategi"]:
        left, used = km, D(0)
        for k, (v, m) in enumerate(parts):
            v = D(v)
            m = D(m) if m is not None else None
            if m is None or v * m / 60 >= left:
                used += left * 60 / v
                left = D(0)
                break
            left -= v * m / 60
            used += m
        if left > 0:
            raise ValueError("a strategy must reach the destination")
        out.append(used <= limit)
    return {"kunci": out}


GEN.update({
    "gr-posisi": g_gr_posisi, "gr-lintasan-tahap": g_gr_lintasan_tahap, "gr-lintasan": g_gr_lintasan, "gr-dx": g_gr_dx,
    "gr-laju-tahap": g_gr_laju_tahap, "gr-laju": g_gr_laju, "gr-kmjam": g_gr_kmjam, "gr-jarak-menit": g_gr_jarak_menit,
    "gr-kmjam-tahap": g_gr_kmjam_tahap, "gr-banding": g_gr_banding, "gr-jarak-ms": g_gr_jarak_ms, "gr-jenis": g_gr_jenis, "gr-tabel-a": g_gr_tabel_a, "gr-a": g_gr_a, "gr-a-tahap": g_gr_a_tahap, "gr-v1": g_gr_v1,
    "graf-baca": g_graf_baca, "graf-kemiringan": g_graf_kemiringan, "graf-kemiringan-tahap": g_graf_kemiringan_tahap,
    "xt-jarak": g_xt_jarak, "graf-pilih": g_graf_pilih, "vt-luas": g_vt_luas, "vt-tahap": g_vt_tahap,
    "tka-dua-mobil": g_tka_dua_mobil, "tka-henti": g_tka_henti, "tka-jadwal": g_tka_jadwal,
})


# ---------- GLB and GLBB (data/jalur/glbb.json) ----------
# Positive = the direction of motion unless stated; g = 10 m/s². Misconception ids are those of glbb.json.

G = Decimal(10)


def _exact(x, what):
    """A root or quotient that must be exact within two decimals (the item should not need rounding)."""
    q = x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if q != x:
        raise ValueError(f"{what} {x} is not exact")
    return q.normalize() if q != q.to_integral_value() else q.to_integral_value()


def _root(x, what):
    x = D(x)
    if x < 0:
        raise ValueError(f"{what}: negative under the root")
    r = x.sqrt()
    q = r.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if q * q != x:
        raise ValueError(f"{what}: √{x} is not exact")
    return q.normalize() if q != q.to_integral_value() else q.to_integral_value()


def g_gb_x(p):
    """GLB position x = x0 + v·t."""
    x0, v, t = D(p["x0"]), D(p["v"]), D(p["t"])
    x = x0 + v * t
    return {"kunci": num(x), "salah": _salah((v * t, "M01"), (x0 - v * t, "M02"), (x0 + v, "M03"), avoid=[x])}


def g_gb_t(p):
    """GLB time t = s / v."""
    s, v = D(p["s"]), D(p["v"])
    t = _quot(s, v)
    return {"kunci": num(t), "toleransi": TOL_GR, "salah": _salah((s * v, "M03"), (_quot(v, s), "M03"), avoid=[t])}


def _papasan(p):
    d, va, vb = D(p["d"]), D(p["va"]), D(p["vb"])
    t = _exact(d / (va + vb), "meeting time")
    return d, va, vb, t


def g_gb_papasan(p):
    """Two objects d apart move toward each other at va and vb: meeting time (tanya t) or distance covered by A (tanya xa)."""
    d, va, vb, t = _papasan(p)
    if p["tanya"] == "t":
        wrong = [(_quot(d, abs(va - vb)), "M04")] if va != vb else []
        return {"kunci": num(t), "toleransi": TOL_GR, "salah": _salah(*wrong, (_quot(d, va), "M04"), avoid=[t])}
    xa = va * t
    return {"kunci": num(xa), "toleransi": TOL_GR, "salah": _salah((d / 2, "M22"), (vb * t, "M01"), avoid=[xa])}


def g_gb_papasan_tahap(p):
    d, va, vb, t = _papasan(p)
    xa = va * t
    wrong = [(_quot(d, abs(va - vb)), "M04")] if va != vb else []
    return {"langkah": [{"kunci": num(va + vb), "salah": _salah((abs(va - vb), "M04"), avoid=[va + vb])},
                        {"kunci": num(t), "toleransi": TOL_GR, "salah": _salah(*wrong, avoid=[t])},
                        {"kunci": num(xa), "toleransi": TOL_GR, "salah": _salah((d / 2, "M22"), (vb * t, "M01"), avoid=[xa])}]}


def _susul(p):
    d, va, vb = D(p["d"]), D(p["va"]), D(p["vb"])
    if va <= vb:
        raise ValueError("the chaser must be faster")
    return d, va, vb, _exact(d / (va - vb), "overtaking time")


def g_gb_susul_tahap(p):
    """A is d behind B, both moving the same way (va > vb): relative speed, time to catch up, distance covered by A."""
    d, va, vb, t = _susul(p)
    return {"langkah": [{"kunci": num(va - vb), "salah": _salah((va + vb, "M05"), avoid=[va - vb])},
                        {"kunci": num(t), "toleransi": TOL_GR, "salah": _salah((_quot(d, va + vb), "M05"), (_quot(d, va), "M05"), avoid=[t])},
                        {"kunci": num(va * t), "toleransi": TOL_GR, "salah": _salah((d, "M22"), (vb * t, "M01"), avoid=[va * t])}]}


def g_gb_susul(p):
    """Time for A (d behind, faster) to catch B."""
    d, va, vb, t = _susul(p)
    return {"kunci": num(t), "toleransi": TOL_GR, "salah": _salah((_quot(d, va + vb), "M05"), (_quot(d, va), "M05"), avoid=[t])}


def g_gb_v(p):
    """GLBB velocity v = v0 + a·t."""
    v0, a, t = D(p["v0"]), D(p["a"]), D(p["t"])
    v = v0 + a * t
    return {"kunci": num(v), "salah": _salah((a * t, "M13"), (v0 - a * t, "M02"), (v0 + a, "M03"), avoid=[v])}


def _s(v0, a, t):
    return v0 * t + a * t * t / 2


def g_gb_s(p):
    """GLBB displacement s = v0·t + ½·a·t²."""
    v0, a, t = D(p["v0"]), D(p["a"]), D(p["t"])
    s = _s(v0, a, t)
    wrong = [(v0 * t + a * t * t, "M07")]
    if v0:
        wrong.append((a * t * t / 2, "M08"))
    wrong += [(v0 * t + a * t / 2, "M09"), ((v0 + a * t) * t, "M10")]
    return {"kunci": num(s), "toleransi": TOL_GR, "salah": _salah(*wrong, avoid=[s])}


def g_gb_s_tahap(p):
    """Steps: v0·t, ½·a·t², their sum."""
    v0, a, t = D(p["v0"]), D(p["a"]), D(p["t"])
    s = _s(v0, a, t)
    return {"langkah": [{"kunci": num(v0 * t), "salah": _salah((v0, "M03"), avoid=[v0 * t])},
                        {"kunci": num(a * t * t / 2), "toleransi": TOL_GR, "salah": _salah((a * t * t, "M07"), (a * t / 2, "M09"), avoid=[a * t * t / 2])},
                        {"kunci": num(s), "toleransi": TOL_GR, "salah": _salah(((v0 + a * t) * t, "M10"), avoid=[s])}]}


def g_gb_v2(p):
    """v² = v0² + 2·a·s, solved for p.tanya: v (from v0, a, s), s (from v0, v, a) or a (from v0, v, s)."""
    q = p["tanya"]
    if q == "v":
        v0, a, s = D(p["v0"]), D(p["a"]), D(p["s"])
        sq = v0 * v0 + 2 * a * s
        v = _root(sq, "v")
        return {"kunci": num(v), "toleransi": TOL_GR, "salah": _salah((sq, "M11"), (_quot(D(sq - a * s).sqrt(), 1), "M12"), avoid=[v])}
    v0, v = D(p["v0"]), D(p["v"])
    num_ = v * v - v0 * v0
    if q == "s":
        a = D(p["a"])
        s = _exact(num_ / (2 * a), "s")
        return {"kunci": num(s), "toleransi": TOL_GR, "salah": _salah((_quot(num_, a), "M12"), (_quot(v - v0, 2 * a), "M09"), avoid=[s])}
    s = D(p["s"])
    a = _exact(num_ / (2 * s), "a")
    return {"kunci": num(a), "toleransi": TOL_GR, "salah": _salah((_quot(num_, s), "M12"), (_quot(v - v0, 2 * s), "M09"), avoid=[a])}


def g_gb_henti_tahap(p):
    """Braking from v0 with deceleration p.a (a positive number): stopping time, stopping distance."""
    v0, a = D(p["v0"]), D(p["a"])
    t = _exact(v0 / a, "stopping time")
    s = _exact(v0 * v0 / (2 * a), "stopping distance")
    return {"langkah": [{"kunci": num(t), "toleransi": TOL_GR, "salah": _salah((_quot(a, v0), "M20"), (v0 * a, "M03"), avoid=[t])},
                        {"kunci": num(s), "toleransi": TOL_GR, "salah": _salah((_quot(v0 * v0, a), "M12"), (v0 * t, "M10"), avoid=[s])}]}


def g_gb_henti_banding(p):
    """Stopping distance s1 at some speed; the speed is multiplied by k with the same braking: new distance s1·k²."""
    s1, k = D(p["s1"]), D(p["k"])
    return {"kunci": num(s1 * k * k), "salah": _salah((s1 * k, "M21"), (s1 + k, "M21"), avoid=[s1 * k * k])}


def g_gb_jatuh(p):
    """Free fall from rest, g = 10 m/s²: p.tanya t (from h), v (from h) or h (from t)."""
    q = p["tanya"]
    if q == "h":
        t = D(p["t"])
        h = G * t * t / 2
        return {"kunci": num(h), "salah": _salah((G * t * t, "M07"), (G * t / 2, "M09"), (G * t, "M10"), avoid=[h])}
    h = D(p["h"])
    if q == "t":
        t = _root(2 * h / G, "fall time")
        return {"kunci": num(t), "toleransi": TOL_GR, "salah": _salah((2 * h / G, "M11"), (_quot((h / G).sqrt(), 1), "M12"), avoid=[t])}
    v = _root(2 * G * h, "landing speed")
    return {"kunci": num(v), "toleransi": TOL_GR, "salah": _salah((2 * G * h, "M11"), (_quot((G * h).sqrt(), 1), "M12"), avoid=[v])}


def g_gb_kemiringan(p):
    """Slope of segment p.ruas of a graph (velocity on x-t, acceleration on v-t), with this path's misconception ids."""
    pts = _pts(p)
    t0, y0, t1, y1 = _seg(pts, p["ruas"])
    m = _quot(y1 - y0, t1 - t0)
    wrong = [(_quot(y1, t1), "M16")]
    if y1 != y0:
        wrong.append((_quot(t1 - t0, y1 - y0), "M19"))
    wrong.append((abs(m), "M02"))
    return {"kunci": num(m), "toleransi": TOL_GR, "salah": _salah(*wrong, avoid=[m])}


def g_gb_luas(p):
    """Displacement as the area under a v-t graph over segments p.luas = [first, last]."""
    pts = _pts(p)
    a, b = p["luas"]
    area = sum(_area(pts, k) for k in range(a, b + 1))
    t0, t1, vend = pts[a][0], pts[b + 1][0], pts[b + 1][1]
    vmax = max(y for _, y in pts[a:b + 2])  # one speed (the largest) times the whole time
    return {"kunci": num(area), "toleransi": TOL_GR,
            "salah": _salah((vmax * (t1 - t0), "M10"), (_quot(vend - pts[a][1], t1 - t0), "M17"), avoid=[area])}


def g_tka_gb_susul(p):
    """Car A starts from rest with acceleration p.a just as car B passes it at constant p.v: distance A covers until it
    catches B, as a choice. Distractors: the distance when their speeds are equal, the gap at that moment, A's
    distance with the ½ dropped."""
    a, v = D(p["a"]), D(p["v"])
    t = _exact(2 * v / a, "catch-up time")
    key = v * t
    te = v / a
    entries = [(fmt(key) + " m", None), (fmt(v * te) + " m", "M23"), (fmt(v * te - a * te * te / 2) + " m", "M23"), (fmt(a * t * t) + " m", "M07")]
    return _choice(entries, p["posisi"])


def g_tka_gb_rem(p):
    """Tepat / Tidak Tepat: with reaction time p.reaksi, does each option (speed v0 m/s, deceleration a m/s²) stop within
    p.jarak m? Stopping distance = v0·t_reaction + v0² / (2a)."""
    tr, lim = D(p["reaksi"]), D(p["jarak"])
    return {"kunci": [D(v0) * tr + D(v0) ** 2 / (2 * D(a)) <= lim for v0, a in p["pilihan"]]}


def g_tka_gb_jatuh(p):
    """Ball A is dropped; ball B is dropped from the same point p.jeda s later. Gap between them p.t s after A was dropped."""
    t, dt = D(p["t"]), D(p["jeda"])
    gap = G * t * t / 2 - G * (t - dt) ** 2 / 2
    entries = [(fmt(gap) + " m", None), (fmt(G * dt * dt / 2) + " m", "M24"), (fmt(G * t * t / 2) + " m", "M24"), (fmt(G * dt) + " m", "M10")]
    return _choice(entries, p["posisi"])


GEN.update({
    "gb-x": g_gb_x, "gb-t": g_gb_t, "gb-papasan": g_gb_papasan, "gb-papasan-tahap": g_gb_papasan_tahap,
    "gb-susul": g_gb_susul, "gb-susul-tahap": g_gb_susul_tahap, "gb-v": g_gb_v, "gb-s": g_gb_s, "gb-s-tahap": g_gb_s_tahap,
    "gb-v2": g_gb_v2, "gb-henti-tahap": g_gb_henti_tahap, "gb-henti-banding": g_gb_henti_banding, "gb-jatuh": g_gb_jatuh,
    "gb-kemiringan": g_gb_kemiringan, "gb-luas": g_gb_luas,
    "tka-gb-susul": g_tka_gb_susul, "tka-gb-rem": g_tka_gb_rem, "tka-gb-jatuh": g_tka_gb_jatuh,
})


# ---------- Matematika: eksponen, akar, logaritma, program linear (data/jalur/aljabar-x.json) ----------
# Misconception ids are those of aljabar-x.json. Expressions are written with Unicode superscripts; a stacked fraction is
# written [[top|bottom]] (the page draws it). Every value is exact (Fraction); a key that does not terminate is refused.

def _fr(x):
    if isinstance(x, Fraction):
        return x
    if isinstance(x, (list, tuple)):
        return Fraction(_fr(x[0])) / _fr(x[1])
    return Fraction(str(x).replace("−", "-").replace(",", "."))


def _fnum(x, what="value"):
    """A Fraction as a JSON number; refuses a value whose decimal does not terminate."""
    x = _fr(x)
    d = x.denominator
    for f in (2, 5):
        while d % f == 0:
            d //= f
    if d != 1:
        raise ValueError(f"{what} {x} has no terminating decimal")
    return num(Decimal(x.numerator) / Decimal(x.denominator))


def _ft(x):
    """Fraction as text: integer, or [[a|b]] (sign in front)."""
    x = _fr(x)
    if x.denominator == 1:
        return fmt(x.numerator)
    return ("−" if x < 0 else "") + f"[[{abs(x.numerator)}|{x.denominator}]]"


def _sup(n):
    return "" if n == 1 else str(n).translate(SUP)


def _pw(base, e):
    """base to the power e as text; e = 0 gives 1, e = 1 gives the base."""
    if e == 0:
        return "1"
    return f"{base}{_sup(e)}"


def _mono(coef, powers):
    """A monomial c·x^a·y^b with integer exponents as text: negative exponents go to a denominator."""
    coef = _fr(coef)
    top = "".join(_pw(v, e) for v, e in powers if e > 0)
    bot = "".join(_pw(v, -e) for v, e in powers if e < 0)
    sign = "−" if coef < 0 else ""
    cn, cd = abs(coef.numerator), coef.denominator
    num_t = (str(cn) if cn != 1 or not top else "") + top
    den_t = (str(cd) if cd != 1 or not bot else "") + bot
    if not den_t or den_t == "1":
        return sign + num_t
    return sign + f"[[{num_t}|{den_t}]]"


def _sv(x):
    """A wrong value as a JSON number, or None when its decimal does not terminate (it cannot be typed exactly)."""
    try:
        return _fnum(x)
    except ValueError:
        return None


def _salf(*pairs, avoid=()):
    """_salah for exact values: pairs whose value is None or does not terminate are left out."""
    clean = []
    for v, m in pairs:
        v = v if v is None or isinstance(v, (int, float)) else _sv(v)
        if v is not None:
            clean.append((v, m))
    return _salah(*clean, avoid=[a for a in avoid if a is not None])


def g_pk_nilai(p):
    """Value of a^n (n ≥ 0). Wrong: a × n (M03)."""
    a, n = _fr(p["a"]), int(p["n"])
    return {"kunci": _fnum(a ** n), "salah": _salf((a * n, "M03"), avoid=[a ** n])}


def g_pk_urutan(p):
    """k × a^n: the power first. Wrong: (k·a)^n (M25), k·a·n (M03)."""
    k, a, n = _fr(p["k"]), _fr(p["a"]), int(p["n"])
    key = k * a ** n
    return {"kunci": _fnum(key), "salah": _salf(((k * a) ** n, "M25"), (k * a * n, "M03"), avoid=[key])}


def g_kuadrat_terbesar(p):
    """Largest perfect square dividing n (n > 1). Wrong: a smaller square that also divides n (M09)."""
    n = int(p["n"])
    squares = [k * k for k in range(2, int(n ** 0.5) + 1) if n % (k * k) == 0]
    if len(squares) < 2:
        raise ValueError(f"{n} needs at least two square factors")
    return {"kunci": squares[-1], "salah": _salf(*[(s, "M09") for s in squares[:-1]])}


def g_pld(p):
    """a·x + b = c. Wrong: b moved without changing its sign (M26)."""
    a, b, c = _fr(p["a"]), _fr(p["b"]), _fr(p["c"])
    key = (c - b) / a
    return {"kunci": _fnum(key), "salah": _salf((_sv((c + b) / a), "M26"), avoid=[_sv(key)])}


def g_nilai_bentuk(p):
    """p·x + q·y at (x, y). Wrong: x and y swapped (M27)."""
    a, b, x, y = (_fr(p[k]) for k in ("p", "q", "x", "y"))
    key = a * x + b * y
    return {"kunci": _fnum(key), "salah": _salf((_sv(a * y + b * x), "M27"), avoid=[_sv(key)])}


def _pt(x, y):
    return f"({_ft(x)}, {_ft(y)})"


def g_pl_titik(p):
    """Coordinates of a point read from a grid: correct, swapped (M27), one sign flipped."""
    x, y = _fr(p["x"]), _fr(p["y"])
    if x == y or not x or not y:
        raise ValueError("choose x ≠ y, both non-zero")
    return _choice([(_pt(x, y), None), (_pt(y, x), "M27"), (_pt(-x, y), None), (_pt(x, -y), None)], int(p.get("pos", 0)))


def g_pl_letak(p):
    """Where a point on an axis lies. Options fixed: sumbu X, sumbu Y, kuadran I, titik asal. Wrong axis: M16."""
    x, y = _fr(p["x"]), _fr(p["y"])
    if (x == 0) == (y == 0):
        raise ValueError("the point must lie on exactly one axis")
    opsi = ["sumbu X", "sumbu Y", "kuadran I", "titik asal (0, 0)"]
    kunci = 0 if y == 0 else 1
    return {"opsi": opsi, "kunci": kunci, "salah": {str(1 - kunci): "M16"}}


def g_pk_campur_tahap(p):
    """Steps of a² + (b^m)^n − c⁰: a², (b^m)^n, c⁰, the total."""
    a, b, m, n, c = (int(p[k]) for k in ("a", "b", "m", "n", "c"))
    s1, s2 = a * a, b ** (m * n)
    return {"langkah": [
        {"kunci": s1, "salah": _salf((2 * a, "M03"), avoid=[s1])},
        {"kunci": s2, "salah": _salf((b ** (m + n), "M02"), avoid=[s2])},
        {"kunci": 1, "salah": _salf((0, "M04"), (c, "M04"), avoid=[1])},
        {"kunci": s1 + s2 - 1, "salah": _salf((s1 + s2, "M04"), avoid=[s1 + s2 - 1])},
    ]}


def g_pk_sifat(p):
    """One exponent law on a letter v, as a choice. op "×": v^m × v^n; ":": v^m : v^n; "^": (v^m)^n."""
    v, m, n, op = p["v"], int(p["m"]), int(p["n"]), p["op"]
    w = lambda e: _pw(v, e)
    if op == "×":
        entries = [(w(m + n), None), (w(m * n), "M01"), (w(m - n), None), (f"2{w(m + n)}", None)]
    elif op == ":":
        entries = [(w(m - n), None), (w(m + n), "M08"), (w(m * n), "M01")]
        entries.append((w(m // n), "M07") if m % n == 0 and m // n not in (m - n, m + n, m * n) else (f"{m - n}{v}", "M03"))
    elif op == "^":
        entries = [(w(m * n), None), (w(m + n), "M02"), (f"{n}{w(m)}", "M03"), (w(m ** n) if m ** n not in (m * n, m + n) else w(m - n), None)]
    else:
        raise ValueError(f"unknown op {op}")
    return _choice(entries, int(p.get("pos", 0)))


def g_pk_negatif(p):
    """a^−n as a choice: 1/a^n; wrong −a^n (M05), −a·n (M05), 1/(a·n) (M03)."""
    a, n = int(p["a"]), int(p["n"])
    return _choice([(f"[[1|{a ** n}]]", None), (f"−{a ** n}", "M05"), (f"−{a * n}", "M05"), (f"[[1|{a * n}]]", "M03")], int(p.get("pos", 0)))


def g_pk_bertingkat(p):
    """Value of (a^m)^n. Wrong: a^(m+n) (M02), a^m · n (M03)."""
    a, m, n = int(p["a"]), int(p["m"]), int(p["n"])
    key = a ** (m * n)
    return {"kunci": key, "salah": _salf((a ** (m + n), "M02"), (a ** m * n, "M03"), avoid=[key])}


def g_pk_kuasa_tahap(p):
    """(k·v^e)^n = K·v^N: steps K = k^n, N = e·n."""
    k, e, n = int(p["k"]), int(p["e"]), int(p["n"])
    return {"langkah": [
        {"kunci": k ** n, "salah": _salf((k, "M06"), (k * n, "M03"), avoid=[k ** n])},
        {"kunci": e * n, "salah": _salf((e + n, "M02"), avoid=[e * n])},
    ]}


def g_pk_kuasa(p):
    """(k·v^e)^n as a choice: k^n v^(en); wrong k·v^(en) (M06), k·n·v^(en) (M03), k^n v^(e+n) (M02)."""
    k, e, n, v = int(p["k"]), int(p["e"]), int(p["n"]), p["v"]
    w = lambda c, x: f"{c}{v}{str(x).translate(SUP)}"
    return _choice([(w(k ** n, e * n), None), (w(k, e * n), "M06"), (w(k * n, e * n), "M03"), (w(k ** n, e + n), "M02")], int(p.get("pos", 0)))


def g_pk_pecahan(p):
    """(a·∏v^t)/(b·∏v^u) simplified, as a choice. p.var = [[v, t, u], ...]. Wrong: exponents added (M08), negative
    exponents left in the numerator (M05); untagged: the coefficient or the exponents upside down."""
    a, b, var = int(p["a"]), int(p["b"]), p["var"]
    coef = Fraction(a, b)
    right = _mono(coef, [(v, t - u) for v, t, u in var])
    cands = [(_mono(coef, [(v, t + u) for v, t, u in var]), "M08"),
             (_mono(coef, [(v, abs(t - u)) for v, t, u in var]), "M05"),
             (_mono(1 / coef, [(v, t - u) for v, t, u in var]), None),
             (_mono(coef, [(v, u - t) for v, t, u in var]), None)]
    entries, seen = [(right, None)], {right}
    for t, m in cands:
        if t not in seen and len(entries) < 4:
            entries.append((t, m))
            seen.add(t)
    return _choice(entries, int(p.get("pos", 0)))


def g_pk_gabung(p):
    """Value of a^m × a^n : a^k. Wrong: exponents multiplied (M01), all added (M08)."""
    a, m, n, k = (int(p[x]) for x in ("a", "m", "n", "k"))
    key = Fraction(a) ** (m + n - k)
    return {"kunci": _fnum(key), "salah": _salf((_sv(Fraction(a) ** (m * n - k)), "M01"), (_sv(Fraction(a) ** (m + n + k)), "M08"), avoid=[_sv(key)])}


def _rt(c, r):
    """c√r as text (c = 1 → √r, r = 1 → c)."""
    if r == 1:
        return fmt(c)
    if c == 0:
        return "0"
    return ("−" if c < 0 else "") + ("" if abs(c) == 1 else str(abs(c))) + f"√{r}"


def _rsum(terms):
    out = ""
    for c, r in terms:
        if c == 0:
            continue
        t = _rt(c, r)
        out += t if not out else (" − " + t[1:] if t.startswith("−") else " + " + t)
    return out or "0"


def g_ak_jumlah(p):
    """a√r1 + b√r2 + c√r1 − d√r2. Wrong: unlike roots combined (M10), the minus sign dropped."""
    a, b, c, d, r1, r2 = (int(p[k]) for k in ("a", "b", "c", "d", "r1", "r2"))
    right = _rsum([(a + c, r1), (b - d, r2)])
    return _choice([(right, None), (_rt(a + b + c - d, r1 + r2), "M10"), (_rt(a + b + c - d, r1 * r2), "M10"),
                    (_rsum([(a + c, r1), (b + d, r2)]), None)], int(p.get("pos", 0)))


def _akar(n):
    """(k, r) with √n = k√r, k as large as possible."""
    k = 1
    for f in range(2, int(n ** 0.5) + 1):
        if n % (f * f) == 0:
            k = f
    return k, n // (k * k)


def g_ak_sederhana(p):
    """√n simplified, as a choice. Wrong: a smaller square factor taken (M09), the square not rooted (M09)."""
    n = int(p["n"])
    k, r = _akar(n)
    small = next(f for f in range(2, k) if n % (f * f) == 0)
    return _choice([(_rt(k, r), None), (_rt(small, n // (small * small)), "M09"), (_rt(k * k, r), "M09"), (_rt(r, k), None)], int(p.get("pos", 0)))


def _rasional(k, a, c):
    """k/(a + √c) = m(a − √c) with m = k/(a² − c); refuses a non-integer m."""
    d = a * a - c
    if d == 0 or k % d:
        raise ValueError(f"{k}/({a}² − {c}) is not an integer")
    return k // d, d


def g_ak_rasional_tahap(p):
    """Steps of k/(a + √c): the denominator a² − c after the conjugate, then the result p + q√c (p, then q)."""
    k, a, c = int(p["k"]), int(p["a"]), int(p["c"])
    m, d = _rasional(k, a, c)
    return {"langkah": [
        {"kunci": d, "salah": _salf((a * a + c, "M11"), (a - c, "M11"), avoid=[d])},
        {"kunci": m * a},
        {"kunci": -m, "salah": _salf((m, "M11"), avoid=[-m])},
    ]}


def g_ak_rasional(p):
    """k/(a + √c) rationalized, as a choice. Wrong: denominator a² + c (M11), the conjugate's sign kept (M11),
    the numerator k forgotten."""
    k, a, c = int(p["k"]), int(p["a"]), int(p["c"])
    m, d = _rasional(k, a, c)
    right = _rsum([(m * a, 1), (-m, c)])
    wrong_den = Fraction(k, a * a + c)
    plus = _rsum([(m * a, 1), (m, c)])
    w1 = f"[[{k}({a} − √{c})|{a * a + c}]]" if wrong_den.denominator != 1 else _rsum([(wrong_den * a, 1), (-wrong_den, c)])
    w3 = f"[[{a} − √{c}|{d}]]" if d != 1 else f"{a} − √{c} (tanpa {k})"
    return _choice([(right, None), (w1, "M11"), (plus, "M11"), (w3, None)], int(p.get("pos", 0)))


def g_ak_tunggal(p):
    """k/√b = (k/b)√b, as a choice. Wrong: k√b (M11), k/b without the root (M11), the fraction upside down (M11)."""
    k, b = int(p["k"]), int(p["b"])
    if k % b:
        raise ValueError("choose k divisible by b")
    m = k // b
    return _choice([(_rt(m, b), None), (_rt(k, b), "M11"), (str(m), "M11"), (f"[[√{b}|{m}]]", "M11")], int(p.get("pos", 0)))


def g_ak_kali(p):
    """(a√r1 × b√r2) / √q = a·b·√(r1·r2/q), which must be a whole number. Wrong: the root of r1·r2/q not taken (M09)."""
    a, r1, b, r2, q = (int(p[k]) for k in ("a", "r1", "b", "r2", "q"))
    inner = Fraction(r1 * r2, q)
    root = int(round(float(inner) ** 0.5))
    if inner.denominator != 1 or root * root != inner:
        raise ValueError("r1·r2/q must be a perfect square")
    key = a * b * root
    return {"kunci": key, "salah": _salf((a * b * inner.numerator, "M09"), avoid=[key])}


def _log(a, b):
    """Exact log_a b for a rational b that is an integer power of a."""
    a, b = _fr(a), _fr(b)
    for n in range(-12, 13):
        if a ** n == b:
            return n
    raise ValueError(f"log base {a} of {b} is not an integer")


def _lg(a, b):
    """'ᵃlog b' as text (b may be a Fraction)."""
    return f"{str(a).translate(SUP)}log {_ft(b)}"


def g_lg_arti_tahap(p):
    """Steps: n with a^n = a^n written out, so log_a(a^n) = n; then x with log_a x = m."""
    a, n, m = int(p["a"]), int(p["n"]), int(p["m"])
    return {"langkah": [
        {"kunci": n, "salah": _salf((Fraction(a ** n, a), "M12"), avoid=[n])},
        {"kunci": n},
        {"kunci": a ** m, "salah": _salf((a * m, "M12"), (m ** a, "M12"), avoid=[a ** m])},
    ]}


def g_lg_nilai(p):
    """log_a b. Wrong: b : a (M12)."""
    a, b = _fr(p["a"]), _fr(p["b"])
    key = _log(a, b)
    return {"kunci": key, "salah": _salf((_sv(b / a), "M12"), avoid=[key])}


def g_lg_numerus(p):
    """x with log_a x = c. Wrong: a·c and c^a (M12)."""
    a, c = int(p["a"]), int(p["c"])
    return {"kunci": a ** c, "salah": _salf((a * c, "M12"), (c ** a, "M12"), avoid=[a ** c])}


def g_lg_pecahan(p):
    """log_a (1/a^n) = −n. Wrong: n (M14)."""
    n = int(p["n"])
    return {"kunci": -n, "salah": _salf((n, "M14"))}


def _op(b, c, op):
    return b * c if op == "+" else b / c


def g_lg_sifat_tahap(p):
    """Steps of log_a b ± log_a c: the single numerus N (b·c or b/c), then log_a N."""
    a, b, c, op = int(p["a"]), _fr(p["b"]), _fr(p["c"]), p["op"]
    big = _op(b, c, op)
    naive = b + c if op == "+" else b - c
    return {"langkah": [
        {"kunci": _fnum(big), "salah": _salf((_sv(naive), "M13"), avoid=[_sv(big)])},
        {"kunci": _log(a, big), "salah": _salf((_sv(big), "M12"), avoid=[_log(a, big)])},
    ]}


def g_lg_tiga(p):
    """Sum of logs p.suku = [[a, b], ...], each an integer. Wrong: each read as b : a (M12)."""
    key = sum(_log(a, b) for a, b in p["suku"])
    wrong = sum(_fr(b) / _fr(a) for a, b in p["suku"])
    return {"kunci": key, "salah": _salf((_sv(wrong), "M12"), avoid=[key])}


def g_lg_sifat(p):
    """log_a b ± log_a c as a choice: the value; wrong log_a(b ± c) (M13), the numerus N itself (M12), the other law (M13)."""
    a, b, c, op = int(p["a"]), _fr(p["b"]), _fr(p["c"]), p["op"]
    big = _op(b, c, op)
    naive = b + c if op == "+" else b - c
    other = b / c if op == "+" else b * c
    return _choice([(fmt(_log(a, big)), None), (_lg(a, naive), "M13"), (_ft(big), "M12"), (_lg(a, other), "M13")], int(p.get("pos", 0)))


def g_lg_rantai(p):
    """log_a b · log_b c = log_a c, as a choice. Wrong: the sign flipped (M14); 1, log_b c or 0 (M15), the first three distinct."""
    a, b, c = int(p["a"]), int(p["b"]), _fr(p["c"])
    key = _log(a, c)
    entries, seen = [(fmt(key), None)], {fmt(key)}
    for t, m in ((fmt(-key), "M14"), ("1", "M15"), (_lg(b, c), "M15"), ("0", "M15")):
        if t not in seen and len(entries) < 4:
            entries.append((t, m))
            seen.add(t)
    return _choice(entries, int(p.get("pos", 0)))


def _potong(a, b, c):
    a, b, c = _fr(a), _fr(b), _fr(c)
    if not (a and b and c):
        raise ValueError("a, b and c must be non-zero")
    return c / a, c / b


def g_pl_potong_tahap(p):
    """Steps: the x-intercept (y = 0) and the y-intercept (x = 0) of a·x + b·y = c."""
    a, b, c = (_fr(p[k]) for k in ("a", "b", "c"))
    px, py = _potong(a, b, c)
    return {"langkah": [
        {"kunci": _fnum(px), "salah": _salf((_sv(py), "M16"), (_sv(a), "M17"), avoid=[_sv(px)])},
        {"kunci": _fnum(py), "salah": _salf((_sv(px), "M16"), (_sv(b), "M17"), (_sv(-py), "M18"), avoid=[_sv(py)])},
    ]}


def g_pl_potong(p):
    """Intercepts with the X and Y axes as a choice: correct, swapped (M16), both signs flipped (M18), the coefficients (M17)."""
    a, b, c = (_fr(p[k]) for k in ("a", "b", "c"))
    px, py = _potong(a, b, c)
    t = lambda x, y: f"{_pt(x, 0)} dan {_pt(0, y)}"
    return _choice([(t(px, py), None), (t(py, px), "M16"), (t(-px, -py), "M18"), (t(a, b), "M17")], int(p.get("pos", 0)))


def _lin(a, b, c, op="="):
    """'2x − 3y ≤ 12'."""
    out = ""
    for k, v in ((a, "x"), (b, "y")):
        k = _fr(k)
        if not k:
            continue
        mag = "" if abs(k) == 1 else _ft(abs(k))
        out += (("−" if k < 0 else "") if not out else (" − " if k < 0 else " + ")) + mag + v
    return f"{out or '0'} {op} {_ft(c)}"


def _reduce(a, b, c):
    from math import gcd
    a, b, c = int(a), int(b), int(c)
    g = gcd(gcd(abs(a), abs(b)), abs(c)) or 1
    return a // g, b // g, c // g


def g_pl_garis(p):
    """The line through (p, 0) and (0, q): q·x + p·y = p·q, reduced. Wrong: p and q swapped (M16), sign (M18), right side p + q."""
    a, b = int(p["p"]), int(p["q"])
    right = _lin(*_reduce(b, a, a * b))
    return _choice([(right, None), (_lin(*_reduce(a, b, a * b)), "M16"), (_lin(*_reduce(b, -a, a * b)), "M18"),
                    (_lin(b, a, a + b), None)], int(p.get("pos", 0)))


def g_pl_potong_satu(p):
    """One intercept of a·x + b·y = c: p.sumbu "x" → the x-value of (x, 0); "y" → the y-value of (0, y)."""
    a, b, c = (_fr(p[k]) for k in ("a", "b", "c"))
    px, py = _potong(a, b, c)
    key, other = (px, py) if p["sumbu"] == "x" else (py, px)
    return {"kunci": _fnum(key), "salah": _salf((_sv(other), "M16"), avoid=[_sv(key)])}


def _meet(l1, l2):
    """Where two lines meet; a line is [a, b, c] (a·x + b·y = c) or an inequality [a, b, op, c]. None if parallel."""
    (a1, b1, c1), (a2, b2, c2) = [[_fr(v) for v in (l[0], l[1], l[-1])] for l in (l1, l2)]
    det = a1 * b2 - a2 * b1
    if det == 0:
        return None
    return (c1 * b2 - c2 * b1) / det, (a1 * c2 - a2 * c1) / det


def g_pl_sistem_tahap(p):
    """Steps for a·x + b·y = c lines l1, l2: x-intercept of l1, y-intercept of l2, then x and y where they meet."""
    l1, l2 = p["l1"], p["l2"]
    x1, _ = _potong(*l1)
    _, y2 = _potong(*l2)
    mx, my = _meet(l1, l2)
    return {"langkah": [
        {"kunci": _fnum(x1), "salah": _salf((_sv(_potong(*l1)[1]), "M16"), avoid=[_sv(x1)])},
        {"kunci": _fnum(y2), "salah": _salf((_sv(_potong(*l2)[0]), "M16"), avoid=[_sv(y2)])},
        {"kunci": _fnum(mx)},
        {"kunci": _fnum(my), "salah": _salf((_sv(mx), "M27"), avoid=[_sv(my)])},
    ]}


def _holds(q, x, y):
    a, b, op, c = _fr(q[0]), _fr(q[1]), q[2], _fr(q[3])
    v = a * x + b * y
    return {"≤": v <= c, "<": v < c, "≥": v >= c, ">": v > c, "=": v == c}[op]


def g_pl_uji_titik(p):
    """Which candidate point satisfies every inequality of p.pt: exactly one must. A point that fails only one of them
    is keyed to M20 (not every inequality checked); one that fails more, to M19."""
    pts = [tuple(_fr(v) for v in c) for c in p["calon"]]
    fails = [sum(not _holds(q, x, y) for q in p["pt"]) for x, y in pts]
    if fails.count(0) != 1:
        raise ValueError("exactly one candidate must satisfy the system")
    return {"opsi": [_pt(x, y) for x, y in pts], "kunci": fails.index(0),
            "salah": {str(i): ("M20" if f == 1 else "M19") for i, f in enumerate(fails) if f}}


_FLIP = {"≤": "≥", "≥": "≤", "<": ">", ">": "<"}


def _axis(q):
    return not _fr(q[3]) and (not _fr(q[0]) or not _fr(q[1]))


def _sistem(pt):
    return "{" + "; ".join(_lin(q[0], q[1], q[3], q[2]) for q in pt) + "}"


def g_pl_sistem_pilih(p):
    """The system whose region is shaded (p.pt), as a choice. Wrong: the first line's sign flipped (M19), x ≥ 0 and
    y ≥ 0 left out (M21), the x and y coefficients of the first line with unequal ones swapped (M16)."""
    pt = [list(q) for q in p["pt"]]
    lines = [i for i, q in enumerate(pt) if not _axis(q)]
    i = lines[int(p.get("balik", 0))]
    flip = [q[:] for q in pt]
    flip[i][2] = _FLIP[flip[i][2]]
    noax = [q for q in pt if not _axis(q)]
    swap = [q[:] for q in pt]
    j = next(k for k in lines if _fr(pt[k][0]) != _fr(pt[k][1]))
    swap[j][0], swap[j][1] = swap[j][1], swap[j][0]
    return _choice([(_sistem(pt), None), (_sistem(flip), "M19"), (_sistem(noax), "M21"), (_sistem(swap), "M16")], int(p.get("pos", 0)))


def g_pl_nomor(p):
    """Which labelled region (p.label [{di, teks}]) is the solution set of p.pt: exactly one label inside. A label in a
    region that fails one inequality is keyed to M19."""
    labels = p["label"]
    fails = [sum(not _holds(q, _fr(l["di"][0]), _fr(l["di"][1])) for q in p["pt"]) for l in labels]
    if fails.count(0) != 1:
        raise ValueError("exactly one label must lie in the region")
    return {"opsi": [l["teks"] for l in labels], "kunci": fails.index(0),
            "salah": {str(i): ("M19" if f == 1 else "M20") for i, f in enumerate(fails) if f}}


def _pojok(pt):
    """Corner points of the region {p.pt}: feasible meets of every pair of boundary lines, ordered by angle from the X axis."""
    import math
    out = []
    for i in range(len(pt)):
        for j in range(i + 1, len(pt)):
            m = _meet(pt[i], pt[j])
            if m and all(_holds(q, *m) for q in pt) and m not in out:
                out.append(m)
    return sorted(out, key=lambda m: (math.atan2(m[1], m[0]) if m != (0, 0) else -1, m[0]))


def _optimum(p):
    pt, (fx, fy) = p["pt"], [_fr(v) for v in p["f"]]
    corners = [c for c in _pojok(pt) if p.get("nol", False) or c != (0, 0)]
    vals = [fx * x + fy * y for x, y in corners]
    best = max(vals) if p["cari"] == "maks" else min(vals)
    worst = min(vals) if p["cari"] == "maks" else max(vals)
    return corners, vals, best, worst


def g_pl_optimum_tahap(p):
    """Steps: f = fx·x + fy·y at each corner of the region (except (0, 0) unless p.nol), then the maximum or minimum."""
    corners, vals, best, worst = _optimum(p)
    meet = _meet(*[q for q in p["pt"] if not _axis(q)][:2])
    steps = [{"kunci": _fnum(v)} for v in vals]
    steps.append({"kunci": _fnum(best), "salah": _salf((_sv(worst), "M23"), avoid=[_sv(best)])})
    return {"langkah": steps}


def g_pl_optimum(p):
    """Maximum or minimum of f over the region. Wrong: the other extreme, and the value at the meeting point of the two
    lines when that is not the optimum (M23)."""
    corners, vals, best, worst = _optimum(p)
    lines = [q for q in p["pt"] if not _axis(q)]
    pairs = [(_fnum(worst), "M23")]
    if len(lines) >= 2:
        m = _meet(lines[0], lines[1])
        if m:
            fx, fy = [_fr(v) for v in p["f"]]
            pairs.append((_fnum(fx * m[0] + fy * m[1]), "M23"))
    return {"kunci": _fnum(best), "salah": _salf(*pairs, avoid=[_sv(best)])}


def g_pl_model(p):
    """The model of a story, as a choice. p.kendala = [[a, b, op, c], ...] in the story's own numbers (reduced here);
    x ≥ 0 and y ≥ 0 are added. Wrong: the x and y numbers of one constraint swapped (M24), the signs flipped (M22),
    x, y ≥ 0 left out (M21)."""
    rows = [list(_reduce(a, b, c)) + [op] for a, b, op, c in [(q[0], q[1], q[2], q[3]) for q in p["kendala"]]]
    sys_ = lambda rs, ax=True: "{" + "; ".join([_lin(a, b, c, op) for a, b, c, op in rs] + (["x ≥ 0", "y ≥ 0"] if ax else [])) + "}"
    if len(rows) != 2:
        raise ValueError("two constraints expected")
    k = next(i for i, r in enumerate(rows) if r[0] != r[1])
    swapped = [r[:] for r in rows]
    swapped[k][0], swapped[k][1] = rows[k][1], rows[k][0]
    flipped = [[a, b, c, _FLIP[o]] for a, b, c, o in rows]
    return _choice([(sys_(rows), None), (sys_(swapped), "M24"), (sys_(flipped), "M22"), (sys_(rows, False), "M21")], int(p.get("pos", 0)))


def _tidy(fn):
    """Drop empty 'salah' lists, so a variant without keyed mistakes needs no empty field."""
    def run(p):
        out = fn(p)
        if out.get("salah") in ([], {}):
            del out["salah"]
        for st in out.get("langkah", []):
            if st.get("salah") == []:
                del st["salah"]
        return out
    run.__doc__ = fn.__doc__
    return run


GEN.update({k: _tidy(fn) for k, fn in {
    "pk-nilai": g_pk_nilai, "pk-urutan": g_pk_urutan, "kuadrat-terbesar": g_kuadrat_terbesar, "pld": g_pld,
    "nilai-bentuk": g_nilai_bentuk, "pl-titik": g_pl_titik, "pl-letak": g_pl_letak,
    "pk-campur-tahap": g_pk_campur_tahap, "pk-sifat": g_pk_sifat, "pk-negatif": g_pk_negatif, "pk-bertingkat": g_pk_bertingkat,
    "pk-kuasa-tahap": g_pk_kuasa_tahap, "pk-kuasa": g_pk_kuasa, "pk-pecahan": g_pk_pecahan, "pk-gabung": g_pk_gabung,
    "ak-jumlah": g_ak_jumlah, "ak-sederhana": g_ak_sederhana, "ak-rasional-tahap": g_ak_rasional_tahap,
    "ak-rasional": g_ak_rasional, "ak-tunggal": g_ak_tunggal, "ak-kali": g_ak_kali,
    "lg-arti-tahap": g_lg_arti_tahap, "lg-nilai": g_lg_nilai, "lg-numerus": g_lg_numerus, "lg-pecahan": g_lg_pecahan,
    "lg-sifat-tahap": g_lg_sifat_tahap, "lg-tiga": g_lg_tiga, "lg-sifat": g_lg_sifat, "lg-rantai": g_lg_rantai,
    "pl-potong-tahap": g_pl_potong_tahap, "pl-potong": g_pl_potong, "pl-garis": g_pl_garis, "pl-potong-satu": g_pl_potong_satu,
    "pl-sistem-tahap": g_pl_sistem_tahap, "pl-uji-titik": g_pl_uji_titik, "pl-sistem-pilih": g_pl_sistem_pilih,
    "pl-nomor": g_pl_nomor, "pl-optimum-tahap": g_pl_optimum_tahap, "pl-optimum": g_pl_optimum, "pl-model": g_pl_model,
}.items()})


# ---------- Matematika XI: barisan, deret, fungsi (data/jalur/barisan-fungsi.json) ----------
# Misconception ids are those of barisan-fungsi.json. A polynomial is a list of coefficients from the constant up:
# [3, 2] is 2x + 3, [2, -3, 1] is x² − 3x + 2.

def _poly(c, v="x"):
    """Polynomial text: '2x² − 3x + 1'."""
    c = [_fr(k) for k in c]
    out = ""
    for k in range(len(c) - 1, -1, -1):
        a = c[k]
        if not a:
            continue
        mag = abs(a)
        body = ("" if mag == 1 and k else _ft(mag)) + (v if k >= 1 else "") + (_sup(k) if k >= 2 else "")
        out += ("−" if a < 0 else "") + body if not out else (" − " if a < 0 else " + ") + body
    return out or "0"


def _padd(p, q, s=1):
    n = max(len(p), len(q))
    p = [_fr(x) for x in p] + [Fraction(0)] * (n - len(p))
    q = [_fr(x) for x in q] + [Fraction(0)] * (n - len(q))
    out = [a + s * b for a, b in zip(p, q)]
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return out


def _pmul(p, q):
    out = [Fraction(0)] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            out[i + j] += _fr(a) * _fr(b)
    return out


def _pcomp(outer, inner, naive=False):
    """outer(inner(x)). naive: each power of inner taken term by term ((2x + 1)² as 4x² + 1), the error M14."""
    res, pw = [Fraction(0)], [Fraction(1)]
    for k, a in enumerate(outer):
        if k and not naive:
            pw = _pmul(pw, inner)
        if naive and k:
            pw = [Fraction(0)] * (k * (len(inner) - 1) + 1)
            for i, c in enumerate(inner):
                pw[i * k] += _fr(c) ** k
        res = _padd(res, [_fr(a) * x for x in pw])
    return res


def _pval(p, x):
    return sum(_fr(c) * _fr(x) ** k for k, c in enumerate(p))


def _uniq(entries, n=4):
    out, seen = [], set()
    for t, m in entries:
        if t not in seen and len(out) < n:
            out.append((t, m))
            seen.add(t)
    return out


def g_ar_rumus(p):
    """Un of the arithmetic sequence a, a + b, ... as a choice: bn + (a − b). Wrong: bn + a (M01), the difference
    taken backwards (M02), a and b swapped."""
    a, b = int(p["a"]), int(p["b"])
    u = lambda c1, c0: "Uₙ = " + _poly([c0, c1], "n")
    return _choice(_uniq([(u(b, a - b), None), (u(b, a), "M01"), (u(-b, a + b), "M02"), (u(a, b - a), None), (u(b, a + b), "M01")]), int(p.get("pos", 0)))


def g_ar_suku(p):
    """Un = a + (n − 1)b. Wrong: a + nb (M01), the difference backwards (M02)."""
    a, b, n = int(p["a"]), int(p["b"]), int(p["n"])
    key = a + (n - 1) * b
    return {"kunci": key, "salah": _salf((a + n * b, "M01"), (a - (n - 1) * b, "M02"), avoid=[key])}


def _ar_dua(p):
    i, ui, j, uj = int(p["p"]), _fr(p["up"]), int(p["q"]), _fr(p["uq"])
    b = (uj - ui) / (j - i)
    a = ui - (i - 1) * b
    return a, b, ui, uj, i, j


def g_ar_dua_tahap(p):
    """Two terms Up, Uq: steps b = (Uq − Up)/(q − p), a = Up − (p − 1)b, then Un."""
    a, b, ui, uj, i, j = _ar_dua(p)
    n = int(p["n"])
    return {"langkah": [
        {"kunci": _fnum(b), "salah": _salf((uj - ui, "M04"), (ui - uj, "M02"), avoid=[_sv(b)])},
        {"kunci": _fnum(a), "salah": _salf((ui - i * b, "M01"), avoid=[_sv(a)])},
        {"kunci": _fnum(a + (n - 1) * b), "salah": _salf((a + n * b, "M01"), avoid=[_sv(a + (n - 1) * b)])},
    ]}


def g_ar_dua(p):
    """Un from two terms. Wrong: b taken as Uq − Up (M04), Un = a + nb (M01)."""
    a, b, ui, uj, i, j = _ar_dua(p)
    n = int(p["n"])
    key = a + (n - 1) * b
    b2 = uj - ui
    return {"kunci": _fnum(key), "salah": _salf((ui - (i - 1) * b2 + (n - 1) * b2, "M04"), (a + n * b, "M01"), avoid=[_sv(key)])}


def _sn(a, b, n):
    return Fraction(n, 2) * (2 * _fr(a) + (n - 1) * _fr(b))


def g_ar_jumlah(p):
    """Sn of an arithmetic series from a and Up (p.p, p.up) or b. Wrong: n/2 left out (M05), Un given (M10)."""
    a, n = _fr(p["a"]), int(p["n"])
    b = _fr(p["b"]) if "b" in p else (_fr(p["up"]) - a) / (int(p["p"]) - 1)
    key = _sn(a, b, n)
    return {"kunci": _fnum(key), "salah": _salf((2 * key, "M05"), (a + (n - 1) * b, "M10"), avoid=[_sv(key)])}


def g_ar_akhir(p):
    """Last term from Sn = n/2 (a + Un): Un = 2S/n − a. Wrong: S/n − a (M05)."""
    n, s, a = int(p["n"]), _fr(p["s"]), _fr(p["a"])
    key = 2 * s / n - a
    return {"kunci": _fnum(key), "salah": _salf((s / n - a, "M05"), avoid=[_sv(key)])}


def _deret(p):
    a, b, last = _fr(p["a"]), _fr(p["b"]), _fr(p["akhir"])
    n = (last - a) / b + 1
    if n.denominator != 1 or n < 2:
        raise ValueError("the last term is not in the sequence")
    return a, b, last, int(n)


def g_ar_deret_tahap(p):
    """a + (a + b) + ... + last: steps b, the number of terms n = (last − a)/b + 1, the sum n/2 (a + last)."""
    a, b, last, n = _deret(p)
    s = Fraction(n, 2) * (a + last)
    return {"langkah": [
        {"kunci": _fnum(b)},
        {"kunci": n, "salah": _salf((n - 1, "M06"), avoid=[n])},
        {"kunci": _fnum(s), "salah": _salf((Fraction(n - 1, 2) * (a + last), "M06"), (n * (a + last), "M05"), avoid=[_sv(s)])},
    ]}


def g_ar_deret(p):
    """The sum a + ... + last. Wrong: one term too few (M06), n/2 left out (M05)."""
    a, b, last, n = _deret(p)
    s = Fraction(n, 2) * (a + last)
    return {"kunci": _fnum(s), "salah": _salf((Fraction(n - 1, 2) * (a + last), "M06"), (n * (a + last), "M05"), avoid=[_sv(s)])}


def g_geo_rasio(p):
    """Ratio of a geometric sequence p.suku (numbers or [num, den]) as a choice. Wrong: U1/U2 (M07), U2 − U1 (M09)."""
    u = [_fr(x) for x in p["suku"]]
    r = u[1] / u[0]
    for k in range(2, len(u)):
        if u[k] / u[k - 1] != r:
            raise ValueError("not geometric")
    return _choice(_uniq([(_ft(r), None), (_ft(1 / r), "M07"), (_ft(u[1] - u[0]), "M09"), (_ft(-r), None), (_ft(r * r), None)]), int(p.get("pos", 0)))


def g_geo_suku(p):
    """Un = a·r^(n−1) as a choice. Wrong: a·r^n (M08), a·r^(n−2), the ratio inverted (M07)."""
    a, r, n = _fr(p["a"]), _fr(p["r"]), int(p["n"])
    return _choice(_uniq([(_ft(a * r ** (n - 1)), None), (_ft(a * r ** n), "M08"), (_ft(a * r ** (n - 2)), None), (_ft(a / r ** (n - 1)), "M07")]), int(p.get("pos", 0)))


def g_geo_rumus(p):
    """Un formula as a choice: a·r^(n−1). Wrong: a·r^n (M08), the ratio inverted (M07), an arithmetic formula (M09)."""
    a, r = _fr(p["a"]), _fr(p["r"])
    rt = lambda x: f"({_ft(x)})" if x.denominator != 1 or x < 0 else _ft(x)
    d = a * r - a
    return _choice([(f"Uₙ = {_ft(a)} · {rt(r)}ⁿ⁻¹", None), (f"Uₙ = {_ft(a)} · {rt(r)}ⁿ", "M08"), (f"Uₙ = {_ft(a)} · {rt(1 / r)}ⁿ⁻¹", "M07"),
                    ("Uₙ = " + _poly([a - d, d], "n"), "M09")], int(p.get("pos", 0)))


def _geo_dua(p):
    i, ui, j, uj = int(p["p"]), _fr(p["up"]), int(p["q"]), _fr(p["uq"])
    q = uj / ui
    k = j - i
    r = None
    for cand in range(-20, 21):
        if cand and Fraction(cand) ** k == q:
            r = Fraction(cand)
            if cand > 0:
                break
    if r is None:
        raise ValueError("the ratio is not a whole number")
    return r, ui, uj, i, j, q


def g_geo_dua_tahap(p):
    """Two terms Up, Uq of a geometric sequence: steps r (from r^(q−p) = Uq/Up), then Un = Up·r^(n−p)."""
    r, ui, uj, i, j, q = _geo_dua(p)
    n = int(p["n"])
    key = ui * r ** (n - i)
    return {"langkah": [
        {"kunci": _fnum(r), "salah": _salf((q, "M04"), avoid=[_sv(r)])},
        {"kunci": _fnum(key), "salah": _salf((ui * r ** (n - i + 1), "M08"), avoid=[_sv(key)])},
    ]}


def g_geo_dua(p):
    """Un from two terms of a geometric sequence. Wrong: r taken as Uq/Up (M04), one power too many (M08)."""
    r, ui, uj, i, j, q = _geo_dua(p)
    n = int(p["n"])
    key = ui * r ** (n - i)
    return {"kunci": _fnum(key), "salah": _salf((ui * q ** (n - i), "M04"), (ui * r ** (n - i + 1), "M08"), avoid=[_sv(key)])}


def g_geo_jumlah(p):
    """Sn = a(r^n − 1)/(r − 1). Wrong: Un given (M10), the sum of n − 1 terms (M06)."""
    a, r, n = _fr(p["a"]), _fr(p["r"]), int(p["n"])
    s = lambda m: a * (r ** m - 1) / (r - 1)
    return {"kunci": _fnum(s(n)), "salah": _salf((a * r ** (n - 1), "M10"), (s(n - 1), "M06"), avoid=[_sv(s(n))])}


def g_fn_operasi(p):
    """(f + g)(x) or (f − g)(x) as a choice. Wrong for −: only the first term of g negated (M11), f + g (M11);
    for +: the product f·g (M12), f − g."""
    f, g, op = p["f"], p["g"], p["op"]
    if op == "+":
        right = _padd(f, g)
        wrong = [(_poly(_pmul(f, g)), "M12"), (_poly(_padd(f, g, -1)), None), (_poly(_padd(f, [_fr(x) for x in g[:1]] if len(g) > 1 else g, 1)), None)]
    else:
        right = _padd(f, g, -1)
        half = [_fr(x) for x in g[:-1]] + [-_fr(g[-1])]  # only the leading term of g subtracted
        wrong = [(_poly(_padd(f, half)), "M11"), (_poly(_padd(f, g)), "M11"), (_poly(_padd(g, f, -1)), None)]
    return _choice(_uniq([(_poly(right), None)] + wrong), int(p.get("pos", 0)))


def g_fn_kali_nilai(p):
    """(f·g)(x0) = f(x0)·g(x0). Wrong: f(g(x0)) (M12)."""
    f, g, x = p["f"], p["g"], _fr(p["x"])
    key = _pval(f, x) * _pval(g, x)
    return {"kunci": _fnum(key), "salah": _salf((_pval(f, _pval(g, x)), "M12"), avoid=[_sv(key)])}


def _pdiv(num_, den):
    """Exact polynomial division; refuses a remainder."""
    num_ = [_fr(x) for x in num_]
    den = [_fr(x) for x in den]
    q = [Fraction(0)] * (len(num_) - len(den) + 1)
    r = num_[:]
    for k in range(len(q) - 1, -1, -1):
        q[k] = r[k + len(den) - 1] / den[-1]
        for i, d in enumerate(den):
            r[k + i] -= q[k] * d
    if any(r):
        raise ValueError("division leaves a remainder")
    return q


def g_fn_bagi(p):
    """(f/g)(x) simplified, as a choice. Wrong: the wrong factor kept (M15), term by term (M15)."""
    f, g = p["f"], p["g"]
    q = _pdiv(f, g)
    wrong1 = [-q[0], q[1]] if len(q) == 2 else q
    termwise = [_fr(f[0]) / _fr(g[0]), Fraction(0), _fr(f[2]) / _fr(g[1])] if len(f) == 3 and g[0] else None
    entries = [(_poly(q), None), (_poly(wrong1), "M15"), (_poly(g), "M15")]
    if termwise:
        entries.append((_poly(termwise), "M15"))
    entries.append((_poly(_pmul(f, g)), "M12"))
    return _choice(_uniq(entries), int(p.get("pos", 0)))


def g_fn_bagi_nilai(p):
    """(f/g)(x0). Wrong: f(g(x0)) (M12)."""
    f, g, x = p["f"], p["g"], _fr(p["x"])
    key = _pval(f, x) / _pval(g, x)
    return {"kunci": _fnum(key), "salah": _salf((_pval(f, _pval(g, x)), "M12"), avoid=[_sv(key)])}


def _set(xs):
    return "{" + ", ".join(_ft(x) for x in xs) + "}"


def g_fn_hasil(p):
    """Range of f(x) = ax + b on the domain p.A, as a choice. Wrong: the domain itself or the codomain (M19), a(x + b)."""
    a, b, A = _fr(p["a"]), _fr(p["b"]), [_fr(x) for x in p["A"]]
    return _choice([(_set([a * x + b for x in A]), None), (_set(A), "M19"), ("himpunan semua bilangan bulat", "M19"), (_set([a * (x + b) for x in A]), None)], int(p.get("pos", 0)))


def _naive_lin(outer, inner):
    """a·inner + b with a multiplying only the first (leading) term of inner: the error M21."""
    a, b = _fr(outer[1]), _fr(outer[0])
    inn = [_fr(x) for x in inner]
    out = inn[:]
    out[-1] = a * inn[-1]
    out[0] += b
    return out


def g_fn_komposisi(p):
    """(f∘g)(x) (p.urut "fg") or (g∘f)(x) ("gf") as a choice. Wrong: the other order (M13), the product (M12),
    an incomplete substitution (M21 for a linear outer function, M14 for a square)."""
    f, g = [[_fr(x) for x in q] for q in (p["f"], p["g"])]
    outer, inner = (f, g) if p["urut"] == "fg" else (g, f)
    right = _pcomp(outer, inner)
    wrong = [(_poly(_pcomp(inner, outer)), "M13")]
    wrong.append((_poly(_naive_lin(outer, inner)), "M21") if len(outer) == 2 else (_poly(_pcomp(outer, inner, naive=True)), "M14"))
    wrong.append((_poly(_pmul(f, g)), "M12"))
    return _choice(_uniq([(_poly(right), None)] + wrong), int(p.get("pos", 0)))


def g_fn_komp_tahap(p):
    """Steps at x0: g(x0), f(g(x0)), f(x0), g(f(x0))."""
    f, g, x = p["f"], p["g"], _fr(p["x"])
    gx, fx = _pval(g, x), _pval(f, x)
    return {"langkah": [
        {"kunci": _fnum(gx)},
        {"kunci": _fnum(_pval(f, gx)), "salah": _salf((fx * gx, "M12"), (_pval(g, fx), "M13"), avoid=[_sv(_pval(f, gx))])},
        {"kunci": _fnum(fx)},
        {"kunci": _fnum(_pval(g, fx)), "salah": _salf((_pval(f, gx), "M13"), avoid=[_sv(_pval(g, fx))])},
    ]}


def g_fn_cari_dalam(p):
    """f(x) = ax + b and h = f∘g given: g = (h − b)/a, as a choice. Wrong: the sign of b kept (M16), h − f (M20),
    h divided by a only."""
    f, h = [_fr(x) for x in p["f"]], [_fr(x) for x in p["h"]]
    a, b = f[1], f[0]
    right = [(c - (b if k == 0 else 0)) / a for k, c in enumerate(h)]
    sign = [(c + (b if k == 0 else 0)) / a for k, c in enumerate(h)]
    if any(x.denominator != 1 for x in right):
        raise ValueError("g must have whole coefficients")
    return _choice(_uniq([(_poly(right), None), (_poly(sign), "M16"), (_poly(_padd(h, f, -1)), "M20"), (_poly([c / a for c in h]), None)]), int(p.get("pos", 0)))


def g_fn_cari_luar(p):
    """g(x) = ax + b and h = g∘f given: f(x0) = (h(x0) − b)/a. Wrong: h(x0) (M20), the sign of b kept (M16)."""
    g, h, x = [_fr(c) for c in p["g"]], p["h"], _fr(p["x"])
    hx = _pval(h, x)
    key = (hx - g[0]) / g[1]
    return {"kunci": _fnum(key), "salah": _salf((hx, "M20"), ((hx + g[0]) / g[1], "M16"), avoid=[_sv(key)])}


def g_inv_linear(p):
    """Inverse of f(x) = ax + b as a choice: (x − b)/a. Wrong: the sign of b kept (M16), x/a − b (M16), 1/f(x) (M17)."""
    a, b = int(p["a"]), int(p["b"])
    s = lambda c: ("+ " if c >= 0 else "− ") + str(abs(c))
    return _choice([(f"[[x {s(-b)}|{a}]]", None), (f"[[x {s(b)}|{a}]]", "M16"), (f"[[x|{a}]] {s(-b)}", "M16"), (f"[[1|{_poly([b, a])}]]", "M17")], int(p.get("pos", 0)))


def g_inv_nilai(p):
    """f(x) = (ax + b)/c; f⁻¹(y) = (cy − b)/a. Wrong: f(y) (M18), the sign of b kept (M16)."""
    a, b, c, y = (_fr(p[k]) for k in ("a", "b", "c", "y"))
    key = (c * y - b) / a
    return {"kunci": _fnum(key), "salah": _salf(((a * y + b) / c, "M18"), ((c * y + b) / a, "M16"), avoid=[_sv(key)])}


def g_inv_tahap(p):
    """f(x) = ax + b: steps x from y = ax + b at y = y0 (that is f⁻¹(y0)), then the check f(f⁻¹(y0)) = y0."""
    a, b, y = _fr(p["a"]), _fr(p["b"]), _fr(p["y"])
    x = (y - b) / a
    return {"langkah": [
        {"kunci": _fnum(y - b), "salah": _salf((y + b, "M16"), avoid=[_sv(y - b)])},
        {"kunci": _fnum(x), "salah": _salf((a * y + b, "M18"), ((y + b) / a, "M16"), avoid=[_sv(x)])},
        {"kunci": _fnum(y)},
    ]}


GEN.update({k: _tidy(fn) for k, fn in {
    "ar-rumus": g_ar_rumus, "ar-suku": g_ar_suku, "ar-dua-tahap": g_ar_dua_tahap, "ar-dua": g_ar_dua,
    "ar-jumlah": g_ar_jumlah, "ar-akhir": g_ar_akhir, "ar-deret-tahap": g_ar_deret_tahap, "ar-deret": g_ar_deret,
    "geo-rasio": g_geo_rasio, "geo-suku": g_geo_suku, "geo-rumus": g_geo_rumus, "geo-dua-tahap": g_geo_dua_tahap,
    "geo-dua": g_geo_dua, "geo-jumlah": g_geo_jumlah,
    "fn-operasi": g_fn_operasi, "fn-kali-nilai": g_fn_kali_nilai, "fn-bagi": g_fn_bagi, "fn-bagi-nilai": g_fn_bagi_nilai,
    "fn-hasil": g_fn_hasil, "fn-komposisi": g_fn_komposisi, "fn-komp-tahap": g_fn_komp_tahap,
    "fn-cari-dalam": g_fn_cari_dalam, "fn-cari-luar": g_fn_cari_luar,
    "inv-linear": g_inv_linear, "inv-nilai": g_inv_nilai, "inv-tahap": g_inv_tahap,
}.items()})


# ---------- Bahasa Inggris XI: simple present, simple past (data/jalur/inggris-xi.json) ----------
# Misconception ids are those of inggris-xi.json. A verb is given as p.v = [V1, V1-s, V2, V-ing]; p.salah_v2 is a
# wrongly regularised past form (sweeped) when the verb is irregular. The key follows from p.waktu ("kini" for habits,
# facts and schedules, "lampau" for a finished past time) and p.tunggal (a third-person singular subject).

def _en_form(p):
    v1, vs, v2, ving = p["v"]
    if p["waktu"] == "kini":
        return vs if p.get("tunggal") else v1
    if p["waktu"] == "lampau":
        return v2
    raise ValueError(f"unknown waktu {p['waktu']}")


def g_en_kata_kerja(p):
    """The verb form for the blank, as a choice: the right form; wrong agreement (M01/M02), the other tense (M03/M04),
    V-ing without be (M05), a regularised past (M06) or be + V1 (M10); the first four distinct."""
    v1, vs, v2, ving = p["v"]
    right = _en_form(p)
    if p["waktu"] == "kini":
        cands = [(v1 if p.get("tunggal") else vs, "M01" if p.get("tunggal") else "M02"), (v2, "M03"), (ving, "M05"),
                 (("is " if p.get("tunggal") else "are ") + v1, "M10")]
    else:
        cands = [(vs if p.get("tunggal") else v1, "M04"), (ving, "M05")]
        if p.get("salah_v2"):
            cands.append((p["salah_v2"], "M06"))
        cands += [(("was " if p.get("tunggal") else "were ") + v1, "M10"), (v1 if p.get("tunggal") else vs, "M04")]
    entries = [(right, None)] + [(t, m) for t, m in cands if t != right]
    return _choice(_uniq(entries), int(p.get("pos", 0)))


_AUX = ["Do", "Does", "Did", "Is"]


def g_en_bantu(p):
    """The auxiliary that opens a question: Do (I, you, we, they), Does (third-person singular), Did (past). Options are
    fixed; a wrong do-form is M08, Is is M10."""
    k = 2 if p["waktu"] == "lampau" else (1 if p.get("tunggal") else 0)
    return {"opsi": _AUX, "kunci": k, "salah": {str(i): ("M10" if i == 3 else "M08") for i in range(4) if i != k}}


_BE = ["am", "is", "are", "was", "were"]


def g_en_be(p):
    """The form of be for p.subjek ("I", "tunggal" for he/she/it/one person or thing, "jamak" for you/we/they/plural) and
    p.waktu. A wrong past form is M09; a present form in a past sentence M04; a past form in a present one M03."""
    sub, w = p["subjek"], p["waktu"]
    if w == "kini":
        k = {"I": 0, "tunggal": 1, "jamak": 2}[sub]
    else:
        k = 4 if sub == "jamak" else 3
    sal = {}
    for i in range(5):
        if i == k:
            continue
        if w == "lampau":
            sal[str(i)] = "M09" if i >= 3 else "M04"
        else:
            sal[str(i)] = "M03" if i >= 3 else "M09"
    return {"opsi": list(_BE), "kunci": k, "salah": sal}


def g_en_setelah_bantu(p):
    """The verb after do / does / did (in a question or with not) stays V1. Wrong: V1-s (M07), V2 (M07), V-ing (M05)."""
    v1, vs, v2, ving = p["v"]
    return _choice(_uniq([(v1, None), (vs, "M07"), (v2, "M07"), (ving, "M05")]), int(p.get("pos", 0)))


GEN.update({k: _tidy(fn) for k, fn in {
    "en-kata-kerja": g_en_kata_kerja, "en-bantu": g_en_bantu, "en-be": g_en_be, "en-setelah-bantu": g_en_setelah_bantu,
}.items()})


# ---------- Fisika XI: vektor, gerak lurus, Hukum Newton, fluida statis (data/jalur/gaya-fluida.json) ----------
# Misconception ids are those of gaya-fluida.json. g = 10 m/s², ρ air = 1.000 kg/m³, P₀ = 1,0 × 10⁵ Pa. Angles are measured
# from the horizontal (x axis); only angles whose sine or cosine is a clean decimal are used where that value is needed.

GF_G = Decimal(10)
GF_P0 = Decimal(100000)
TOL_GF = 0.01
_TRIG = {0: ("0", "1"), 30: ("0.5", None), 37: ("0.6", "0.8"), 53: ("0.8", "0.6"), 60: (None, "0.5"), 90: ("1", "0")}
_COS = {0: Decimal(1), 60: Decimal("0.5"), 90: Decimal(0), 120: Decimal("-0.5"), 180: Decimal(-1)}


def _trig(sudut, fungsi, exact=True):
    """sin or cos of a table angle; with exact=False an irrational value (sin 60°, cos 30°) is rounded to two decimals."""
    s, c = _TRIG[int(sudut)]
    v = s if fungsi == "sin" else c
    if v is None:
        if exact:
            raise ValueError(f"{fungsi} {sudut}° is not a clean decimal")
        return (Decimal(3).sqrt() / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return Decimal(v)


def _gf_root(x):
    """(value, exact): the root when exact within two decimals, else rounded to two decimals."""
    x = D(x)
    r = x.sqrt()
    q = r.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if q * q == x:
        return (q.to_integral_value() if q == q.to_integral_value() else q.normalize()), True
    return q, False


def _gf_num(x, what):
    return _exact(D(x), what)


def g_gf_pyth(p):
    """Pythagoras: √(a² + b²), or with p.c the other leg √(c² − a²)."""
    if "c" in p:
        c, a = D(p["c"]), D(p["a"])
        key = _root(c * c - a * a, "leg")
        return {"kunci": num(key), "salah": _salah((c - a, "M01"), (c * c - a * a, "M12"), avoid=[key])}
    a, b = D(p["a"]), D(p["b"])
    key = _root(a * a + b * b, "hypotenuse")
    return {"kunci": num(key), "salah": _salah((a + b, "M01"), (a * a + b * b, "M12"), avoid=[key])}


def g_gf_trig(p):
    """k × sin or cos of a table angle; the swapped function is keyed to M03."""
    k, sudut, f = D(p["k"]), int(p["sudut"]), p["fungsi"]
    key = k * _trig(sudut, f)
    other = k * _trig(sudut, "cos" if f == "sin" else "sin", exact=False)
    return {"kunci": num(key), "salah": _salah((other, "M03"), avoid=[key])}


def g_gf_kmjam(p):
    """Speed conversion: p.ke 'ms' (km/jam to m/s, : 3,6) or 'kmjam' (× 3,6). The wrong direction is M29."""
    v = D(p["v"])
    key, wrong = (_gf_num(v / D("3.6"), "m/s"), v * D("3.6")) if p["ke"] == "ms" else (v * D("3.6"), _quot(v, D("3.6")))
    return {"kunci": num(key), "salah": _salah((wrong, "M29"), avoid=[key])}


def g_gf_luas(p):
    """Area p.nilai cm² in m² (× 10⁻⁴); × 10⁻² is M29."""
    v = D(p["nilai"])
    key = v * Decimal("0.0001")
    return {"kunci": num(key), "salah": _salah((v * Decimal("0.01"), "M29"), avoid=[key])}


def g_gf_linear(p):
    """Solve m·a = F − f for a. Wrong: F : m − f (operations in the wrong order), (F + f) : m (sign flipped)."""
    m, F, f = D(p["m"]), D(p["F"]), D(p["f"])
    key = _gf_num((F - f) / m, "a")
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((_quot(F, m) - f, "M31"), (_quot(F + f, m), "M31"), avoid=[key])}


def _gf_net(legs):
    x = sum(D(l[0]) for l in legs)
    y = sum(D(l[1]) for l in legs)
    dist = sum(abs(D(l[0])) + abs(D(l[1])) for l in legs)
    absx = sum(abs(D(l[0])) for l in legs)
    absy = sum(abs(D(l[1])) for l in legs)
    return x, y, dist, absx, absy


def g_gf_rute(p):
    """Route of east/north legs: p.tanya 'perpindahan' (magnitude, exact) or 'jarak'."""
    x, y, dist, ax, ay = _gf_net(p["legs"])
    if p["tanya"] == "jarak":
        mag = _root(x * x + y * y, "displacement")
        return {"kunci": num(dist), "salah": _salah((mag, "M05"), avoid=[dist])}
    key = _root(x * x + y * y, "displacement")
    sal = [(dist, "M05"), (abs(x) + abs(y), "M01")]
    if (ax, ay) != (abs(x), abs(y)):
        m2, _ = _gf_root(ax * ax + ay * ay)
        sal.append((m2, "M02"))
    return {"kunci": num(key), "salah": _salah(*sal, avoid=[key])}


def g_gf_rute_tahap(p):
    """Steps: net east displacement (signed), net north displacement (signed), magnitude."""
    x, y, dist, ax, ay = _gf_net(p["legs"])
    key = _root(x * x + y * y, "displacement")
    return {"langkah": [{"kunci": num(x), "salah": _salah((ax, "M02"), avoid=[x])},
                        {"kunci": num(y), "salah": _salah((ay, "M02"), avoid=[y])},
                        {"kunci": num(key), "salah": _salah((dist, "M05"), (abs(x) + abs(y), "M01"), avoid=[key])}]}


def g_gf_resultan(p):
    """Two forces f1, f2 with angle p.sudut between them (0, 60, 90, 120 or 180°): R² = f1² + f2² + 2 f1 f2 cos θ."""
    f1, f2, th = D(p["f1"]), D(p["f2"]), int(p["sudut"])
    key, exact = _gf_root(f1 * f1 + f2 * f2 + 2 * f1 * f2 * _COS[th])
    sal = []
    if th != 0:
        sal.append((f1 + f2, "M02" if th == 180 else "M01"))
    if th not in (0, 90, 180):
        sal.append((_gf_root(f1 * f1 + f2 * f2)[0], "M01"))
    if th != 180:
        sal.append((abs(f1 - f2), "M02"))
    out = {"kunci": num(key), "salah": _salah(*sal, avoid=[key])}
    if not exact:
        out["toleransi"] = 0.05
    return out


def g_gf_komponen(p):
    """Component of force F at p.sudut above the horizontal along p.sumbu ('x' = F cos θ, 'y' = F sin θ)."""
    F, th = D(p["F"]), int(p["sudut"])
    f, g_ = ("cos", "sin") if p["sumbu"] == "x" else ("sin", "cos")
    key = F * _trig(th, f)
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((F * _trig(th, g_, exact=False), "M03"), (F, "M03"), avoid=[key])}


def g_gf_uraikan_tahap(p):
    """Force F at p.sudut (37° or 53°) plus a horizontal force p.lain (signed): Fx, Fy, Rx, R."""
    F, th, lain = D(p["F"]), int(p["sudut"]), D(p["lain"])
    fx, fy = F * _trig(th, "cos"), F * _trig(th, "sin")
    rx = fx + lain
    key = _root(rx * rx + fy * fy, "resultant")
    return {"langkah": [{"kunci": num(fx), "salah": _salah((fy, "M03"), avoid=[fx])},
                        {"kunci": num(fy), "salah": _salah((fx, "M03"), avoid=[fy])},
                        {"kunci": num(rx), "salah": _salah((fx + abs(lain), "M02"), avoid=[rx])},
                        {"kunci": num(key), "salah": _salah((abs(rx) + fy, "M01"), avoid=[key])}]}


def g_gf_rute_miring(p):
    """p.a east, then p.F at p.sudut from east toward north: magnitude of the displacement."""
    a, F, th = D(p["a"]), D(p["F"]), int(p["sudut"])
    x, y = a + F * _trig(th, "cos"), F * _trig(th, "sin")
    key = _root(x * x + y * y, "displacement")
    xs, ys = a + F * _trig(th, "sin"), F * _trig(th, "cos")
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((a + F, "M01"), (_gf_root(xs * xs + ys * ys)[0], "M03"), avoid=[key])}


def g_gf_glb(p):
    """GLB: p.tanya 's' (from v, t), 'v' (from s, t) or 't' (from s, v)."""
    q = p["tanya"]
    if q == "s":
        v, t = D(p["v"]), D(p["t"])
        return {"kunci": num(v * t), "salah": _salah((_quot(v, t), "M06"), (_quot(t, v), "M06"), avoid=[v * t])}
    if q == "v":
        s, t = D(p["s"]), D(p["t"])
        key = _gf_num(s / t, "v")
        return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((s * t, "M06"), (_quot(t, s), "M06"), avoid=[key])}
    s, v = D(p["s"]), D(p["v"])
    key = _gf_num(s / v, "t")
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((s * v, "M06"), (_quot(v, s), "M06"), avoid=[key])}


def g_gf_papasan(p):
    """Two objects d apart approach each other at va and vb: meeting time."""
    d, va, vb = D(p["d"]), D(p["va"]), D(p["vb"])
    key = _gf_num(d / (va + vb), "meeting time")
    sal = [(_quot(d, abs(va - vb)), "M08")] if va != vb else []
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah(*sal, (_quot(d, va), "M08"), avoid=[key])}


def g_gf_papasan_tahap(p):
    """Steps: closing speed, meeting time, distance covered by A."""
    d, va, vb = D(p["d"]), D(p["va"]), D(p["vb"])
    t = _gf_num(d / (va + vb), "meeting time")
    sal = [(_quot(d, abs(va - vb)), "M08")] if va != vb else []
    return {"langkah": [{"kunci": num(va + vb), "salah": _salah((abs(va - vb), "M08"), avoid=[va + vb])},
                        {"kunci": num(t), "toleransi": TOL_GF, "salah": _salah(*sal, avoid=[t])},
                        {"kunci": num(va * t), "toleransi": TOL_GF}]}


def g_gf_susul(p):
    """A is d behind B, same direction, va > vb: time for A to catch B."""
    d, va, vb = D(p["d"]), D(p["va"]), D(p["vb"])
    if va <= vb:
        raise ValueError("the chaser must be faster")
    key = _gf_num(d / (va - vb), "overtaking time")
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((_quot(d, va + vb), "M09"), (_quot(d, va), "M09"), avoid=[key])}


def g_gf_rata(p):
    """Average speed of two parts: {s1, v1, s2, v2} or {s1, t1, s2, t2}. The mean of the two speeds is M07."""
    s1, s2 = D(p["s1"]), D(p["s2"])
    if "v1" in p:
        v1, v2 = D(p["v1"]), D(p["v2"])
        t1, t2 = s1 / v1, s2 / v2
    else:
        t1, t2 = D(p["t1"]), D(p["t2"])
        v1, v2 = s1 / t1, s2 / t2
    key = _gf_num((s1 + s2) / (t1 + t2), "average speed")
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((_quot(v1 + v2, 2), "M07"), avoid=[key])}


def g_gf_v(p):
    """GLBB v = v0 + a·t. Leaving out v0 is M13."""
    v0, a, t = D(p["v0"]), D(p["a"]), D(p["t"])
    key = v0 + a * t
    return {"kunci": num(key), "salah": _salah((a * t, "M13"), (v0 + a, "M06"), avoid=[key])}


def g_gf_s(p):
    """GLBB s = v0·t + ½·a·t². Wrong: the ½ dropped (M10), final speed × time (M11)."""
    v0, a, t = D(p["v0"]), D(p["a"]), D(p["t"])
    key = v0 * t + a * t * t / 2
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((v0 * t + a * t * t, "M10"), ((v0 + a * t) * t, "M11"), avoid=[key])}


def g_gf_s_tahap(p):
    v0, a, t = D(p["v0"]), D(p["a"]), D(p["t"])
    key = v0 * t + a * t * t / 2
    return {"langkah": [{"kunci": num(v0 * t)},
                        {"kunci": num(a * t * t / 2), "toleransi": TOL_GF, "salah": _salah((a * t * t, "M10"), avoid=[a * t * t / 2])},
                        {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah(((v0 + a * t) * t, "M11"), avoid=[key])}]}


def g_gf_rem(p):
    """Braking from v0 to rest (deceleration as a positive number): p.tanya 'a' from t, 'a_s' from distance s, 's' from a."""
    v0, q = D(p["v0"]), p["tanya"]
    if q == "a":
        t = D(p["t"])
        key = _gf_num(v0 / t, "deceleration")
        return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((v0 * t, "M06"), (_quot(t, v0), "M06"), avoid=[key])}
    if q == "a_s":
        s = D(p["s"])
        key = _gf_num(v0 * v0 / (2 * s), "deceleration")
        return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((_quot(v0 * v0, s), "M10"), avoid=[key])}
    a = D(p["a"])
    key = _gf_num(v0 * v0 / (2 * a), "braking distance")
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((_quot(v0 * v0, a), "M10"), avoid=[key])}


def g_gf_jatuh(p):
    """Free fall from rest: p.tanya 't' (from h), 'v' (from h) or 'h' (from t)."""
    q = p["tanya"]
    if q == "h":
        t = D(p["t"])
        key = GF_G * t * t / 2
        return {"kunci": num(key), "salah": _salah((GF_G * t * t, "M10"), (GF_G * t, "M11"), avoid=[key])}
    h = D(p["h"])
    if q == "t":
        key = _root(2 * h / GF_G, "fall time")
        return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((2 * h / GF_G, "M12"), (_gf_root(h / GF_G)[0], "M10"), avoid=[key])}
    key = _root(2 * GF_G * h, "landing speed")
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((2 * GF_G * h, "M12"), (_gf_root(GF_G * h)[0], "M10"), avoid=[key])}


def g_gf_s_rata(p):
    """Constant acceleration from v0 to v in t: s = ½(v0 + v)·t."""
    v0, v, t = D(p["v0"]), D(p["v"]), D(p["t"])
    key = (v0 + v) * t / 2
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((v * t, "M11"), ((v0 + v) * t, "M10"), avoid=[key])}


def g_gf_newton(p):
    """ΣF = m·a with a pull F and an opposing friction f: p.tanya 'a', or 'F' (the pull needed for acceleration p.a)."""
    m, f = D(p["m"]), D(p.get("f", 0))
    if p["tanya"] == "F":
        a = D(p["a"])
        key = m * a + f
        sal = [(m * a, "M16")] if f else []
        return {"kunci": num(key), "salah": _salah(*sal, (_quot(m, a), "M06"), avoid=[key])}
    F = D(p["F"])
    key = _gf_num((F - f) / m, "a")
    sal = [(_quot(F, m), "M16"), (_quot(F + f, m), "M16")] if f else []
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah(*sal, (_quot(m, F - f), "M06"), avoid=[key])}


def g_gf_newton_tahap(p):
    """Steps: resultant force, acceleration, speed after p.t seconds from rest."""
    m, F, f, t = D(p["m"]), D(p["F"]), D(p["f"]), D(p["t"])
    a = _gf_num((F - f) / m, "a")
    return {"langkah": [{"kunci": num(F - f), "salah": _salah((F + f, "M16"), avoid=[F - f])},
                        {"kunci": num(a), "toleransi": TOL_GF, "salah": _salah((_quot(F, m), "M16"), avoid=[a])},
                        {"kunci": num(a * t), "toleransi": TOL_GF, "salah": _salah((a, "M13"), avoid=[a * t])}]}


def g_gf_berat(p):
    """Weight w = m·g on a body with gravity p.g: p.tanya 'w' or 'm' (from w)."""
    g_ = D(p["g"])
    if p["tanya"] == "w":
        m = D(p["m"])
        return {"kunci": num(m * g_), "salah": _salah((m, "M17"), avoid=[m * g_])}
    w = D(p["w"])
    key = _gf_num(w / g_, "mass")
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((w, "M17"), (w * g_, "M17"), avoid=[key])}


def g_gf_normal(p):
    """Normal force on a floor: weight m·g and a vertical force p.fv (positive = pulling up, negative = pushing down)."""
    m, fv = D(p["m"]), D(p.get("fv", 0))
    key = m * GF_G - fv
    sal = [(m, "M17")]
    if fv:
        sal += [(m * GF_G, "M33"), (m * GF_G + fv, "M33")]
    return {"kunci": num(key), "salah": _salah(*sal, avoid=[key])}


def g_gf_miring(p):
    """Smooth incline at p.sudut: p.tanya 'a' (g sin θ), 'N' (m g cos θ) or 'F' (m g sin θ, the force along the slope)."""
    th, q = int(p["sudut"]), p["tanya"]
    s, c = _trig(th, "sin"), _trig(th, "cos", exact=(q == "N"))
    if q == "a":
        key = GF_G * s
        sal = [(GF_G * _trig(th, "cos", exact=False), "M18"), (GF_G, "M18")]
        if "m" in p:
            sal.append((D(p["m"]) * GF_G * s, "M17"))
        return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah(*sal, avoid=[key])}
    m = D(p["m"])
    if q == "N":
        key = m * GF_G * c
        return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((m * GF_G * s, "M18"), (m * GF_G, "M33"), avoid=[key])}
    key = m * GF_G * s
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((m * GF_G * _trig(th, "cos", exact=False), "M18"), (m * GF_G, "M18"), avoid=[key])}


def g_gf_miring_tahap(p):
    """Steps on a smooth incline (37° or 53°): weight, force along the slope, acceleration, normal force."""
    m, th = D(p["m"]), int(p["sudut"])
    s, c = _trig(th, "sin"), _trig(th, "cos")
    w = m * GF_G
    return {"langkah": [{"kunci": num(w), "salah": _salah((m, "M17"), avoid=[w])},
                        {"kunci": num(w * s), "salah": _salah((w * c, "M18"), avoid=[w * s])},
                        {"kunci": num(GF_G * s), "toleransi": TOL_GF, "salah": _salah((GF_G, "M18"), (w * s, "M17"), avoid=[GF_G * s])},
                        {"kunci": num(w * c), "salah": _salah((w, "M33"), (w * s, "M18"), avoid=[w * c])}]}


def g_gf_tali(p):
    """Tension in a vertical string holding mass m with acceleration p.a (positive = upward): T = m(g + a)."""
    m, a = D(p["m"]), D(p["a"])
    key = m * (GF_G + a)
    return {"kunci": num(key), "salah": _salah((m * GF_G, "M19"), (m * (GF_G - a), "M19"), (m * abs(a), "M19"), avoid=[key])}


def _gf_sistem(p):
    m1, m2, F = D(p["m1"]), D(p["m2"]), D(p["F"])   # m1 is pulled by F, m2 only by the string
    a = _gf_num(F / (m1 + m2), "a")
    return m1, m2, F, a


def g_gf_sistem_tahap(p):
    """Two blocks on a smooth floor, F pulls block 1, the string pulls block 2: total mass, a, T = m2·a."""
    m1, m2, F, a = _gf_sistem(p)
    return {"langkah": [{"kunci": num(m1 + m2)},
                        {"kunci": num(a), "toleransi": TOL_GF, "salah": _salah((_quot(F, m1), "M21"), avoid=[a])},
                        {"kunci": num(m2 * a), "toleransi": TOL_GF, "salah": _salah((F, "M20"), (m1 * a, "M20"), avoid=[m2 * a])}]}


def g_gf_sistem_pg(p):
    """The same system as a choice of 'a and T'."""
    m1, m2, F, a = _gf_sistem(p)
    pair = lambda x, y: f"{fmt(_quot(x, 1))} m/s² dan {fmt(_quot(y, 1))} N"
    entries = [(pair(a, m2 * a), None), (pair(a, m1 * a), "M20"), (pair(a, F), "M20"), (pair(F / m1, F), "M21")]
    return _choice(entries, int(p["posisi"]))


def g_gf_katrol(p):
    """Block m1 on a smooth table pulled over a pulley by hanging block m2: p.tanya 'a' or 'T'."""
    m1, m2 = D(p["m1"]), D(p["m2"])
    a = _gf_num(m2 * GF_G / (m1 + m2), "a")
    if p["tanya"] == "a":
        return {"kunci": num(a), "toleransi": TOL_GF, "salah": _salah((GF_G, "M21"), (_quot(m2 * GF_G, m1), "M21"), avoid=[a])}
    key = m1 * a
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((m2 * GF_G, "M19"), (m2 * a, "M20"), avoid=[key])}


def g_gf_ph(p):
    """Hydrostatic pressure ρ·g·h. Leaving out g (or ρ) is M23."""
    h, rho = D(p["h"]), D(p["rho"])
    key = rho * GF_G * h
    return {"kunci": num(key), "salah": _salah((rho * h, "M23"), (GF_G * h, "M23"), avoid=[key])}


def g_gf_ph_tahap(p):
    """A point p.dasar above the bottom of a pool p.H deep: depth, then ρ·g·h."""
    H, b, rho = D(p["H"]), D(p["dasar"]), D(p["rho"])
    h = H - b
    return {"langkah": [{"kunci": num(h), "salah": _salah((b, "M24"), avoid=[h])},
                        {"kunci": num(rho * GF_G * h), "salah": _salah((rho * GF_G * b, "M24"), (rho * h, "M23"), avoid=[rho * GF_G * h])}]}


def g_gf_ph_mutlak(p):
    """Absolute pressure P₀ + ρ·g·h with P₀ = 100.000 Pa."""
    h, rho = D(p["h"]), D(p["rho"])
    key = GF_P0 + rho * GF_G * h
    return {"kunci": num(key), "salah": _salah((rho * GF_G * h, "M32"), (GF_P0 + rho * h, "M23"), avoid=[key])}


def g_gf_pascal(p):
    """Hydraulic press with areas a1 (small) and a2 (large): p.tanya 'F2' (from p.F1) or 'F1' (from the load p.F2,
    or from a mass p.m with weight m·g)."""
    a1, a2 = D(p["a1"]), D(p["a2"])
    if p["tanya"] == "F2":
        F1 = D(p["F1"])
        key = _gf_num(F1 * a2 / a1, "F2")
        return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((_quot(F1 * a1, a2), "M26"), avoid=[key])}
    sal = []
    if "m" in p:
        m = D(p["m"])
        F2 = m * GF_G
        sal.append((_quot(m * a1, a2), "M17"))
    else:
        F2 = D(p["F2"])
    key = _gf_num(F2 * a1 / a2, "F1")
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((_quot(F2 * a2, a1), "M26"), *sal, avoid=[key])}


def g_gf_pascal_d(p):
    """Hydraulic press with piston diameters d1 (small) and d2 (large): p.tanya 'F2' (from F1) or 'F1' (from F2)."""
    d1, d2 = D(p["d1"]), D(p["d2"])
    r = (d2 / d1) ** 2
    if p["tanya"] == "F2":
        F1 = D(p["F1"])
        key = _gf_num(F1 * r, "F2")
        return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((_quot(F1 * d2, d1), "M27"), (_quot(F1, r), "M26"), avoid=[key])}
    F2 = D(p["F2"])
    key = _gf_num(F2 / r, "F1")
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((_quot(F2 * d1, d2), "M27"), (_quot(F2 * r, 1), "M26"), avoid=[key])}


def g_gf_pascal_tahap(p):
    """Lifting mass m on area a2 by pushing area a1: weight, area ratio a2 : a1, the push F1."""
    m, a1, a2 = D(p["m"]), D(p["a1"]), D(p["a2"])
    w = m * GF_G
    r = _gf_num(a2 / a1, "ratio")
    key = _gf_num(w / r, "F1")
    return {"langkah": [{"kunci": num(w), "salah": _salah((m, "M17"), avoid=[w])},
                        {"kunci": num(r), "toleransi": TOL_GF, "salah": _salah((_quot(a1, a2), "M26"), avoid=[r])},
                        {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((w * r, "M26"), avoid=[key])}]}


def g_gf_fa(p):
    """Buoyant force ρf·g·V on a fully submerged body. p.V in m³, or p.cm3 in cm³ (× 10⁻⁶). With p.rho_b the body's
    density is given as a distractor (M28)."""
    rho = D(p["rho_f"])
    sal = []
    if "cm3" in p:
        Vc = D(p["cm3"])
        V = Vc * Decimal("0.000001")
        sal.append((rho * GF_G * Vc, "M29"))
    else:
        V = D(p["V"])
    key = _gf_num(rho * GF_G * V, "buoyant force")
    sal.append((_quot(rho * V, 1), "M23"))
    if "rho_b" in p:
        sal.append((_quot(D(p["rho_b"]) * GF_G * V, 1), "M28"))
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah(*sal, avoid=[key])}


def g_gf_semu(p):
    """Weight in air p.w and apparent weight in water p.ws: p.tanya 'FA', 'ws' (from w and p.fa) or 'V' (in liter)."""
    q, w = p["tanya"], D(p["w"])
    if q == "ws":
        fa = D(p["fa"])
        key = w - fa
        return {"kunci": num(key), "salah": _salah((fa, "M30"), (w + fa, "M30"), avoid=[key])}
    ws = D(p["ws"])
    fa = w - ws
    if q == "FA":
        return {"kunci": num(fa), "salah": _salah((ws, "M30"), (w + ws, "M30"), avoid=[fa])}
    rho = D(p.get("rho_f", 1000))
    key = _gf_num(fa / (rho * GF_G) * 1000, "volume")   # in liter (1 liter = 10⁻³ m³)
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah((ws / (rho * GF_G) * 1000, "M30"), (fa / (rho * GF_G), "M29"), avoid=[key])}


def g_gf_arch_tahap(p):
    """Spring scale in air p.w and fully in water p.ws: buoyant force, volume (in liter), density of the body."""
    w, ws = D(p["w"]), D(p["ws"])
    fa = w - ws
    V = fa / (1000 * GF_G)                 # m³
    liter = V * 1000
    rho = _gf_num((w / GF_G) / V, "density")
    return {"langkah": [{"kunci": num(fa), "salah": _salah((ws, "M30"), avoid=[fa])},
                        {"kunci": num(liter), "toleransi": TOL_GF, "salah": _salah((ws / GF_G, "M30"), avoid=[liter])},
                        {"kunci": num(rho), "salah": _salah((_quot(w / V, 1), "M17"), avoid=[rho])}]}


def g_gf_apung(p):
    """Floating body: percent of its volume p.tanya 'celup' (under the surface) or 'atas' (above)."""
    rb, rf = D(p["rho_b"]), D(p["rho_f"])
    celup = _gf_num(rb / rf * 100, "percent")
    key = celup if p["tanya"] == "celup" else 100 - celup
    inv = _quot(rf / rb * 100, 1)
    sal = [(inv, "M28")] if p["tanya"] == "celup" else [(celup, "M28")]
    return {"kunci": num(key), "toleransi": TOL_GF, "salah": _salah(*sal, avoid=[key])}


def g_gf_tka_dongkrak(p):
    """Smallest push on the small piston (diameter d1) to lift mass m on the large piston (diameter d2), as a choice."""
    m, d1, d2 = D(p["m"]), D(p["d1"]), D(p["d2"])
    w = m * GF_G
    r = (d2 / d1) ** 2
    N = lambda x: fmt(_quot(x, 1)) + " N"
    entries = [(N(w / r), None), (N(w * d1 / d2), "M27"), (N(m / r), "M17"), (N(w * r), "M26"), (N(w), "M26")]
    return _choice(entries, int(p["posisi"]))


def g_gf_tka_rem(p):
    """Tepat / Tidak Tepat: does each case [v0, reaction time, braking force, mass] stop within p.jarak?
    Stopping distance = v0·t + v0² : (2·F/m)."""
    lim = D(p["jarak"])
    out = []
    for v0, tr, F, m in p["pilihan"]:
        v0, tr, F, m = D(v0), D(tr), D(F), D(m)
        d = v0 * tr + v0 * v0 * m / (2 * F)
        if d == lim:
            raise ValueError("a stopping distance equal to the limit is ambiguous")
        out.append(d < lim)
    return {"kunci": out}


def g_gf_tka_kapal(p):
    """A ship sails from water of density rho1 into water of density rho2 (less dense): what changes, as a choice."""
    r1, r2 = D(p["rho1"]), D(p["rho2"])
    if r2 >= r1:
        raise ValueError("the second water must be less dense")
    pct = _gf_num((r1 / r2 - 1) * 100, "percent")
    entries = [(f"Gaya ke atas tetap sama, tetapi volume bagian kapal yang tercelup bertambah {fmt(pct)}%.", None),
               ("Gaya ke atas berkurang, sehingga kapal tenggelam.", "M28"),
               (f"Gaya ke atas tetap sama, dan volume bagian yang tercelup berkurang {fmt(pct)}%.", "M28"),
               ("Gaya ke atas berkurang, tetapi volume bagian yang tercelup tetap.", "M28")]
    return _choice(entries, int(p["posisi"]))


GEN.update({k: _tidy(fn) for k, fn in {
    "gf-pyth": g_gf_pyth, "gf-trig": g_gf_trig, "gf-kmjam": g_gf_kmjam, "gf-luas": g_gf_luas, "gf-linear": g_gf_linear,
    "gf-rute": g_gf_rute, "gf-rute-tahap": g_gf_rute_tahap, "gf-resultan": g_gf_resultan, "gf-komponen": g_gf_komponen,
    "gf-uraikan-tahap": g_gf_uraikan_tahap, "gf-rute-miring": g_gf_rute_miring,
    "gf-glb": g_gf_glb, "gf-papasan": g_gf_papasan, "gf-papasan-tahap": g_gf_papasan_tahap, "gf-susul": g_gf_susul, "gf-rata": g_gf_rata,
    "gf-v": g_gf_v, "gf-s": g_gf_s, "gf-s-tahap": g_gf_s_tahap, "gf-rem": g_gf_rem, "gf-jatuh": g_gf_jatuh, "gf-s-rata": g_gf_s_rata,
    "gf-newton": g_gf_newton, "gf-newton-tahap": g_gf_newton_tahap, "gf-berat": g_gf_berat, "gf-normal": g_gf_normal,
    "gf-miring": g_gf_miring, "gf-miring-tahap": g_gf_miring_tahap, "gf-tali": g_gf_tali,
    "gf-sistem-tahap": g_gf_sistem_tahap, "gf-sistem-pg": g_gf_sistem_pg, "gf-katrol": g_gf_katrol,
    "gf-ph": g_gf_ph, "gf-ph-tahap": g_gf_ph_tahap, "gf-ph-mutlak": g_gf_ph_mutlak,
    "gf-pascal": g_gf_pascal, "gf-pascal-d": g_gf_pascal_d, "gf-pascal-tahap": g_gf_pascal_tahap,
    "gf-fa": g_gf_fa, "gf-semu": g_gf_semu, "gf-arch-tahap": g_gf_arch_tahap, "gf-apung": g_gf_apung,
    "gf-tka-dongkrak": g_gf_tka_dongkrak, "gf-tka-rem": g_gf_tka_rem, "gf-tka-kapal": g_gf_tka_kapal,
}.items()})


# ---------- chemistry: atoms, configurations, periodic table (data/jalur/atom-periodik.json) ----------
# Electrons fill subshells in Aufbau order (1s 2s 2p 3s 3p 4s 3d 4p 5s 4d 5p). In an orbital box diagram m runs from
# −l (left) to +l (right); Hund: one electron per orbital first, spin +½, then the second electron of each orbital, spin −½.
# Atoms whose real configuration breaks Aufbau (Cr, Cu and some of period 5) are refused, so no key depends on an exception.

KM_ORDER = ((1, 0), (2, 0), (2, 1), (3, 0), (3, 1), (4, 0), (3, 2), (4, 1), (5, 0), (4, 2), (5, 1))
KM_SUB = "spdf"
KM_EXCEPT = {24, 29, 41, 42, 44, 45, 46, 47}
KM_ROMAN = ("", "I", "II", "III", "IV", "V", "VI", "VII", "VIII")
HALF = "½"


def _km_fill(z, order=KM_ORDER, cap=None):
    """[(n, l, electrons)] for z electrons filled in the given subshell order."""
    if not 1 <= z <= 54:
        raise ValueError(f"atomic number {z} out of range 1-54")
    out, left = [], z
    for n, l in order:
        if left <= 0:
            break
        c = min(left, 2 * (2 * l + 1))
        out.append((n, l, c))
        left -= c
    return out


def _km_check(z):
    if z in KM_EXCEPT:
        raise ValueError(f"Z = {z} breaks the Aufbau order; not used")


def km_text(cfg):
    """'1s² 2s² 2p⁶' from [(n, l, c)]."""
    return " ".join(f"{n}{KM_SUB[l]}{str(c).translate(SUP)}" for n, l, c in cfg)


def km_konfig(z):
    _km_check(z)
    return _km_fill(z)


def km_kulit(z):
    """Electrons per shell (K, L, M, ...) from the subshell configuration."""
    cfg = km_konfig(z)
    shells = [0] * max(n for n, _, _ in cfg)
    for n, _, c in cfg:
        shells[n - 1] += c
    return shells


def km_letak(z):
    """(golongan number, 'A' or 'B', periode, blok)."""
    cfg = km_konfig(z)
    top = max(n for n, _, _ in cfg)
    n, l, _ = cfg[-1]
    if l == 2:
        e = sum(c for nn, ll, c in cfg if (nn == top and ll == 0) or (nn == n and ll == 2))
        num = {11: 1, 12: 2}.get(e, min(e, 8))
        return num, "B", top, "d"
    e = sum(c for nn, _, c in cfg if nn == top)
    return (8 if z == 2 else e), "A", top, KM_SUB[l]


def km_gol_text(num, ab, per):
    return f"golongan {KM_ROMAN[num]}{ab}, periode {per}"


def km_qn(z):
    """Quantum numbers (n, l, m, s) of the last electron; s is +1 for +½ and −1 for −½."""
    n, l, c = km_konfig(z)[-1]
    k = 2 * l + 1
    return (n, l, -l + c - 1, 1) if c <= k else (n, l, -l + c - k - 1, -1)


def km_qn_text(n, l, m, s):
    return f"n = {n}, l = {l}, m = {fmt(m)}, s = {'+' if s > 0 else '−'}{HALF}"


def km_dari_qn(n, l, m, s, check=True):
    """Atomic number whose last electron has (n, l, m, s); check=False allows an Aufbau exception (for distractors)."""
    if not (n >= 1 and 0 <= l < n and -l <= m <= l and s in (1, -1)):
        raise ValueError(f"impossible quantum numbers {(n, l, m, s)}")
    before = 0
    for nn, ll in KM_ORDER:
        if (nn, ll) == (n, l):
            z = before + (m + l + 1) + (0 if s > 0 else 2 * l + 1)
            if check:
                _km_check(z)
            return z
        before += 2 * (2 * ll + 1)
    raise ValueError(f"subshell {n}{KM_SUB[l]} not in the Aufbau list")


def g_km_partikel(p):
    """Particles of an atom or ion ^A_Z X^q: p {Z, A, q (default 0), tanya: p | n | e | A}.
    For tanya A the stem gives the neutrons and electrons, so the proton count comes from e + q."""
    z, a, q, t = int(p["Z"]), int(p["A"]), int(p.get("q", 0)), p["tanya"]
    n, e = a - z, z - q
    if n < 0 or e < 0:
        raise ValueError("negative particle count")
    if t == "p":
        return {"kunci": z, "satuan": "proton", "salah": _salah((a, "M11"), (n, "M12"), avoid=[z])}
    if t == "n":
        return {"kunci": n, "satuan": "neutron", "salah": _salah((a, "M07"), (a + z, "M08"), avoid=[n])}
    if t == "e":
        pairs = [(z, "M09"), (z + q, "M10")] if q else []
        return {"kunci": e, "satuan": "elektron", "salah": _salah(*pairs, (n, "M12"), avoid=[e])}
    if t == "A":
        pairs = [(n + e, "M09")] if q else []
        return {"kunci": a, "satuan": "(tanpa satuan)", "salah": _salah(*pairs, (n, "M07"), (abs(n - z), "M08"), avoid=[a])}
    raise ValueError(f"unknown tanya {t}")


def _km_naive(z, cap):
    """Shell filling a student might use: every shell takes up to cap(n) electrons in turn."""
    out, left, n = [], z, 1
    while left > 0:
        c = min(left, cap(n))
        out.append(c)
        left -= c
        n += 1
    return out


def g_km_kulit(p):
    """Electrons per shell of a main-group atom: p {Z, tanya: valensi | kulit}."""
    z = int(p["Z"])
    if km_letak(z)[1] != "A":
        raise ValueError("valence electrons are asked for main-group atoms only")
    shells = km_kulit(z)
    val = 2 if z == 2 else shells[-1]
    m15 = _km_naive(z, lambda n: 2 * n * n)[-1]
    m13 = _km_naive(z, lambda n: 2 if n == 1 else 8)[-1]
    if p["tanya"] == "valensi":
        return {"kunci": val, "satuan": "elektron", "salah": _salah((len(shells), "M14"), (m15, "M15"), (m13, "M13"), avoid=[val])}
    if p["tanya"] == "kulit":
        return {"kunci": len(shells), "satuan": "kulit", "salah": _salah((val, "M14"), avoid=[len(shells)])}
    raise ValueError(f"unknown tanya {p['tanya']}")


def g_km_kulit_pg(p):
    """Shell configuration as a choice: p {Z, posisi}. Wrong: filling shell M to 18 first, capping every shell at 8,
    one electron too many."""
    z = int(p["Z"])
    show = lambda s: " ".join(map(str, s))
    entries = [(show(km_kulit(z)), None)]
    for s, m in ((_km_naive(z, lambda n: 2 * n * n), "M15"), (_km_naive(z, lambda n: 2 if n == 1 else 8), "M13"),
                 (km_kulit(z + 1) if z + 1 not in KM_EXCEPT else km_kulit(z - 1), "M17"), (km_kulit(z - 1), "M17")):
        if show(s) not in [t for t, _ in entries] and len(entries) < 4:
            entries.append((show(s), m))
    return _choice(entries, p["posisi"])


def g_km_kapasitas(p):
    """Capacity: p {tanya: kulit (n) | orbital (l) | elektron (l)}."""
    t = p["tanya"]
    if t == "kulit":
        n = int(p["n"])
        return {"kunci": 2 * n * n, "satuan": "elektron", "salah": _salah((n * n, "M13"), (2 * n, "M13"), (8, "M13"), avoid=[2 * n * n])}
    l = int(p["l"])
    if t == "orbital":
        return {"kunci": 2 * l + 1, "satuan": "orbital", "salah": _salah((2 * (2 * l + 1), "M23"), avoid=[2 * l + 1])}
    if t == "elektron":
        return {"kunci": 2 * (2 * l + 1), "satuan": "elektron", "salah": _salah((2 * l + 1, "M23"), avoid=[2 * (2 * l + 1)])}
    raise ValueError(f"unknown tanya {t}")


def g_km_konfig(p):
    """Subshell configuration as a choice: p {Z, posisi}. Wrong: 3d filled before 4s, one electron more or less."""
    z = int(p["Z"])
    entries = [(km_text(km_konfig(z)), None)]
    norder = sorted(KM_ORDER, key=lambda nl: nl)
    cands = [(km_text(_km_fill(z, norder)), "M16"), (km_text(_km_fill(z + 1)), "M17"), (km_text(_km_fill(z - 1)), "M17"),
             (km_text(_km_fill(z + 2)), "M17")]
    for t, m in cands:
        if t not in [e for e, _ in entries] and len(entries) < 4:
            entries.append((t, m))
    return _choice(entries, p["posisi"])


def g_km_kuantum(p):
    """Quantum numbers of the last electron as a choice: p {Z, posisi}."""
    n, l, m, s = km_qn(int(p["Z"]))
    entries = [(km_qn_text(n, l, m, s), None)]
    cands = [((n, l, m, -s), "M19")]
    if m:
        cands.append(((n, l, -m, s), "M20"))
    if l == 2:
        cands.append(((n + 1, l, m, s), "M21"))
    cands.append(((n, n, m, s), "M22"))
    for q, mid in cands:
        t = km_qn_text(*q)
        if t not in [e for e, _ in entries] and len(entries) < 4:
            entries.append((t, mid))
    return _choice(entries, p["posisi"])


def g_km_dari_kuantum(p):
    """Atomic number from the last electron's quantum numbers: p {n, l, m, s (1 or −1)}."""
    n, l, m, s = int(p["n"]), int(p["l"]), int(p["m"]), int(p["s"])
    z = km_dari_qn(n, l, m, s)
    pairs = [(km_dari_qn(n, l, m, -s, False), "M19")]
    if m:
        pairs.append((km_dari_qn(n, l, -m, s, False), "M20"))
    return {"kunci": z, "satuan": "(tanpa satuan)", "salah": _salah(*pairs, avoid=[z])}


def g_km_letak(p):
    """Golongan and periode as a choice: p {Z, posisi}."""
    num, ab, per, _ = km_letak(int(p["Z"]))
    entries = [(km_gol_text(num, ab, per), None)]
    other = "B" if ab == "A" else "A"
    cands = [(km_gol_text(num, other, per), "M25")]
    if num != per and num <= 7:
        cands.append((km_gol_text(per, ab, num), "M24"))
    if ab == "B":
        cands.append((km_gol_text(2, "A", per), "M26"))
        cands.append((km_gol_text(num, ab, per - 1), "M30"))
    else:
        cfg = km_konfig(int(p["Z"]))
        if cfg[-1][1] == 1 and cfg[-1][2] != num:
            cands.append((km_gol_text(cfg[-1][2], "A", per), "M26"))
        cands.append((km_gol_text(num, ab, per + 1), None))
    for t, m in cands:
        if t not in [e for e, _ in entries] and len(entries) < 4:
            entries.append((t, m))
    return _choice(entries, p["posisi"])


def _km_atoms(formula):
    """Atom counts of a formula with parentheses: 'Al2(SO4)3' -> {'Al': 2, 'S': 3, 'O': 12}."""
    stack, i = [{}], 0
    while i < len(formula):
        ch = formula[i]
        if ch == "(":
            stack.append({})
            i += 1
        elif ch == ")":
            j = i + 1
            while j < len(formula) and formula[j].isdigit():
                j += 1
            k = int(formula[i + 1:j] or 1)
            inner = stack.pop()
            for el, c in inner.items():
                stack[-1][el] = stack[-1].get(el, 0) + c * k
            i = j
        else:
            m = re.match(r"([A-Z][a-z]?)(\d*)", formula[i:])
            if not m:
                raise ValueError(f"cannot read formula {formula}")
            stack[-1][m.group(1)] = stack[-1].get(m.group(1), 0) + int(m.group(2) or 1)
            i += len(m.group(0))
    if len(stack) != 1:
        raise ValueError(f"unbalanced parentheses in {formula}")
    return stack[0]


def g_km_atom_rumus(p):
    """Atoms of one element in koef × formula: p {rumus, unsur, koef (default 1)}. Wrong: an index outside the
    parentheses or the coefficient left out."""
    f, el, k = p["rumus"], p["unsur"], int(p.get("koef", 1))
    full = _km_atoms(f)[el] * k
    flat = _km_atoms(re.sub(r"\)\d+", ")", f)).get(el, 0) * k
    return {"kunci": full, "satuan": "atom", "salah": _salah((flat, "M27"), (full // k, "M27"), avoid=[full])}


GEN.update({k: _tidy(fn) for k, fn in {
    "km-partikel": g_km_partikel, "km-kulit": g_km_kulit, "km-kulit-pg": g_km_kulit_pg, "km-kapasitas": g_km_kapasitas,
    "km-konfig": g_km_konfig, "km-kuantum": g_km_kuantum, "km-dari-kuantum": g_km_dari_kuantum, "km-letak": g_km_letak,
    "km-atom-rumus": g_km_atom_rumus,
}.items()})


# ---------- validation ----------

def load_jalur():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "data/jalur").glob("*.json"))}


def _numeric(x):
    return type(x) in (int, float)


def _check_blocks(blocks, owner, err):
    for blk in blocks or []:
        kinds = [k for k in BLOCKS if k in blk]
        if len(kinds) != 1:
            err(f"{owner} has a block that is not exactly one of {', '.join(BLOCKS)}")
            continue
        kind, val = kinds[0], blk[kinds[0]]
        if kind in ("li", "jebakan") and not (isinstance(val, list) and val):
            err(f"{owner} '{kind}' must be a non-empty list")
        if kind == "tabel" and (not val.get("cols") or any(len(r) != len(val["cols"]) for r in val.get("rows", []))):
            err(f"{owner} table has rows of the wrong length")
        if kind == "contoh" and not (val.get("soal") and val.get("langkah")):
            err(f"{owner} contoh needs 'soal' and 'langkah'")


def _check_salah_list(salah, owner, mis, err):
    if not isinstance(salah, list) or not all(isinstance(s, dict) and _numeric(s.get("nilai")) and s.get("m") in mis
                                              for s in salah):
        err(f"{owner} salah must be a list of {{nilai, m}} with known misconception ids")


def _check_variant(it, v, owner, mis, err):
    fmt_ = it["format"]
    if not v.get("soal"):
        err(f"{owner} missing 'soal'")
    if not (isinstance(v.get("pembahasan"), list) and v["pembahasan"]):
        err(f"{owner} needs 'pembahasan' as a non-empty list of steps")
    kunci, opsi = v.get("kunci"), v.get("opsi")
    if fmt_ == "isian":
        if not _numeric(kunci) or not v.get("satuan"):
            err(f"{owner} isian needs a numeric 'kunci' and a 'satuan'")
        if "toleransi" in v and not (_numeric(v["toleransi"]) and v["toleransi"] > 0):
            err(f"{owner} toleransi must be a positive number")
        if "salah" in v:
            _check_salah_list(v["salah"], owner, mis, err)
    elif fmt_ == "bertahap-pg":
        steps = v.get("langkah")
        if not (isinstance(steps, list) and steps):
            err(f"{owner} bertahap-pg needs 'langkah'")
            return
        for i, st in enumerate(steps, 1):
            opsi = st.get("opsi")
            if not st.get("teks") or not (isinstance(opsi, list) and len(opsi) >= 2 and all(isinstance(o, str) and o.strip() for o in opsi)):
                err(f"{owner} langkah {i} needs 'teks' and at least two options")
                continue
            if len(set(opsi)) != len(opsi):
                err(f"{owner} langkah {i} has duplicate options")
            if not (type(st.get("kunci")) is int and 0 <= st["kunci"] < len(opsi)):
                err(f"{owner} langkah {i} kunci must be the index of one option")
            sal = st.get("salah", {})
            if not isinstance(sal, dict) or not all(k.isdigit() and int(k) < len(opsi) and int(k) != st.get("kunci") and m in mis for k, m in sal.items()):
                err(f"{owner} langkah {i} salah must map wrong option indexes to known misconception ids")
    elif fmt_ == "bertahap":
        steps = v.get("langkah")
        if not (isinstance(steps, list) and steps):
            err(f"{owner} bertahap needs 'langkah'")
            return
        for i, st in enumerate(steps, 1):
            if not st.get("teks") or not _numeric(st.get("kunci")):
                err(f"{owner} langkah {i} needs 'teks' and a numeric 'kunci'")
            if "salah" in st:
                _check_salah_list(st["salah"], f"{owner} langkah {i}", mis, err)
    else:
        if not isinstance(opsi, list) or len(opsi) < 2 or not all(isinstance(o, str) and o.strip() for o in opsi):
            err(f"{owner} needs at least two non-empty options")
            return
        k = len(opsi)
        if fmt_ == "pilihan-ganda" and not (type(kunci) is int and 0 <= kunci < k):
            err(f"{owner} kunci must be the index of one option")
        if fmt_ == "pilihan-ganda-kompleks" and not (isinstance(kunci, list) and kunci and kunci == sorted(set(kunci))
                                                     and all(type(x) is int and 0 <= x < k for x in kunci)):
            err(f"{owner} kunci must be a sorted list of option indexes")
        if fmt_ == "benar-salah":
            if not (isinstance(kunci, list) and len(kunci) == k and all(isinstance(x, bool) for x in kunci)):
                err(f"{owner} kunci must be one true/false per statement")
            if not (isinstance(it.get("kolom"), list) and len(it["kolom"]) == 2):
                err(f"{owner} benar-salah needs 'kolom' with two headings")
        if "salah" in v:
            sal = v["salah"]
            right = set(kunci) if isinstance(kunci, list) else {kunci}
            if not isinstance(sal, dict) or not all(
                    k_.isdigit() and int(k_) < k and int(k_) not in right and m in mis for k_, m in sal.items()):
                err(f"{owner} salah must map wrong option indexes to known misconception ids")


def _check_generated(it, v, owner, err):
    try:
        expected = GEN[it["gen"]](v.get("p") or {})
    except Exception as exc:  # a generator refusing its parameters is a data error
        err(f"{owner} generator {it['gen']} failed: {exc}")
        return
    for key in CHECKED:
        if key in expected and v.get(key) != expected[key]:
            err(f"{owner} {key} {v.get(key)!r} differs from generator {it['gen']}: {expected[key]!r}")
    if "langkah" in expected:
        steps = v.get("langkah") or []
        if len(steps) != len(expected["langkah"]):
            err(f"{owner} has {len(steps)} steps; generator {it['gen']} makes {len(expected['langkah'])}")
            return
        for i, (got, want) in enumerate(zip(steps, expected["langkah"]), 1):
            for key in ("kunci", "salah", "toleransi"):
                if key in want and got.get(key) != want[key]:
                    err(f"{owner} langkah {i} {key} {got.get(key)!r} differs from generator {it['gen']}: {want[key]!r}")


def validate_jalur(name, doc, maps, tka_types):
    """Every problem in one learning path that stops the build (specs/jalur-spec.md 6)."""
    errors = []
    where = f"data/jalur/{name}.json"

    def err(msg):
        errors.append(f"{where}: {msg}")

    for key in ("id", "kode", "subject", "title", "lead", "prasyarat", "unit", "akhir", "soal", "miskonsepsi"):
        if not doc.get(key):
            err(f"missing '{key}'")
    if errors:
        return errors
    if doc["id"] != name:
        err(f"id '{doc['id']}' must match the file name")
    kode = doc["kode"]
    if not re.fullmatch(r"[A-Z]{2,5}", kode):
        err(f"kode '{kode}' must be 2-5 uppercase letters")
    if doc.get("status", "pilot") not in STATUSES:
        err(f"status '{doc['status']}' must be one of {', '.join(STATUSES)}")
    codes = None
    if doc.get("map"):
        if doc["map"] not in maps:
            err(f"map '{doc['map']}' is not a file in data/maps/")
        else:
            codes = {t["code"] for d in maps[doc["map"]]["domains"] for t in d["topics"]}
    mis = doc["miskonsepsi"]
    for mid, m in mis.items():
        if not re.fullmatch(r"M\d{2}", mid) or not (m.get("judul") and m.get("teks")):
            err(f"miskonsepsi {mid} needs an id like M01, a 'judul' and a 'teks'")

    items = {}
    for it in doc["soal"]:
        sid = it.get("id", "?")
        if not re.fullmatch(re.escape(kode) + r"-\d{3}", sid):
            err(f"{sid} must look like {kode}-NNN")
        if sid in items:
            err(f"duplicate id {sid}")
        items[sid] = it
        if it.get("format") not in FORMATS:
            err(f"{sid} format must be one of {', '.join(FORMATS)}")
            continue
        if codes is not None and it.get("simpul") and it["simpul"] not in codes:
            err(f"{sid} refers to unknown topic {it['simpul']}")
        hints = it.get("bantuan")
        if not (isinstance(hints, list) and 1 <= len(hints) <= 2 and all(isinstance(h, str) and h for h in hints)):
            err(f"{sid} needs 'bantuan': one or two hints")
        if not (isinstance(it.get("varian"), list) and it["varian"]):
            err(f"{sid} needs at least one variant")
            continue
        if it.get("gen") and it["gen"] not in GEN:
            err(f"{sid} unknown generator '{it['gen']}'")
        figs = it.get("fig")
        figs = [figs] if isinstance(figs, str) else (figs or [])
        for f in figs:
            jenis = f if isinstance(f, str) else f.get("jenis")
            if jenis not in FIGURES:
                err(f"{sid} unknown figure '{jenis}'")
        for n, v in enumerate(it["varian"], 1):
            owner = f"{sid} varian {n}"
            _check_variant(it, v, owner, mis, err)
            if (it.get("gen") in GEN or figs) and not isinstance(v.get("p"), dict):
                err(f"{owner} needs parameters 'p'")
            elif it.get("gen") in GEN:
                _check_generated(it, v, owner, err)
        if "tka" in it:
            t = tka_types.get(it["tka"].get("tipe"))
            if not t:
                err(f"{sid} unknown TKA tipe '{it['tka'].get('tipe')}'")
            else:
                if it["format"] not in t["format"]:
                    err(f"{sid} format {it['format']} not allowed for {t['kode']}")
                acuan = it["tka"].get("acuan", [])
                if not acuan or not set(acuan) <= set(t["contoh"]):
                    err(f"{sid} acuan must list transcribed examples of {t['kode']}")

    def ref(sid, owner, practice=False):
        if sid not in items:
            err(f"{owner} refers to unknown item {sid}")
        elif practice and len(items[sid].get("varian", [])) < 2:
            err(f"{owner}: practice family {sid} needs at least two variants (the help ladder shows a twin)")

    prereqs = set()
    unit_ids = {u.get("id") for u in doc["unit"]}
    for pr in doc["prasyarat"]:
        pid = pr.get("id", "?")
        prereqs.add(pid)
        if not (pr.get("judul") and pr.get("kenapa")):
            err(f"prasyarat {pid} needs 'judul' and 'kenapa'")
        if not (isinstance(pr.get("cek"), list) and len(pr["cek"]) == 2):
            err(f"prasyarat {pid} needs two 'cek' items")
        for sid in pr.get("cek", []):
            ref(sid, f"prasyarat {pid}", practice=True)
        for u in pr.get("untuk", []):
            if u not in unit_ids:
                err(f"prasyarat {pid} refers to unknown unit {u}")
        bridge = pr.get("jembatan") or {}
        if not bridge.get("isi") or not bridge.get("soal"):
            err(f"prasyarat {pid} needs a 'jembatan' with 'isi' and 'soal'")
        _check_blocks(bridge.get("isi"), f"prasyarat {pid} jembatan", err)
        if bridge.get("soal"):
            ref(bridge["soal"], f"prasyarat {pid} jembatan")

    seen_units = set()
    for u in doc["unit"]:
        uid = u.get("id", "?")
        if uid in seen_units:
            err(f"duplicate unit id {uid}")
        seen_units.add(uid)
        for key in ("judul", "kait", "media", "lihat", "bersama", "sendiri", "ringkas"):
            if not u.get(key):
                err(f"unit {uid} missing '{key}'")
        for code in u.get("simpul", []):
            if codes is not None and code not in codes:
                err(f"unit {uid} refers to unknown topic {code}")
        for pid in u.get("butuh", []):
            if pid not in prereqs:
                err(f"unit {uid} needs unknown prasyarat {pid}")
        if u.get("kait"):
            if not u["kait"].get("teks"):
                err(f"unit {uid} kait needs 'teks'")
            ref(u["kait"].get("soal"), f"unit {uid} kait")
        media = u.get("media") or {}
        for w in media.get("alat", []):
            if w not in WIDGETS:
                err(f"unit {uid} uses unknown widget '{w}'")
        _check_blocks(media.get("isi"), f"unit {uid} media", err)
        lihat = u.get("lihat") or {}
        if not (lihat.get("soal") and isinstance(lihat.get("langkah"), list) and lihat["langkah"]):
            err(f"unit {uid} lihat needs 'soal' and 'langkah'")
        if lihat.get("fig") and (lihat["fig"] not in FIGURES or not isinstance(lihat.get("p"), dict)):
            err(f"unit {uid} lihat figure needs a known 'fig' and 'p'")
        if u.get("bersama"):
            ref(u["bersama"], f"unit {uid} bersama")
            if u["bersama"] in items and items[u["bersama"]].get("format") not in STEPPED:
                err(f"unit {uid} bersama {u['bersama']} must be a stepped item ({', '.join(STEPPED)})")
        for sid in u.get("sendiri", []):
            ref(sid, f"unit {uid} sendiri", practice=True)
    paket = doc.get("paket")
    if paket is not None:
        listed = [uid for pk in paket for uid in pk.get("unit", [])]
        for pk in paket:
            if not (pk.get("id") and pk.get("judul") and pk.get("unit")):
                err(f"paket {pk.get('id', '?')} needs 'id', 'judul' and 'unit'")
        if sorted(listed) != sorted(u.get("id") for u in doc["unit"]):
            err("paket must list every unit exactly once")
        elif listed != [u.get("id") for u in doc["unit"]]:
            err("unit order must follow the paket order")
    akhir = doc["akhir"]
    if not akhir.get("judul") or not akhir.get("soal"):
        err("akhir needs 'judul' and 'soal'")
    for sid in akhir.get("soal", []):
        ref(sid, "akhir")
    return errors


def lint_jalur(name, doc):
    """Soft rules: warnings that do not stop the build."""
    where, out = f"data/jalur/{name}.json", []
    used = {s["m"] for it in doc.get("soal", []) for v in it.get("varian", [])
            for s in (v.get("salah") if isinstance(v.get("salah"), list) else [])}
    used |= {m for it in doc.get("soal", []) for v in it.get("varian", [])
             for m in (v.get("salah").values() if isinstance(v.get("salah"), dict) else [])}
    used |= {s["m"] for it in doc.get("soal", []) for v in it.get("varian", []) for st in v.get("langkah", [])
             for s in (st.get("salah") if isinstance(st.get("salah"), list) else [])}
    used |= {m for it in doc.get("soal", []) for v in it.get("varian", []) for st in v.get("langkah", [])
             for m in (st.get("salah").values() if isinstance(st.get("salah"), dict) else [])}
    unused = sorted(set(doc.get("miskonsepsi", {})) - used)
    if unused:
        out.append(f"{where}: misconceptions never shown: {', '.join(unused)}")
    referenced = set()
    for pr in doc.get("prasyarat", []):
        referenced |= set(pr.get("cek", [])) | {pr.get("jembatan", {}).get("soal")}
    for u in doc.get("unit", []):
        referenced |= {u.get("kait", {}).get("soal"), u.get("bersama")} | set(u.get("sendiri", []))
    referenced |= set(doc.get("akhir", {}).get("soal", []))
    orphans = [it["id"] for it in doc.get("soal", []) if it["id"] not in referenced]
    if orphans:
        out.append(f"{where}: items not used by any card: {', '.join(orphans)}")
    if not any("tka" in it for it in doc.get("soal", [])):
        out.append(f"{where}: no TKA-style items")
    if not doc.get("blurb"):
        out.append(f"{where}: no 'blurb' for the home-page card")
    return out


def summary(doc):
    variants = sum(len(it["varian"]) for it in doc["soal"])
    packs = f"{len(doc['paket'])} paket, " if doc.get("paket") else ""
    return (f"{doc['title']}: {len(doc['prasyarat'])} prasyarat, {packs}{len(doc['unit'])} unit, {len(doc['soal'])} soal "
            f"({variants} varian, {sum('tka' in it for it in doc['soal'])} setara TKA), "
            f"{len(doc['miskonsepsi'])} miskonsepsi")


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import build  # noqa: E402  (for the maps and TKA types)
    maps, types = build.load_maps(), build.load_tka_types()
    bad = 0
    for name, doc in load_jalur().items():
        errors = validate_jalur(name, doc, maps, types)
        print(summary(doc) if not errors else f"{name}: {len(errors)} error(s)")
        for e in errors + lint_jalur(name, doc):
            print("  " + e)
        bad += bool(errors)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
