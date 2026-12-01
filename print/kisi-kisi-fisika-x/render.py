"""Render content.py into kisi.html (A4 landscape); print/print.mjs turns it into print/kisi-kisi-fisika-x.pdf.

Usage (from the repository root):
    python print/kisi-kisi-fisika-x/render.py
    NODE_PATH="$(npm root -g)" node print/print.mjs print/kisi-kisi-fisika-x/kisi.html print/kisi-kisi-fisika-x.pdf "Kisi-kisi Ujian Fisika Kelas X · 30 soal (10 setara TKA)"
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent))
import content as C  # noqa: E402
from modlib import CSS, box, ul  # noqa: E402

assert C.check()
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "kisi.html"
LET = "ABCDE"
SUSUN = C.susun()  # options as arranged on the paper

EXTRA = """
@page{size:A4 landscape;margin:12mm 12mm 14mm 12mm}
table{break-inside:auto}tr{break-inside:avoid}th{break-after:avoid}
h1.sec{font-size:17pt}
.kisi td,.kisi th{font-size:8.4pt;padding:4px 5px}
.kisi td:first-child{text-align:center;font-family:Inter,sans-serif;font-weight:700;color:#1f3a68;width:26px}
.kisi td:nth-child(3){width:34%}
.kisi .k{color:#1f3a68;font-weight:700}
.kisi .src{font-family:Inter,sans-serif;font-size:7.8pt;color:#4b5260;white-space:nowrap}
.sub{background:#e6ebf4;font-family:Inter,sans-serif;font-weight:700;color:#1f3a68}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.small{font-size:8.6pt;color:#5b6270}
.ident td:first-child{width:28%;font-family:Inter,sans-serif;font-weight:600;color:#1f3a68}
"""


def t(s):
    return str(s).replace("[Tabel]", "(tabel)").replace("\n", " ").replace("²", "<sup>2</sup>")


def num(x):
    s = f"{x:g}" if isinstance(x, float) else str(x)
    return s.replace("-", "−").replace(".", ",")


def key_text(it, v):
    f = it["format"]
    if f == "isian":
        u = v.get("satuan", "")
        return num(v["kunci"]) + ("" if u == "(tanpa satuan)" else " " + t(u))
    if f == "pilihan-ganda":
        return f"{LET[v['kunci']]}. {t(v['opsi'][v['kunci']])}"
    if f == "pilihan-ganda-kompleks":
        return ", ".join(f"{LET[k]}. {t(v['opsi'][k])}" for k in v["kunci"])
    return "; ".join(f"{k + 1} {'Tepat' if b else 'Tidak Tepat'}" for k, b in enumerate(v["kunci"]))


def table(head, rows, cls=""):
    return (f'<table class="{cls}"><tr>' + "".join(f"<th>{c}</th>" for c in head) + "</tr>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>")


def build():
    R = C.rows()
    names = list(C.JALUR)
    h = [f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>Kisi-kisi Ujian Fisika Kelas X</title><style>{CSS}{EXTRA}</style></head><body>"]

    # ---------------------------------------------------------------- identity and composition
    h.append('<section><div class="kick">Kisi-kisi penilaian sumatif · Fisika · Fase E · Kelas X</div><h1 class="sec">Kisi-kisi Ujian Fisika: 30 Soal dengan 10 Soal Setara TKA</h1>')
    h.append('<div class="grid2"><div>' + table(["Komponen", "Keterangan"], [
        ["Mata pelajaran", "Fisika, kelas X (Fase E)"],
        ["Cakupan materi", "; ".join(C.NAMA[n] for n in names)],
        ["Jumlah soal", "30 soal: Bagian A 20 soal (No 1–20) dan Bagian B 10 soal setara TKA (No 21–30)"],
        ["Bentuk soal", "Pilihan ganda, pilihan ganda kompleks, benar–salah (Tepat/Tidak Tepat); tanpa isian singkat"],
        ["Waktu", f"{C.WAKTU} menit (saran)"],
        ["Sumber soal", "Bank soal empat jalur belajar di situs ini; setiap nomor menyebut kode soal dan variannya"]], "ident") + "</div><div>")
    comp = []
    for n in names:
        a = sum(r[2] == n and not r[6] for r in R)
        b = sum(r[2] == n and bool(r[6]) for r in R)
        comp.append([C.NAMA[n], a, b, a + b, f"{round((a + b) / 30 * 100)}%"])
    comp.append(["<b>Jumlah</b>", "<b>20</b>", "<b>10</b>", "<b>30</b>", "<b>100%</b>"])
    h.append("<h2 style='margin-top:0'>Sebaran per materi</h2>" + table(["Materi (jalur)", "Bagian A", "Setara TKA", "Jumlah", "Persen"], comp))
    lv = [[C.LEVEL[k], sum(r[4] == k for r in R), f"{round(sum(r[4] == k for r in R) / 30 * 100)}%"] for k in (1, 2, 3)]
    fm = {}
    for r in R:
        fm[C.FORMAT[r[5]]] = fm.get(C.FORMAT[r[5]], 0) + 1
    tk = {}
    for r in R:
        if r[6]:
            tk[r[6]] = tk.get(r[6], []) + [str(r[0])]
    h.append('<div class="grid2"><div><h2>Level kognitif</h2>' + table(["Level", "Soal", "Persen"], lv) + '</div><div><h2>Bentuk soal</h2>' + table(["Bentuk", "Soal"], [[k, v] for k, v in fm.items()]) + "</div></div>")
    h.append("</div></div>")
    h.append("<h2>Tipe soal setara TKA</h2><p>" + " · ".join(f"<b>{k}</b>: No {', '.join(v)}" for k, v in sorted(tk.items())) + "</p></section>")

    # ---------------------------------------------------------------- blueprint table
    h.append('<section class="page"><h1 class="sec">Kisi-kisi Soal</h1>')
    head = ["No", "Materi (jalur · unit)", "Indikator soal", "Level", "Bentuk", "Tipe TKA", "Sumber", "Kunci"]
    body = []
    for label, rng in (("Bagian A · Soal reguler (No 1–20)", range(0, 20)), ("Bagian B · Soal setara TKA (No 21–30)", range(20, 30))):
        body.append(f'<tr><td colspan="8" class="sub">{label}</td></tr>')
        for i in rng:
            no, sid, name, unit, level, fmt_, tipe, ind, it, vi = R[i]
            v = SUSUN[no]
            src = f'<span class="src">{sid} · varian {"abcdefgh"[vi]}<br>({len(it["varian"])} varian)</span>'
            body.append("<tr>" + "".join(f"<td>{c}</td>" for c in [
                no, f"{C.NAMA[name]}<br><span class='small'>{unit}</span>", ind, f"L{level}", C.FORMAT[fmt_], tipe or "–", src, f'<span class="k">{key_text(it, v)}</span>']) + "</tr>")
    h.append('<table class="kisi"><tr>' + "".join(f"<th>{c}</th>" for c in head) + "</tr>" + "".join(body) + "</table></section>")

    # ---------------------------------------------------------------- scoring and notes
    h.append('<section class="page"><h1 class="sec">Pedoman Penskoran dan Catatan</h1><div class="grid2"><div>')
    h.append("<h2 style='margin-top:0'>Penskoran</h2>" + table(["Bentuk", "Skor"], [
        ["Pilihan ganda", "1 jika benar, 0 jika salah."],
        ["Pilihan ganda kompleks", "1 jika semua pilihan benar dipilih dan tidak ada pilihan salah; 0 jika tidak."],
        ["Benar–salah (Tepat/Tidak Tepat)", "1 jika semua pernyataan dinilai benar; 0 jika tidak."]]))
    h.append("<p>Skor maksimum 30. <b>Nilai = skor : 30 × 100.</b> Batas tuntas (KKTP) mengikuti ketentuan sekolah.</p>")
    h.append("<h2>Merakit naskah</h2>" + ul([
        "Ambil soal dari halaman jalur yang disebut, dengan kode dan varian pada kolom Sumber. Soal bergambar (jangka sorong, mikrometer, kisi vektor, grafik) memerlukan gambarnya.",
        "Bagian A memakai urutan materi; Bagian B dapat diletakkan di akhir atau dicampur.",
        "Kunci di tabel ini mengikuti naskah soal (print/naskah-fisika-x): urutan pilihan pada soal pilihan ganda diputar agar kunci tersebar di semua huruf, sehingga hurufnya bisa berbeda dari halaman jalur. Jika varian diganti, ambil kuncinya dari data jalur."]) + "</div><div>")
    h.append(box("jebakan", "Penting sebelum dipakai", ul([
        "Semua soal ini juga dipakai sebagai latihan di jalur belajar, dan soal Bagian B adalah soal ujian akhir jalur. Siswa yang sudah mengerjakan jalur mungkin pernah melihatnya. Untuk ujian, pakai varian lain (kolom Sumber menyebut jumlah varian) atau ubah angkanya, lalu hitung ulang kuncinya.",
        "Kunci dan pembahasan setiap soal tersimpan di halaman jalur yang terbuka untuk umum. Kisi-kisi ini sebaiknya tidak dibagikan kepada siswa bersama kuncinya.",
        "Jalur Vektor, Gerak Lurus, dan GLB dan GLBB masih berstatus draf; Besaran dan Pengukuran dalam uji coba kelas.",
        "Soal setara TKA dibuat mengikuti pola tipe soal TKA Fisika 2025 (data/tka-types.json); soal-soal itu bukan soal resmi. Level kognitifnya mengikuti level tipe TKA tersebut."])))
    h.append(box("guru", "Level kognitif", ul([
        "<b>L1 Pengetahuan dan pemahaman:</b> mengenali konsep, besaran, atau jenis gerak.",
        "<b>L2 Aplikasi:</b> menerapkan rumus atau membaca alat ukur dan grafik dalam satu atau dua langkah.",
        "<b>L3 Penalaran:</b> menalar hubungan besaran, menilai strategi, atau menyimpulkan dari beberapa syarat."])) + "</div></div></section>")
    h.append("</body></html>")
    OUT.write_text("".join(h), encoding="utf-8")
    print("soal:", len(R))


build()
