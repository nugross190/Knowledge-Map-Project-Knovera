"""Render content.py into panduan.html (A4 print layout); print/print.mjs turns it into print/jalur-gerak-guru.pdf.

Usage (from the repository root):
    python print/jalur-gerak-guru/render.py
    NODE_PATH="$(npm root -g)" node print/print.mjs print/jalur-gerak-guru/panduan.html print/jalur-gerak-guru.pdf "Panduan Guru Jalur Gerak Lurus · Fisika SMA Kelas X"
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent))
import content as C  # noqa: E402
from modlib import CSS, box, ol, ul  # noqa: E402

assert C.check()
J, UNIT, ITEM = C.J, C.UNIT, C.ITEM
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "panduan.html"
LET = "ABCDE"
SUPS = str.maketrans({"²": "<sup>2</sup>"})

EXTRA_CSS = """
table{break-inside:auto}tr{break-inside:avoid}th{break-after:avoid}
.alur td:first-child{width:48px;text-align:center;font-family:Inter,sans-serif;font-weight:600;color:#1f3a68}
.alur td:nth-child(2){width:56%}
.meta{font-family:Inter,sans-serif;font-size:9pt;color:#4b5260;margin:2px 0 8px}
.pantau{background:#f3eefa;border-left:4px solid #6a4a9c;border-radius:0 6px 6px 0}.pantau .lab{color:#5a3a8c}
.pantau ul{margin:0;padding-left:1.2em}
.tiket{border:1.3px dashed #1f3a68}.tiket .lab{color:#1f3a68}
.kj{color:#1f3a68;font-weight:700}
.kegiatan{background:#eef6ec;border-left:4px solid #5a9a4f;border-radius:0 6px 6px 0}.kegiatan .lab{color:#3d7a33}
.kegiatan ol{margin:0;padding-left:1.3em}
.kunci2 td{font-size:8.6pt;padding:3px 6px}.kunci2 td:first-child{white-space:nowrap;font-family:Inter,sans-serif;font-weight:600;color:#1f3a68}
.kunci2 td:last-child{width:38%;color:#1f3a68;font-weight:600}
.small{font-size:9pt;color:#5b6270}
"""


def t(s):
    """Path text to print HTML: superscript ², newlines to spaces, the [Tabel] marker dropped."""
    s = str(s).replace("[Tabel]", "(tabel di halaman)").replace("\n", " ")
    return s.translate(SUPS)


def table(head, rows, cls=""):
    return (f'<table class="{cls}"><tr>' + "".join(f"<th>{c}</th>" for c in head) + "</tr>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>")


def num(x):
    s = f"{x:g}" if isinstance(x, float) else str(x)
    return s.replace("-", "−").replace(".", ",")


def key_text(it, v):
    f = it["format"]
    if f == "isian":
        u = v.get("satuan", "")
        return num(v["kunci"]) + ("" if u == "(tanpa satuan)" else " " + t(u))
    if f == "bertahap":
        return "; ".join(f"{k + 1}) {num(s['kunci'])}{(' ' + t(s['satuan'])) if s.get('satuan') else ''}" for k, s in enumerate(v["langkah"]))
    if f == "pilihan-ganda":
        return f"{LET[v['kunci']]}. {t(v['opsi'][v['kunci']])}"
    if f == "pilihan-ganda-kompleks":
        return ", ".join(LET[k] for k in v["kunci"])
    return "; ".join(f"{k + 1} {'Tepat' if b else 'Tidak Tepat'}" for k, b in enumerate(v["kunci"]))


def short(s, n=150):
    s = t(s)
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " …"


UNIT_OF = {}
for u in J["unit"]:
    for sid in C.unit_items(u):
        UNIT_OF.setdefault(sid, u["id"])
PRE_OF = {}
for p in J["prasyarat"]:
    for sid in p["cek"] + [p["jembatan"]["soal"]]:
        PRE_OF[sid] = p["id"]
UNIT_NO = {u["id"]: k + 1 for k, u in enumerate(J["unit"])}
PACK_NO = {pk["id"]: k + 1 for k, pk in enumerate(J["paket"])}


def where(sid):
    if sid in UNIT_OF:
        return f"Unit {UNIT_NO[UNIT_OF[sid]]}"
    if sid in PRE_OF:
        return f"Prasyarat {PRE_OF[sid]}"
    return "Ujian (setara TKA)" if "tka" in ITEM[sid] else "Ujian"


def build():
    P = C.PERTEMUAN
    n_var = sum(len(it["varian"]) for it in J["soal"])
    h = [f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>Panduan Guru Jalur Gerak Lurus</title><style>{CSS}{EXTRA_CSS}</style></head><body>"]

    sections = ["Tentang jalur dan panduan ini", "Gambaran jalur dan alur pertemuan"] + [f"Pertemuan {k + 1}. {p['judul']}" for k, p in enumerate(P)] + [
        "Kegiatan kelas pendamping", "Memantau kemajuan dengan tampilan guru", "Katalog miskonsepsi dan tanggapan guru", "Ujian akhir", "Kunci jawaban semua soal", "Catatan"]
    h.append(f"""<section class="cover"><div style="margin-top:34mm"><div class="kick">Panduan guru · Fisika · Fase E · Kelas X · Jalur belajar ({J.get('status', 'pilot')})</div>
<div class="big">Jalur Gerak Lurus</div><div class="sub">Pendamping jalur belajar mandiri: rencana pertemuan, kegiatan kelas, pemantauan, miskonsepsi, dan kunci jawaban</div></div>
<div class="stats"><div class="stat"><b>{len(P)}</b><span>pertemuan × 2 JP (2 × 45 menit)</span></div>
<div class="stat"><b>{len(J['unit'])}</b><span>unit dalam {len(J['paket'])} paket</span></div>
<div class="stat"><b>{n_var}</b><span>varian soal, semuanya berkunci</span></div>
<div class="stat"><b>{len(J['miskonsepsi'])}</b><span>miskonsepsi bernama dengan tanggapan guru</span></div></div>
<h2 style="margin-top:0">Isi panduan</h2><ol class="toc">{''.join(f'<li>{x}</li>' for x in sections)}</ol></section>""")

    # ---------------------------------------------------------------- about
    h.append('<section class="page"><h1 class="sec">Tentang Jalur dan Panduan Ini</h1>')
    h.append(f"<p><b>{J['title']}</b> adalah halaman web tempat siswa belajar sendiri dalam kartu pendek: {t(J['lead'][0].lower() + J['lead'][1:])} Halaman: <b>{C.PAGE_URL}</b></p>")
    h.append("<p>Jalur berbeda dari modul cetak: siswa tidak membalik halaman bebas, tetapi dibawa kartu demi kartu, dengan bantuan bertingkat, umpan balik yang menyebut nama kesalahannya, dan ulangan berjarak. Guru tetap memegang kendali: membuka dan menutup pertemuan, memberi kegiatan kelas, dan membaca kemajuan lewat kode progres.</p>")
    h.append("<h2>Kartu dalam setiap unit</h2>" + table(["Kartu", "Isi", "Yang dilakukan siswa"], [
        ["Kait", "Cerita singkat dan pertanyaan prediksi", "Menebak dulu, satu kali jawab"],
        ["Media", "Ringkasan materi dan alat interaktif", "Mencoba alat, membaca ringkasan"],
        ["Lihat contoh", "Contoh soal yang langkahnya dibuka satu per satu, dengan tanda warna pada gambar", "Memikirkan langkah berikut sebelum membukanya"],
        ["Kerjakan bersama", "Soal sejenis yang dipecah per langkah", "Mengisi tiap langkah; tiap langkah diperiksa"],
        ["Latihan mandiri", "Satu kartu per jenis soal, angka baru setiap kali", "Benar dua kali berturut-turut tanpa bantuan = Bisa"],
        ["Ringkasan", "Tiga poin utama dan pertanyaan untuk unit berikut", "Membaca"]]))
    h.append("<h2>Bantuan dan penguasaan</h2>" + ul([
        "<b>Tangga bantuan:</b> Bantuan 1 (arah langkah pertama), Bantuan 2 (langkah pertama dikerjakan), lalu Contoh kembar (soal yang sama dengan angka lain, lengkap dengan pembahasan).",
        "<b>Keyakinan:</b> sebelum memeriksa, siswa memilih Yakin, Ragu, atau Menebak. Jawaban salah yang ditandai Yakin dihitung dan dilaporkan ke guru.",
        "<b>Umpan balik bernama:</b> jawaban salah yang cocok dengan kesalahan umum memunculkan kartu miskonsepsi, misalnya \"Tanda arah hilang\".",
        "<b>Penguasaan:</b> Bisa = dua kali benar berturut-turut tanpa bantuan; Kuat = lolos dua ulangan berjarak. Setelah tiga kali mencoba, siswa boleh melewati (Dibantu); soal itu kembali di ulangan.",
        f"<b>Ulangan berjarak:</b> soal yang sudah Bisa muncul lagi setelah {', '.join(str(d) for d in J['ulang_hari'][:-1])}, dan {J['ulang_hari'][-1]} hari. Setiap sesi dimulai dengan sampai tiga ulangan yang jatuh tempo.",
        "<b>Kartu materi</b> boleh dibuka kapan saja, termasuk saat ujian; jumlah pembukaannya dicatat untuk guru."]))
    h.append(box("guru", "Perlu diketahui sebelum kelas", ul(C.EXTRA)) + "</section>")

    # ---------------------------------------------------------------- overview
    h.append('<section class="page"><h1 class="sec">Gambaran Jalur dan Alur Pertemuan</h1><h2>Cek prasyarat</h2>')
    h.append(table(["", "Prasyarat", "Mengapa perlu", "Dipakai di"], [[p["id"], p["judul"], t(p["kenapa"]), ", ".join(f"Unit {UNIT_NO[u]}" for u in p["untuk"])] for p in J["prasyarat"]]))
    h.append('<p class="small">Siswa yang salah pada cek prasyarat mendapat kartu jembatan di awal unit yang memerlukannya, lalu cek ulang. Jalur tidak pernah terkunci.</p>')
    h.append("<h2>Paket dan unit</h2>")
    rows = []
    for pk in J["paket"]:
        for uid in pk["unit"]:
            u = UNIT[uid]
            rows.append([f"Paket {PACK_NO[pk['id']]}", f"{UNIT_NO[uid]}. {u['judul']}", t(" ".join(u["ringkas"])), ", ".join(C.unit_mis(uid))])
    h.append(table(["Paket", "Unit", "Inti", "Miskonsepsi yang dilatih"], rows))
    h.append("<h2>Alur empat pertemuan</h2>" + table(["", "Fokus", "Unit", "Kegiatan kelas", "Tugas rumah"],
             [[f"<b>{k + 1}</b>", p["judul"], ", ".join(f"Unit {UNIT_NO[u]}" for u in p["unit"]) or "Ujian akhir",
               ", ".join(C.KEGIATAN[u][0] for u in p["unit"]) or "Remedial dan pengayaan", p["rumah"]] for k, p in enumerate(P)]))
    h.append('<p class="small">Satu pertemuan = 2 JP × 45 menit. Bila jam pelajaran lebih pendek, paket dapat diselesaikan di rumah; kegiatan kelas dan diskusi tetap dilakukan di kelas.</p></section>')

    # ---------------------------------------------------------------- meetings
    for k, p in enumerate(P):
        h.append(f'<section class="page"><div class="kick">Pertemuan {k + 1} · 2 × 45 menit</div><h1 class="sec">{p["judul"]}</h1>')
        if p["unit"]:
            h.append(f'<div class="meta"><b>Unit:</b> ' + "; ".join(f"{UNIT_NO[u]}. {UNIT[u]['judul']}" for u in p["unit"]) + "</div>")
            h.append("<h2>Tujuan</h2>" + ul([t(r) for u in p["unit"] for r in UNIT[u]["ringkas"][:2]]))
        else:
            h.append(f'<div class="meta"><b>Bagian jalur:</b> {J["akhir"]["judul"]} ({len(J["akhir"]["soal"])} soal)</div><h2>Tujuan</h2>' + ul(["Mengukur penguasaan seluruh jalur.", "Menindaklanjuti miskonsepsi yang paling sering di kelas."]))
        h.append(box("konsep", "Persiapan", ul(p["persiapan"])))
        h.append("<h2>Alur kegiatan</h2>" + table(["Menit", "Kegiatan guru", "Kegiatan siswa"], [[m, g, s] for m, g, s in p["alur"]], "alur"))
        if p["unit"]:
            h.append(box("konsep", "Pertanyaan kait untuk diskusi", ul([f"<b>Unit {UNIT_NO[u]}.</b> {t(UNIT[u]['kait']['teks'])}" for u in p["unit"]])))
        h.append(box("pantau", "Yang dipantau di tampilan guru", ul(p["pantau"])))
        if p["tiket"]:
            q, a = p["tiket"]
            h.append(box("tiket", "Tiket keluar (5 menit)", f"<p>{t(q)}</p><p class='kj'>Kunci: {t(a)}</p>"))
        h.append(f'<p class="meta" style="margin-top:8px"><b>Tugas rumah:</b> {p["rumah"]}</p></section>')

    # ---------------------------------------------------------------- activities
    h.append('<section class="page"><h1 class="sec">Kegiatan Kelas Pendamping</h1><p>Kegiatan singkat (10–20 menit) dengan alat murah, satu per unit. Jalannya kegiatan sebelum siswa membuka unit itu: siswa yang sudah merasakan geraknya lebih mudah memahami kartu.</p>')
    for uid in J["unit"]:
        u = uid["id"]
        name, steps = C.KEGIATAN[u]
        h.append(box("kegiatan", f"Unit {UNIT_NO[u]} · {name}", ol(steps)))
    h.append("</section>")

    # ---------------------------------------------------------------- monitoring
    h.append('<section class="page"><h1 class="sec">Memantau Kemajuan dengan Tampilan Guru</h1><h2>Mengumpulkan kode progres</h2>' + ol([
        "Siswa membuka beranda jalur, menekan <b>Buat kode teks</b>, lalu <b>Salin</b>, dan mengirim teksnya ke grup kelas atau ke guru. Tombol <b>Bagikan progres</b> membuat kartu bergambar untuk dikirim; teks yang dibagikan juga memuat baris \"Kode untuk guru\".",
        "Guru membuka halaman jalur dan menekan tautan <b>Tampilan guru</b> di bagian \"Kirim progres ke guru\" (atau menambahkan #guru di ujung alamat).",
        f"Tempel semua kode, satu baris per siswa. Teks bagikan yang ditempel utuh juga terbaca: hanya baris kodenya (dimulai {J['kode']}2|) yang dipakai.",
        "Tekan <b>Tampilkan</b>. Semua diolah di peramban guru; tidak ada data yang dikirim ke mana pun."]))
    h.append("<h2>Membaca tabel</h2>" + table(["Kolom", "Arti", "Tindakan"], [list(r) for r in C.TAMPILAN]))
    h.append(box("guru", "Di bawah tabel", ul([
        "<b>Prasyarat yang belum lulus</b>: jumlah siswa per prasyarat. Bahas di awal pertemuan berikut bila banyak.",
        "<b>Miskonsepsi yang paling sering</b>: delapan teratas, dengan jumlah siswa dan berapa kali muncul. Pakai tabel Tanggapan Guru di bagian berikut.",
        "<b>Peringatan ID perangkat</b>: satu perangkat dipakai lebih dari satu nama."])) + "</section>")

    # ---------------------------------------------------------------- misconceptions
    h.append('<section class="page"><h1 class="sec">Katalog Miskonsepsi dan Tanggapan Guru</h1><p>Teks kolom kedua sama dengan kartu yang dilihat siswa saat jawabannya cocok dengan kesalahan itu.</p>')
    seen_in = {m: [] for m in J["miskonsepsi"]}
    for uid in UNIT:
        for m in C.unit_mis(uid):
            seen_in[m].append(f"U{UNIT_NO[uid]}")
    for sid in J["akhir"]["soal"]:
        if sid not in UNIT_OF:
            for m in C.item_mis(sid):
                if "Ujian" not in seen_in[m]:
                    seen_in[m].append("Ujian")
    h.append(table(["", "Miskonsepsi (kartu siswa)", "Muncul di", "Tanggapan guru"],
             [[m, f"<b>{t(x['judul'])}</b><br>{t(x['teks'])}", ", ".join(seen_in[m]), C.TANGGAPAN[m]] for m, x in J["miskonsepsi"].items()]) + "</section>")

    # ---------------------------------------------------------------- exam
    h.append(f'<section class="page"><h1 class="sec">Ujian Akhir</h1><p>{t(J["akhir"]["teks"])}</p>')
    fmt_name = {"isian": "Isian angka", "bertahap": "Bertahap", "pilihan-ganda": "Pilihan ganda", "pilihan-ganda-kompleks": "PG kompleks", "benar-salah": "Tepat/Tidak Tepat"}
    h.append(table(["No", "Soal", "Asal", "Format", "Setara TKA"],
             [[str(k + 1), sid, where(sid), fmt_name[ITEM[sid]["format"]], ITEM[sid].get("tka", {}).get("tipe", "–")] for k, sid in enumerate(J["akhir"]["soal"])]))
    n = len(J["akhir"]["soal"])
    h.append(f"<p>Setiap soal dikerjakan sekali. Skor = banyak benar dari {n}; nilai = skor : {n} × 100. Batas tuntas (KKTP) mengikuti ketentuan sekolah.</p>")
    h.append(box("guru", "Tindak lanjut", ul([
        "Kelompokkan siswa menurut miskonsepsi yang muncul, bukan hanya menurut nilai.",
        "Remedial: bahas miskonsepsi dengan tanggapan guru, lalu minta siswa mengerjakan ulangan yang muncul di beranda jalur (soal dengan angka baru).",
        "Pengayaan: soal setara TKA, atau menulis soal grafik sendiri lengkap dengan kunci dan pengecoh yang diberi nama kesalahannya."])) + "</section>")

    # ---------------------------------------------------------------- key
    h.append('<section class="page"><h1 class="sec">Kunci Jawaban Semua Soal</h1><p>Setiap soal punya beberapa varian dengan angka berbeda; siswa mendapat varian yang belum pernah dilihatnya. Gambar dan tabel ada di halaman jalur. Huruf pilihan sama dengan urutan di halaman.</p>')
    groups = [("Cek prasyarat dan jembatan", [s for p in J["prasyarat"] for s in p["cek"] + [p["jembatan"]["soal"]]])]
    groups += [(f"Unit {UNIT_NO[u['id']]}. {u['judul']}", C.unit_items(u)) for u in J["unit"]]
    groups += [("Soal setara TKA (ujian)", [s for s in J["akhir"]["soal"] if s not in UNIT_OF])]
    for title, ids in groups:
        rows = []
        for sid in ids:
            it = ITEM[sid]
            for k, v in enumerate(it["varian"]):
                rows.append([f"{sid}{'' if len(it['varian']) == 1 else ' · ' + 'abcdefgh'[k]}", short(v["soal"]), key_text(it, v)])
        h.append(f"<h2>{title}</h2>" + table(["Soal", "Pertanyaan (dipendekkan)", "Kunci"], rows, "kunci2"))
    h.append("</section>")

    # ---------------------------------------------------------------- notes
    h.append('<section class="page"><h1 class="sec">Catatan</h1>' + "".join(box("guru", c["judul"], ul([t(x) for x in c["items"]])) for c in J["catatan"]))
    h.append(box("guru", "Tentang panduan ini", ul([
        "Unit, miskonsepsi, soal ujian, dan kunci di panduan ini dibaca langsung dari berkas jalur (data/jalur/gerak.json), sehingga selalu sama dengan halaman.",
        "Rencana pertemuan, kegiatan kelas, tanggapan guru, dan tiket keluar adalah saran; sesuaikan dengan kelas dan jadwal sekolah.",
        "Semua angka baru di panduan ini (tiket keluar dan contoh kegiatan) diperiksa ulang dengan perhitungan komputer."])) + "</section>")
    h.append("</body></html>")
    html_ = "".join(h)
    assert not re.search(r"\bundefined\b|None<", html_)
    OUT.write_text(html_, encoding="utf-8")
    print("pertemuan:", len(P), "varian di kunci:", n_var)


build()
