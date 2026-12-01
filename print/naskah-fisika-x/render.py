"""Render the exam paper (naskah.html) and the answer key with worked solutions (kunci.html); print/print.mjs turns them
into print/naskah-fisika-x.pdf and print/naskah-fisika-x-kunci.pdf.

Usage (from the repository root, after figs.json is current; see content.py):
    python print/naskah-fisika-x/render.py
    NODE_PATH="$(npm root -g)" node print/print.mjs print/naskah-fisika-x/naskah.html print/naskah-fisika-x.pdf "Ujian Fisika Kelas X"
    NODE_PATH="$(npm root -g)" node print/print.mjs print/naskah-fisika-x/kunci.html print/naskah-fisika-x-kunci.pdf "Kunci dan Pembahasan Ujian Fisika Kelas X · untuk guru"
"""
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import content as C  # noqa: E402

assert C.check()
LET = "ABCDE"
FIGS = C.figs()

CSS = """
@page{size:A4;margin:15mm 15mm 17mm 15mm}
*{box-sizing:border-box}
body{margin:0;font-family:"DejaVu Serif",Georgia,serif;font-size:10.6pt;line-height:1.5;color:#1f2430;
  --ink:#1A1F33;--muted:#585E73;--line:#D6DAE3;--accent:#0A64A8;--sunk:#E9EBF1}
h1,h2,.lab,th,.no{font-family:Inter,"DejaVu Sans",sans-serif}
h1{font-size:16pt;color:#1f3a68;margin:0 0 4px}
h2{font-size:11.5pt;color:#1f3a68;margin:14px 0 6px;padding-bottom:3px;border-bottom:1.5px solid #1f3a68;break-after:avoid}
p{margin:0 0 5px}
.kick{font-family:Inter,sans-serif;font-size:8.5pt;letter-spacing:.12em;text-transform:uppercase;color:#2e5597;font-weight:600}
.id{display:grid;grid-template-columns:repeat(3,1fr);gap:8px 18px;font-family:Inter,sans-serif;font-size:9.5pt;margin:10px 0 8px}
.id span{border-bottom:1px solid #8a909b;padding-bottom:12px}
.petunjuk{background:#f4f5f8;border-radius:6px;padding:8px 12px;margin:6px 0 4px;font-size:9.6pt}
.petunjuk ol{margin:2px 0 0;padding-left:1.3em}
.item{display:grid;grid-template-columns:30px 1fr;gap:0 6px;margin:10px 0;break-inside:avoid}
.no{font-weight:700;color:#1f3a68;padding-top:1px}
.tag{display:inline-block;font-family:Inter,sans-serif;font-size:7pt;font-weight:600;background:#ece4f7;color:#5a3a8c;border-radius:9px;padding:1px 7px;margin-bottom:3px}
.opts{display:grid;grid-template-columns:1fr 1fr;gap:2px 16px;margin-top:3px}
.opts.long{grid-template-columns:1fr}
.opts div{padding-left:1.5em;text-indent:-1.5em}
figure{margin:4px 0 6px;text-align:center}
figure svg{width:100%;max-width:118mm;height:auto;color:#1A1F33}
figcaption{font-size:8.5pt;color:#5b6270}
table{border-collapse:collapse;width:100%;font-size:9.6pt;margin:4px 0}
th{background:#e6ebf4;color:#1f3a68;text-align:left;font-size:8.3pt;padding:4px 6px;border:1px solid #cdd4e0}
td{padding:4px 6px;border:1px solid #d5d9e2;vertical-align:top}
.bs td:not(:first-child),.bs th:not(:first-child){width:72px;text-align:center}
.chk{display:inline-block;width:10px;height:10px;border:1px solid #6b7280;border-radius:2px}
.lembar td,.lembar th{text-align:center;padding:5px 3px;font-size:9pt}
.k{color:#1f3a68;font-weight:700}
.src{font-family:Inter,sans-serif;font-size:8pt;color:#5b6270}
.bahas ol{margin:2px 0 0;padding-left:1.3em}
.page{break-before:page}
"""


def t(s):
    return html.escape(str(s), quote=False).replace("−", "−")


def paras(s):
    return "".join(f"<p>{t(x)}</p>" for x in str(s).split("\n") if x.strip())


def options(v):
    longest = max(len(o) for o in v["opsi"])
    cls = "opts long" if longest > 38 else "opts"
    return f'<div class="{cls}">' + "".join(f"<div><b>{LET[k]}.</b> {t(o)}</div>" for k, o in enumerate(v["opsi"])) + "</div>"


def body(sid, it, v, solution=False):
    out = ""
    if sid in FIGS:
        out += FIGS[sid]["bahas" if solution else "soal"]
    stem = v["soal"]
    if it["format"] == "pilihan-ganda-kompleks":  # the tag says it already, as on the path page
        stem = stem.removesuffix("\nJawaban benar lebih dari satu.").removesuffix(" Jawaban benar lebih dari satu.")
    out += paras(stem)
    if it["format"] == "benar-salah":
        k1, k2 = it.get("kolom", ["Tepat", "Tidak Tepat"])
        out += f'<table class="bs"><tr><th>Pernyataan</th><th>{k1}</th><th>{k2}</th></tr>' + "".join(
            f'<tr><td>{k + 1}. {t(o)}</td><td><span class="chk"></span></td><td><span class="chk"></span></td></tr>' for k, o in enumerate(v["opsi"])) + "</table>"
    else:
        out += options(v)
    return out


