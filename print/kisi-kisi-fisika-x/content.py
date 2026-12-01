"""Exam blueprint (kisi-kisi) for a 30-item Fisika kelas X test with 10 TKA-style items, drawn from the four learning
paths: Besaran dan Pengukuran, Vektor, Gerak Lurus, GLB dan GLBB (data/jalur/*.json).

Every row names a source item (family id, variant a), so the test can be assembled from keyed, checked items. Keys,
formats and TKA types are read from the path files; check() verifies the composition the blueprint promises.
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
JALUR = {name: json.loads((ROOT / f"data/jalur/{name}.json").read_text(encoding="utf-8")) for name in ("pengukuran", "vektor", "gerak", "glbb")}
NAMA = {"pengukuran": "Besaran dan Pengukuran", "vektor": "Vektor", "gerak": "Gerak Lurus", "glbb": "GLB dan GLBB"}
ITEM = {it["id"]: (name, it) for name, doc in JALUR.items() for it in doc["soal"]}
LEVEL = {1: "L1 Pengetahuan dan pemahaman", 2: "L2 Aplikasi", 3: "L3 Penalaran"}
WAKTU = 90  # minutes suggested for the whole test

# (item id, cognitive level, indicator[, variant index]). Part A: regular items in teaching order; part B: TKA-style items.
# The variant defaults to the first one (a).
BAGIAN_A = [
    ("UKUR-020", 1, "Disajikan beberapa kelompok besaran dan satuan, peserta didik dapat memilih kelompok besaran pokok beserta satuan SI yang benar."),
    ("UKUR-029", 1, "Disajikan benda yang akan diukur, peserta didik dapat menentukan bagian jangka sorong yang tepat untuk mengukurnya."),
    ("UKUR-034", 2, "Disajikan benda dengan ukuran tertentu, peserta didik dapat memilih alat ukur yang paling tepat berdasarkan ketelitiannya."),
    ("UKUR-058", 2, "Disajikan beberapa hasil pengukuran, peserta didik dapat menentukan hasil yang mempunyai banyak angka penting tertentu."),
    ("UKUR-048", 2, "Disajikan rumus usaha, peserta didik dapat menentukan dimensinya."),
    ("VEK-018", 1, "Disajikan beberapa kelompok besaran, peserta didik dapat memilih kelompok yang semuanya besaran vektor."),
    ("VEK-030", 2, "Disajikan vektor dalam komponen i dan j, peserta didik dapat menentukan arahnya."),
    ("VEK-034", 2, "Disajikan gambar dua vektor berpangkal sama pada kisi, peserta didik dapat menentukan selisih kedua vektor dalam i dan j."),
    ("VEK-035", 3, "Disajikan besar dua vektor, peserta didik dapat menalar besar resultan yang tidak mungkin terjadi."),
    ("GRK-016", 1, "Disajikan peristiwa sehari-hari, peserta didik dapat menjelaskan gerak relatif terhadap titik acuan yang berbeda."),
    ("GRK-023", 2, "Disajikan pertanyaan tentang jarak dan perpindahan, peserta didik dapat menentukan keadaan saat keduanya sama besar."),
    ("GRK-024", 2, "Disajikan dua pelari dengan lintasan lurus dan bolak-balik, peserta didik dapat membandingkan kecepatan rata-rata keduanya."),
    ("GRK-032", 3, "Disajikan benda yang bergerak ke arah negatif dengan percepatan negatif, peserta didik dapat menyimpulkan bahwa benda dipercepat.", 1),
    ("GRK-043", 2, "Disajikan grafik posisi–waktu beberapa ruas, peserta didik dapat menentukan ruas saat benda diam."),
    ("GLBB-017", 1, "Disajikan data posisi tiap detik, peserta didik dapat mengenali gerak lurus beraturan."),
    ("GLBB-018", 2, "Disajikan dua benda yang bergerak saling mendekat dengan kelajuan tetap, peserta didik dapat menentukan waktu berpapasan."),
    ("GLBB-024", 2, "Disajikan data kecepatan tiap detik, peserta didik dapat menentukan jenis gerak dan percepatannya."),
    ("GLBB-029", 3, "Disajikan perhitungan jarak GLBB yang memakai s = v × t, peserta didik dapat menilai kesalahannya dan menentukan jarak yang benar."),
    ("GLBB-033", 3, "Disajikan perubahan kecepatan awal kendaraan, peserta didik dapat menalar perubahan jarak pengereman."),
    ("GLBB-041", 1, "Disajikan grafik gerak, peserta didik dapat mengenali jenis gerak (GLB atau GLBB) dari bentuk grafiknya."),
]
BAGIAN_B = [
    ("UKUR-051", None, "Disajikan hasil pengukuran diameter luar dan tebal dinding pipa dengan dua alat ukur, peserta didik dapat menentukan batang yang dapat masuk ke dalam pipa."),
    ("UKUR-052", None, "Disajikan hasil pengukuran panjang dengan mistar dan lebar dengan jangka sorong, peserta didik dapat menentukan luas sesuai aturan angka penting."),
    ("VEK-046", None, "Disajikan peta rute drone dan batas waktu, peserta didik dapat memilih kecepatan (dalam i dan j) yang membawa drone tepat ke tujuan."),
    ("VEK-048", None, "Disajikan rute kurir motor dan waktu tempuhnya, peserta didik dapat menghitung besar kecepatan rata-rata dalam km/jam."),
    ("GRK-050", None, "Disajikan grafik kecepatan–waktu dua mobil yang berangkat bersamaan, peserta didik dapat menentukan jarak antara keduanya pada waktu tertentu."),
    ("GRK-051", None, "Disajikan grafik kecepatan–waktu pengereman dengan waktu reaksi, peserta didik dapat menentukan jarak henti kendaraan."),
    ("GRK-052", None, "Disajikan jarak, batas waktu, dan beberapa strategi kecepatan ojek, peserta didik dapat menilai strategi yang memenuhi batas waktu."),
    ("GLBB-049", None, "Disajikan mobil yang mulai bergerak tepat saat mobil lain melewatinya dengan kecepatan tetap, peserta didik dapat menentukan jarak sampai menyusul."),
    ("GLBB-050", None, "Disajikan jarak rintangan, waktu reaksi, dan beberapa pasangan kecepatan dan perlambatan, peserta didik dapat menilai mana yang berhenti sebelum rintangan."),
    ("GLBB-051", None, "Disajikan dua bola yang dijatuhkan dengan selang waktu, peserta didik dapat menghitung jarak antara keduanya pada waktu tertentu."),
]

# Extra wrong options so every multiple-choice item has five (A–E); Tepat/Tidak Tepat tables are left as they are.
# Each is wrong for the item's chosen variant; most come from a typical mistake (noted). For No 9, which asks for the
# impossible resultant, the extra option is a possible one.
TAMBAHAN = {
    "UKUR-020": ["panjang – meter; massa – kilogram; berat – newton"],      # berat is not a base quantity
    "UKUR-029": ["sekrup pengunci"],
    "UKUR-034": ["neraca Ohaus"],                                            # measures mass
    "UKUR-058": ["0,0020"],                                                  # 2 significant figures
    "UKUR-048": ["[M][L][T]⁻¹"],                                             # dimension of momentum
    "VEK-018": ["gaya, massa, percepatan"],                                  # massa is a scalar
    "VEK-030": ["tepat ke barat"],                                           # ignores the j component
    "VEK-034": ["−3i − j"],
    "VEK-035": ["3 satuan"],                                                 # possible: 1 ≤ R ≤ 7
    "GRK-016": ["Penumpang bergerak terhadap sopir dan diam terhadap jalan."],
    "GRK-023": ["Saat benda bergerak melingkar tepat satu putaran."],        # displacement 0, distance not
    "GRK-024": ["Budi, 5 m/s; kecepatan rata-rata Ani 0 m/s."],
    "GRK-032": ["berhenti", "bergerak ke timur makin cepat"],
    "GRK-043": ["Ruas A dan ruas C", "Tidak ada ruas saat kucing diam"],
    "GLBB-017": ["GLB dengan kecepatan 15 m/s"],                             # last position read as the velocity
    "GLBB-018": ["60 s"],
    "GLBB-024": ["GLBB diperlambat dengan percepatan 3 m/s²"],
    "GLBB-029": ["Salah; jaraknya 50 m."],
    "GLBB-033": ["delapan kali semula"],
    "GLBB-041": ["Diam, karena grafiknya lurus"],
    "UKUR-052": ["12,7 cm²"],
    "VEK-048": ["42 km/jam"],                                                # (6 + 8) km in 1/3 jam: components added
    "GRK-050": ["80 m"],                                                     # car B's distance taken as the gap
    "GRK-051": ["45 m"],                                                     # one triangle from 20 m/s to 0 over 4,5 s
    "GLBB-049": ["75 m"],
    "GLBB-051": ["20 m"],                                                    # ball B's fall taken as the gap
}

FORMAT = {"pilihan-ganda": "Pilihan ganda", "pilihan-ganda-kompleks": "PG kompleks", "benar-salah": "Benar–salah (Tepat/Tidak Tepat)"}


def tka_level(sid):
    """Cognitive level of a TKA-style item: the level of its TKA type in data/tka-types.json."""
    types = json.loads((ROOT / "data/tka-types.json").read_text(encoding="utf-8"))["fisika"]["types"]
    lv = {t["kode"]: t["level"] for t in types}
    return lv[ITEM[sid][1]["tka"]["tipe"]]


def unit_of(name, sid):
    doc = JALUR[name]
    for u in doc["unit"]:
        if sid in [u["kait"]["soal"], u["bersama"]] + u["sendiri"]:
            return f"Unit {doc['unit'].index(u) + 1}. {u['judul']}"
    return "Ujian akhir (setara TKA)" if "tka" in ITEM[sid][1] else "Prasyarat"


def rows():
    """[(no, id, path name, unit, level, format, tka type, indicator, item, variant index)] for all 30 numbers."""
    out = []
    for no, row in enumerate(BAGIAN_A + BAGIAN_B, start=1):
        sid, lv, ind = row[:3]
        vi = row[3] if len(row) > 3 else 0
        name, it = ITEM[sid]
        level = lv if lv is not None else tka_level(sid)
        out.append((no, sid, name, unit_of(name, sid), level, it["format"], it.get("tka", {}).get("tipe"), ind, it, vi))
    return out


def susun():
    """{no: variant} with the options of single-answer multiple-choice items rotated so the keys spread over the letters.

    The paper (print/naskah-fisika-x) and this blueprint use the same arrangement. Rotation keeps the order of the
    distractors; complex multiple-choice and Tepat/Tidak Tepat items keep their order. Deterministic (fixed seed)."""
    rng = random.Random("kisi-kisi-fisika-x")
    out, used = {}, [0] * 5
    for no, sid, name, unit, level, fmt_, tipe, ind, it, vi in rows():
        v = dict(it["varian"][vi])
        if fmt_ in ("pilihan-ganda", "pilihan-ganda-kompleks"):
            v["opsi"] = v["opsi"] + TAMBAHAN.get(sid, [])                     # extra options go last, before rotation
        if fmt_ == "pilihan-ganda":
            k = len(v["opsi"])
            least = min(used[:k])
            target = rng.choice([i for i in range(k) if used[i] == least])  # the least-used letter so far
            used[target] += 1
            shift = (target - v["kunci"]) % k
            opsi = [None] * k
            for i, o in enumerate(v["opsi"]):
                opsi[(i + shift) % k] = o
            v["opsi"], v["kunci"] = opsi, target
            v.pop("salah", None)  # option-index notes no longer match; the paper does not use them
        out[no] = v
    return out


def check():
    R = rows()
    assert len(R) == 30 and len(BAGIAN_B) == 10
    assert len({r[1] for r in R}) == 30                                    # no item twice
    assert all("tka" not in ITEM[r[0]][1] for r in BAGIAN_A)               # part A has no TKA-style items
    assert all("tka" in ITEM[r[0]][1] for r in BAGIAN_B)                   # part B only TKA-style items
    assert all(r[9] < len(r[8]["varian"]) for r in R)                      # the chosen variant exists
    assert all(r[5] in FORMAT for r in R)                                  # selected-response formats only (no short answer, no steps)
    per = {n: sum(r[2] == n for r in R) for n in JALUR}
    assert per == {"pengukuran": 7, "vektor": 6, "gerak": 8, "glbb": 9}, per
    tka = {n: sum(r[2] == n for r in R if r[6]) for n in JALUR}
    assert tka == {"pengukuran": 2, "vektor": 2, "gerak": 3, "glbb": 3}, tka
    lv = {k: sum(r[4] == k for r in R) for k in (1, 2, 3)}
    assert lv == {1: 8, 2: 15, 3: 7}, lv
    assert all(r[3] != "Prasyarat" for r in R)                             # every item comes from a unit or the exam
    S = susun()
    for r in R:                                                             # rotation keeps the right answer
        v0, v1 = r[8]["varian"][r[9]], S[r[0]]
        if r[5] == "pilihan-ganda":
            assert v1["opsi"][v1["kunci"]] == v0["opsi"][v0["kunci"]] and sorted(v1["opsi"]) == sorted(v0["opsi"] + TAMBAHAN.get(r[1], []))
        if r[5] != "benar-salah":
            assert len(v1["opsi"]) == 5 and len(set(v1["opsi"])) == 5, r[1]     # five distinct options, A–E
    keys = [S[r[0]]["kunci"] for r in R if r[5] == "pilihan-ganda"]
    assert max(keys.count(k) for k in range(5)) - min(keys.count(k) for k in range(5)) <= 2, keys  # spread evenly over A–E
    assert set(TAMBAHAN) <= {r[1] for r in R if r[5] != "benar-salah"}
    return True
