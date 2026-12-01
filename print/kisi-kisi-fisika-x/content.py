"""Exam blueprint (kisi-kisi) for a 30-item Fisika kelas X test with 10 TKA-style items, drawn from the four learning
paths: Besaran dan Pengukuran, Vektor, Gerak Lurus, GLB dan GLBB (data/jalur/*.json).

Every row names a source item (family id, variant a), so the test can be assembled from keyed, checked items. Keys,
formats and TKA types are read from the path files; check() verifies the composition the blueprint promises.
"""
import json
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
    ("UKUR-028", 2, "Disajikan gambar skala jangka sorong, peserta didik dapat menentukan hasil pengukuran dalam sentimeter."),
    ("UKUR-033", 2, "Disajikan gambar skala mikrometer sekrup, peserta didik dapat menentukan hasil pengukuran dalam milimeter."),
    ("UKUR-038", 2, "Disajikan dua hasil pengukuran panjang, peserta didik dapat menghitung luas sesuai aturan angka penting."),
    ("UKUR-048", 2, "Disajikan rumus usaha, peserta didik dapat menentukan dimensinya."),
    ("VEK-018", 1, "Disajikan beberapa kelompok besaran, peserta didik dapat memilih kelompok yang semuanya besaran vektor."),
    ("VEK-028", 2, "Disajikan vektor dalam komponen i dan j, peserta didik dapat menghitung besarnya."),
    ("VEK-034", 2, "Disajikan gambar dua vektor berpangkal sama pada kisi, peserta didik dapat menentukan selisih kedua vektor dalam i dan j."),
    ("VEK-035", 3, "Disajikan besar dua vektor, peserta didik dapat menalar besar resultan yang tidak mungkin terjadi."),
    ("GRK-016", 1, "Disajikan peristiwa sehari-hari, peserta didik dapat menjelaskan gerak relatif terhadap titik acuan yang berbeda."),
    ("GRK-021", 2, "Disajikan gerak bolak-balik pada lintasan lurus, peserta didik dapat menentukan perpindahan beserta tandanya."),
    ("GRK-027", 2, "Disajikan gerak bolak-balik dan waktu tempuhnya, peserta didik dapat menghitung kecepatan rata-rata beserta tandanya."),
    ("GRK-032", 3, "Disajikan benda yang bergerak ke arah negatif dengan percepatan negatif, peserta didik dapat menyimpulkan bahwa benda dipercepat.", 1),
    ("GRK-043", 2, "Disajikan grafik posisi–waktu beberapa ruas, peserta didik dapat menentukan ruas saat benda diam."),
    ("GLBB-017", 1, "Disajikan data posisi tiap detik, peserta didik dapat mengenali gerak lurus beraturan."),
    ("GLBB-022", 2, "Disajikan dua benda yang bergerak searah dengan kelajuan tetap, peserta didik dapat menghitung waktu menyusul."),
    ("GLBB-026", 2, "Disajikan kecepatan awal dan percepatan tetap, peserta didik dapat menghitung kecepatan setelah selang waktu tertentu."),
    ("GLBB-031", 2, "Disajikan benda yang dipercepat beraturan dari diam, peserta didik dapat menghitung jarak tempuhnya."),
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

FORMAT = {"isian": "Isian singkat", "pilihan-ganda": "Pilihan ganda", "pilihan-ganda-kompleks": "PG kompleks", "benar-salah": "Benar–salah (Tepat/Tidak Tepat)"}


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


def check():
    R = rows()
    assert len(R) == 30 and len(BAGIAN_B) == 10
    assert len({r[1] for r in R}) == 30                                    # no item twice
    assert all("tka" not in ITEM[r[0]][1] for r in BAGIAN_A)               # part A has no TKA-style items
    assert all("tka" in ITEM[r[0]][1] for r in BAGIAN_B)                   # part B only TKA-style items
    assert all(r[9] < len(r[8]["varian"]) for r in R)                      # the chosen variant exists
    assert all(r[5] != "bertahap" for r in R)                              # paper formats only
    per = {n: sum(r[2] == n for r in R) for n in JALUR}
    assert per == {"pengukuran": 7, "vektor": 6, "gerak": 8, "glbb": 9}, per
    tka = {n: sum(r[2] == n for r in R if r[6]) for n in JALUR}
    assert tka == {"pengukuran": 2, "vektor": 2, "gerak": 3, "glbb": 3}, tka
    lv = {k: sum(r[4] == k for r in R) for k in (1, 2, 3)}
    assert lv == {1: 7, 2: 17, 3: 6}, lv
    assert all(r[3] != "Prasyarat" for r in R)                             # every item comes from a unit or the exam
    return True