def key_text(it, v):
    if it["format"] == "pilihan-ganda":
        return LET[v["kunci"]]
    if it["format"] == "pilihan-ganda-kompleks":
        return ", ".join(LET[k] for k in v["kunci"])
    return "; ".join(f"{k + 1} {'Tepat' if b else 'Tidak Tepat'}" for k, b in enumerate(v["kunci"]))


def naskah():
    rows = C.items()
    h = [f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>Ujian Fisika Kelas X</title><style>{CSS}</style></head><body>"]
    h.append('<div class="kick">Penilaian sumatif · Fisika · Kelas X</div><h1>Ujian Fisika</h1>')
    h.append('<div class="id"><span>Nama:</span><span>Kelas:</span><span>No absen:</span></div>')
    h.append('<div class="petunjuk"><b>Petunjuk</b><ol>' + "".join(f"<li>{p}</li>" for p in C.PETUNJUK) + "</ol></div>")
    for label, part in (("Bagian A (No 1–20)", rows[:20]), ("Bagian B · Soal setara TKA (No 21–30)", rows[20:])):
        h.append(f"<h2>{label}</h2>")
        for no, sid, name, it, v in part:
            tag = '<div class="tag">Jawaban benar lebih dari satu</div>' if it["format"] == "pilihan-ganda-kompleks" else (
                '<div class="tag">Tepat / Tidak Tepat</div>' if it["format"] == "benar-salah" else "")
            h.append(f'<div class="item"><div class="no">{no}.</div><div>{tag}{body(sid, it, v)}</div></div>')
    # answer sheet
    h.append('<div class="page"><h2>Lembar jawaban</h2><div class="id"><span>Nama:</span><span>Kelas:</span><span>No absen:</span></div>')
    h.append("<p>Pilihan ganda: lingkari satu huruf. Pilihan ganda kompleks: lingkari semua huruf yang benar. Tepat/Tidak Tepat: tulis T (Tepat) atau TT (Tidak Tepat) untuk setiap pernyataan.</p>")
    cells = []
    for no, sid, name, it, v in rows:
        if it["format"] == "benar-salah":
            ans = " &nbsp; ".join(f"{k + 1}: ____" for k in range(len(v["opsi"])))
        else:
            ans = " &nbsp; ".join(LET[k] for k in range(len(v["opsi"])))
        cells.append((no, ans))
    half = (len(cells) + 1) // 2
    h.append('<table class="lembar"><tr><th>No</th><th>Jawaban</th><th>No</th><th>Jawaban</th></tr>' + "".join(
        f"<tr><td>{a[0]}</td><td>{a[1]}</td><td>{b[0]}</td><td>{b[1]}</td></tr>" for a, b in zip(cells[:half], cells[half:])) + "</table></div>")
    h.append("</body></html>")
    (HERE / "naskah.html").write_text("".join(h), encoding="utf-8")


def kunci():
    rows = C.items()
    h = [f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>Kunci Ujian Fisika Kelas X</title><style>{CSS}</style></head><body>"]
    h.append('<div class="kick">Untuk guru · jangan dibagikan kepada siswa</div><h1>Kunci dan Pembahasan Ujian Fisika Kelas X</h1>')
    h.append("<h2>Kunci ringkas</h2>")
    half = 15
    h.append('<table class="lembar"><tr><th>No</th><th>Kunci</th><th>No</th><th>Kunci</th></tr>' + "".join(
        f"<tr><td>{a[0]}</td><td class='k'>{key_text(a[3], a[4])}</td><td>{b[0]}</td><td class='k'>{key_text(b[3], b[4])}</td></tr>" for a, b in zip(rows[:half], rows[half:])) + "</table>")
    h.append("<p>Skor 1 per nomor; pilihan ganda kompleks dan Tepat/Tidak Tepat bernilai 1 hanya jika semua bagiannya benar. <b>Nilai = skor : 30 × 100.</b></p>")
    h.append('<div class="page"></div><h2>Pembahasan</h2>')
    for no, sid, name, it, v in rows:
        vi = C.K.rows()[no - 1][9]
        src = f'<div class="src">Sumber: {sid} varian {"abcdefgh"[vi]} ({C.K.NAMA[name]}){" · " + it["tka"]["tipe"] if it.get("tka") else ""}</div>'
        h.append(f'<div class="item"><div class="no">{no}.</div><div>{src}{body(sid, it, v, solution=True)}'
                 f'<p class="k" style="margin-top:4px">Kunci: {key_text(it, v)}</p><div class="bahas"><ol>' + "".join(f"<li>{t(s)}</li>" for s in v["pembahasan"]) + "</ol></div></div></div>")
    h.append("</body></html>")
    (HERE / "kunci.html").write_text("".join(h), encoding="utf-8")


def soal_json():
    """soal.json for docx.mjs: the same items, options and keys as the PDF, plus the key lines of the Word format
    (a red "Jawaban: ..." line after each question)."""
    out = []
    for no, sid, name, it, v in C.items():
        f = it["format"]
        if f == "pilihan-ganda":
            jawab = [f"{LET[v['kunci']]}. {v['opsi'][v['kunci']]}"]
        elif f == "pilihan-ganda-kompleks":
            jawab = [v["opsi"][k] for k in v["kunci"]]
        else:
            jawab = [f"Pernyataan {k + 1}: {'Tepat' if b else 'Tidak Tepat'}" for k, b in enumerate(v["kunci"])]
        out.append({"no": no, "id": sid, "format": f, "soal": [x for x in v["soal"].split("\n") if x.strip()],
                    "opsi": v["opsi"], "kolom": it.get("kolom", ["Tepat", "Tidak Tepat"]), "jawab": jawab, "fig": sid in FIGS})
    (HERE / "soal.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


naskah()
kunci()
soal_json()
print("naskah dan kunci: 30 soal")
