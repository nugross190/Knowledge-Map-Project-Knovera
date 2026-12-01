"""Exam paper (naskah soal) for the 30-item Fisika kelas X test laid out in print/kisi-kisi-fisika-x/.

The items, their order and their variants come from the blueprint, which reads them from data/jalur/*.json. Figures are
drawn by the path pages' own code (templates/_jalur.html) and stored in figs.json by figs.mjs, so the paper shows the
same drawings as the site.

Usage (from the repository root):
    python print/naskah-fisika-x/content.py > print/naskah-fisika-x/need.json     # items that need a figure
    NODE_PATH="$(npm root -g)" node print/naskah-fisika-x/figs.mjs print/naskah-fisika-x/need.json print/naskah-fisika-x/figs.json
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("kisi_kisi_fisika_x", HERE.parent / "kisi-kisi-fisika-x" / "content.py")
K = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(K)

FIGS_FILE = HERE / "figs.json"
WAKTU = K.WAKTU
PETUNJUK = [
    "Tulis nama, kelas, dan nomor absen pada tempat yang disediakan.",
    f"Waktu mengerjakan {WAKTU} menit. Jumlah soal 30: Bagian A (No 1–20) dan Bagian B, soal setara TKA (No 21–30).",
    "Pilihan ganda: pilih satu jawaban yang paling tepat.",
    "Pilihan ganda kompleks: jawaban benar lebih dari satu; pilih semua yang benar.",
    "Tepat/Tidak Tepat: beri tanda pada salah satu kolom untuk setiap pernyataan.",
    "Kerjakan sendiri. Kalkulator tidak diperlukan; semua angka dibuat agar dapat dihitung dengan tangan.",
]


def items():
    """[(no, id, path name, item, variant)] in exam order; multiple-choice options as arranged by the blueprint."""
    S = K.susun()
    return [(r[0], r[1], r[2], r[8], S[r[0]]) for r in K.rows()]


def need():
    """Items with a figure: [{id, page, varian}] for figs.mjs."""
    return [{"id": sid, "page": f"jalur-{name}.html", "varian": K.rows()[no - 1][9]} for no, sid, name, it, v in items() if it.get("fig")]


def figs():
    return json.loads(FIGS_FILE.read_text(encoding="utf-8"))


def check():
    assert K.check()
    rows = items()
    assert len(rows) == 30
    assert all(it["format"] in ("pilihan-ganda", "pilihan-ganda-kompleks", "benar-salah") for _, _, _, it, _ in rows)
    f = figs()
    want = {n["id"]: n["varian"] for n in need()}
    assert set(f) == set(want), (set(f) ^ set(want))                         # figs.json is current
    for sid, vi in want.items():
        assert f[sid]["varian"] == vi and "<svg" in f[sid]["soal"] and "<svg" in f[sid]["bahas"], sid
    return True


if __name__ == "__main__":
    json.dump(need(), sys.stdout, ensure_ascii=False, indent=1)
