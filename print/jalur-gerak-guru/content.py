"""Content of the teacher's guide (Panduan Guru) for the learning path Jalur Gerak Lurus (data/jalur/gerak.json).

Units, misconceptions, exam items and answer keys are read from the path file, so the guide follows it. This file adds
what the path does not hold: meeting plans, classroom activities, the teacher's response to each named mistake, how to
read the teacher view, and exit questions. check() verifies every reference into the path and re-derives every new number.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
J = json.loads((ROOT / "data/jalur/gerak.json").read_text(encoding="utf-8"))
UNIT = {u["id"]: u for u in J["unit"]}
ITEM = {it["id"]: it for it in J["soal"]}
PAGE_URL = "https://nugross190.github.io/Knowledge-Map-Project-Knovera/jalur-gerak.html"  # build.PAGES_URL + page
MENIT = 90  # one meeting = 2 × 45 minutes


def unit_items(u):
    """Every item a unit's cards use: kait, bersama, sendiri."""
    return [u["kait"]["soal"], u["bersama"]] + u["sendiri"]


def item_mis(sid):
    """Misconception ids keyed anywhere in an item's variants."""
    out = set()
    for v in ITEM[sid]["varian"]:
        s = v.get("salah")
        if isinstance(s, dict):
            out |= set(s.values())
        elif isinstance(s, list):
            out |= {x["m"] for x in s}
        for st in v.get("langkah", []):
            out |= {x["m"] for x in st.get("salah", [])}
    return out


def unit_mis(uid):
    out = set()
    for sid in unit_items(UNIT[uid]):
        out |= item_mis(sid)
    return sorted(out)


# ------------------------------------------------------------------ meetings
# alur rows: (minutes, teacher, students); minutes add up to MENIT.
PERTEMUAN = [
    dict(judul="Orientasi, Cek Prasyarat, dan Paket 1",
         paket="K1", unit=["U1", "U2", "U3", "U8"],
         persiapan=["Pastikan setiap siswa memakai satu perangkat dan satu peramban yang sama sampai jalur selesai (progres tersimpan di peramban itu).",
                    "Buka halaman jalur sekali di setiap perangkat sebelum kelas bila sinyal lemah.",
                    "Selotip kertas untuk garis lurus di lantai (0 sampai 10 langkah) dan bendera kertas sebagai titik acuan.",
                    "Grup kelas (misalnya WhatsApp) untuk mengumpulkan kode teks progres."],
         alur=[(10, "Jelaskan cara kerja jalur: isi nama dan kelas (tidak bisa diganti), kartu satu per satu, tombol Bantuan, kotak keyakinan, Kartu materi boleh dibuka.",
                "Membuka halaman, mengisi nama dan kelas."),
               (10, "Kegiatan pembuka Unit 1 (titik acuan di lantai), lihat bagian Kegiatan Kelas.", "Menjawab pertanyaan guru tentang posisi dari titik acuan berbeda."),
               (10, "Siswa mengerjakan Cek Prasyarat. Keliling; siswa yang mendapat kartu jembatan dibiarkan membacanya sendiri dulu.", "Mengerjakan cek prasyarat dan jembatan bila muncul."),
               (45, "Siswa mengerjakan Paket 1 (Unit 1–4) dengan kecepatan masing-masing. Datangi siswa yang lama di satu kartu atau sering membuka contoh kembar. Unit 4 (konversi kelajuan) boleh diselesaikan di rumah.",
                "Mengerjakan kartu: kait, media, contoh, kerjakan bersama, latihan mandiri, ringkasan."),
               (10, "Diskusi kelas: kait Unit 3 (Ani dan Budi). Tanyakan mengapa kecepatan rata-rata Budi nol.", "Menjelaskan perbedaan kelajuan dan kecepatan dengan kata sendiri."),
               (5, "Tiket keluar dan minta siswa mengirim kode teks progres.", "Menjawab tiket keluar, menekan Buat kode teks, mengirim ke grup.")],
         tiket=("Andi berjalan 8 m ke timur lalu 3 m ke barat dalam 10 s. Arah timur positif. Berapa kelajuan rata-rata dan kecepatan rata-ratanya?",
                "Kelajuan rata-rata 1,1 m/s; kecepatan rata-rata +0,5 m/s (ke timur)."),
         pantau=["Kolom Prasyarat: siswa dengan ✗ pada \"Bilangan negatif\" akan kesulitan di Unit 1–2; dampingi sejak awal. Siswa dengan ✗ pada \"Konversi satuan\" akan terbantu Unit 4.",
                 "Kolom Paket 1 di bawah separuh setelah 45 menit: minta siswa melanjutkan di rumah sebelum Pertemuan 2.",
                 "Miskonsepsi yang sering muncul di paket ini: jarak dan perpindahan tertukar, tanda arah hilang, kelajuan dan kecepatan tertukar, konversi km/jam terbalik (M09), dan membandingkan angka tanpa menyamakan satuan (M27)."],
         rumah="Selesaikan Paket 1 bila belum selesai. Kerjakan ulangan yang muncul di beranda jalur."),
    dict(judul="Paket 2: Percepatan",
         paket="K2", unit=["U4", "U5"],
         persiapan=["Tutup botol atau koin (sekitar 8 buah per kelompok) dan ponsel dengan aplikasi metronom (atau tepuk tangan tiap detik).",
                    "Lorong atau halaman lurus sepanjang 10–15 m."],
         alur=[(10, "Ulas tiket keluar Pertemuan 1 dan dua miskonsepsi Paket 1 yang paling sering di tampilan guru.", "Memperbaiki jawaban tiket keluar."),
               (20, "Kegiatan Jejak Tutup Botol (Unit 4–5), lihat bagian Kegiatan Kelas.", "Berjalan makin cepat dan makin lambat; menaruh tutup botol tiap detik; membandingkan jaraknya."),
               (45, "Siswa mengerjakan Paket 2 (Unit 4–5).", "Mengerjakan kartu Unit 4 dan 5."),
               (10, "Diskusi: \"Percepatan negatif selalu memperlambat. Setuju?\" Pakai contoh bus yang bergerak ke barat.", "Memberi contoh percepatan negatif yang mempercepat."),
               (5, "Tiket keluar; minta kode teks progres.", "Menjawab dan mengirim kode.")],
         tiket=("Arah timur positif. Sepeda bergerak ke barat; kecepatannya berubah dari −6 m/s menjadi −10 m/s dalam 2 s. Berapa percepatannya? Dipercepat atau diperlambat?",
                "a = −2 m/s²; dipercepat (v dan a sama-sama negatif)."),
         pantau=["Miskonsepsi \"tanda percepatan dibaca langsung\" (M10) adalah inti paket ini. Jika banyak siswa terkena, ulang tabel tanda v dan a di papan.",
                 "Kolom Yakin salah tinggi menandakan miskonsepsi, bukan salah hitung; dahulukan siswa ini.",
                 "Menit Paket 2 jauh di atas 15 menit bukan masalah selama paket selesai; menit sangat kecil dengan banyak \"dibantu\" perlu dicek."],
         rumah="Selesaikan Paket 2. Kerjakan ulangan yang muncul di beranda."),
    dict(judul="Paket 3: Grafik Gerak",
         paket="K3", unit=["U6", "U7"],
         persiapan=["Meteran atau selotip bertanda tiap 1 m sepanjang 6 m di depan kelas, dan stopwatch.",
                    "Kartu grafik x–t dan v–t yang digambar di papan atau kertas besar (contoh di bagian Kegiatan Kelas)."],
         alur=[(10, "Ulas tiket keluar Pertemuan 2.", "Memperbaiki jawaban."),
               (20, "Kegiatan Grafik Tubuh (Unit 6), lihat bagian Kegiatan Kelas.", "Berjalan mengikuti grafik x–t; menebak grafik dari gerak teman."),
               (45, "Siswa mengerjakan Paket 3 (Unit 6–7).", "Mengerjakan kartu Unit 6 dan 7."),
               (10, "Diskusi: bandingkan garis mendatar pada grafik x–t dan v–t.", "Menjelaskan perbedaannya."),
               (5, "Tiket keluar; minta kode teks progres.", "Menjawab dan mengirim kode.")],
         tiket=("Grafik v–t sebuah sepeda naik lurus dari 0 ke 10 m/s dalam 5 s, lalu mendatar di 10 m/s sampai t = 8 s. Berapa percepatan pada 5 s pertama dan perpindahan selama 8 s?",
                "a = 2 m/s²; perpindahan = 25 + 30 = 55 m."),
         pantau=["M16 (grafik x–t dibaca seperti gambar jalan) dan M17 (garis datar v–t dikira diam) adalah tanda siswa belum membedakan kedua grafik.",
                 "M18 (perpindahan dihitung v × t) muncul di soal luas; ulang cara membagi luas menjadi segitiga dan persegi panjang.",
                 "Siswa yang selesai cepat dapat mengerjakan ulangan atau membantu teman tanpa memberi jawaban."],
         rumah="Selesaikan Paket 3. Kerjakan ulangan yang muncul di beranda."),
    dict(judul="Ujian Akhir dan Tindak Lanjut",
         paket=None, unit=[],
         persiapan=["Pastikan semua siswa sudah menyelesaikan ketiga paket (cek tampilan guru). Siswa yang belum selesai tetap bisa membuka ujian, tetapi sebaiknya menyelesaikan paket dulu.",
                    "Daftar miskonsepsi kelas dari tampilan guru dan tabel Tanggapan Guru di panduan ini."],
         alur=[(5, "Jelaskan aturan ujian: satu kali jawab tiap soal, tanpa bantuan; Kartu materi boleh dibuka dan dicatat.", "Membuka ujian akhir."),
               (30, f"Ujian akhir ({len(J['akhir']['soal'])} soal). Awasi agar siswa bekerja sendiri.", "Mengerjakan ujian."),
               (5, "Minta kode teks progres; tempel di tampilan guru.", "Mengirim kode."),
               (35, "Bagi kelas menurut hasil: kelompok remedial membahas miskonsepsi yang paling sering bersama guru; kelompok pengayaan mengerjakan tantangan.",
                "Remedial: memperbaiki soal yang salah dengan bantuan guru. Pengayaan: membuat soal grafik sendiri lengkap dengan kunci."),
               (15, "Refleksi kelas: kesalahan apa yang paling sering? Jelaskan jadwal ulangan (1, 3, 7, dan 21 hari).", "Menulis satu kesalahan yang paling sering dibuat dan cara menghindarinya.")],
         tiket=None,
         pantau=["Kolom Ujian: skor benar dari yang dijawab. Kolom TKA: jenis soal setara TKA yang dikuasai.",
                 "Kartu dibuka banyak saat ujian bukan pelanggaran; itu tanda siswa masih bergantung pada ringkasan.",
                 "Peringatan \"ID perangkat yang sama dipakai nama berbeda\" berarti satu perangkat dipakai dua siswa; cek apakah ujian dikerjakan sendiri."],
         rumah="Ulangan terjadwal muncul otomatis di beranda jalur. Minta siswa membuka jalur lagi besok, 3 hari, dan 7 hari kemudian."),
]

# ------------------------------------------------------------------ classroom activities per unit
KEGIATAN = {
    "U1": ("Titik acuan di lantai",
           ["Tempel selotip lurus di lantai dan beri tanda 0 sampai 10 (langkah) seperti patok jalan. Tiga siswa berdiri di tanda 2, 5, dan 8 sebagai \"Rumah\", \"Masjid\", dan \"Sekolah\".",
            "Taruh bendera kertas di Rumah. Tanya: \"Di mana posisi Sekolah?\" (+6). Pindahkan bendera ke Masjid dan tanya lagi (+3).",
            "Tanya: \"Berapa perpindahan dari Rumah ke Sekolah, dengan acuan Rumah dan dengan acuan Masjid?\" (+6 untuk keduanya).",
            "Tutup dengan pertanyaan kait: penumpang KRL bergerak atau diam?"]),
    "U2": ("Jalan bolak-balik",
           ["Pakai garis lantai yang sama. Seorang siswa mulai di 0, berjalan 6 langkah ke timur lalu 2 langkah ke barat.",
            "Kelas menuliskan jarak (8 langkah) dan perpindahan (+4 langkah) di papan tulis kecil atau kertas.",
            "Ulangi dengan gerak yang kembali ke titik awal (perpindahan 0)."]),
    "U8": ("Kelajuan jalan kaki dalam km/jam",
           ["Ukur lintasan 10 m di lorong. Seorang siswa berjalan biasa; temannya mencatat waktunya dengan stopwatch.",
            "Hitung kelajuannya dalam m/s, misalnya 10 m : 8 s = 1,25 m/s, lalu ubah ke km/jam: 1,25 × 3,6 = 4,5 km/jam.",
            "Bandingkan dengan motor di jalan kompleks yang melaju 36 km/jam (10 m/s): berapa kali lebih cepat? Ingatkan: bandingkan setelah satuannya sama."]),
    "U3": ("Dua rute, satu waktu",
           ["Dua siswa berangkat bersamaan dari tanda yang sama: satu berjalan lurus 10 langkah, satu berjalan 10 langkah lalu kembali 5 langkah, keduanya dalam 10 s (pakai stopwatch).",
            "Hitung bersama kelajuan rata-rata dan kecepatan rata-rata keduanya dalam langkah/s.",
            "Tanya: \"Siapa yang lebih cepat?\" Jawaban bergantung pada yang ditanya: kelajuan atau kecepatan."]),
    "U4": ("Jejak tutup botol",
           ["Siswa A berjalan di lintasan lurus. Siswa B berjalan di sampingnya dan menjatuhkan satu tutup botol tepat di kaki A setiap bunyi metronom (1 s).",
            "Putaran 1: A berjalan makin cepat. Putaran 2: A mulai cepat lalu makin lambat. Putaran 3: A berjalan tetap.",
            "Kelas membandingkan jarak antartutup: melebar (dipercepat), menyempit (diperlambat), sama (kecepatan tetap). Hubungkan dengan alat Jejak di Unit 4."]),
    "U5": ("Mengukur percepatan dari jejak",
           ["Ukur jarak antartutup botol dari putaran \"makin cepat\". Jarak tiap 1 s mendekati kecepatan rata-rata pada detik itu (m/s).",
            "Hitung selisih dua jarak berurutan: untuk percepatan tetap, selisih itu mendekati percepatan (m/s²) karena selangnya 1 s.",
            "Data siswa tidak akan rapi. Diskusikan mengapa (langkah tidak teratur, waktu jatuh tidak tepat) dan pakai rata-rata selisihnya."]),
    "U6": ("Grafik tubuh",
           ["Gambar grafik x–t di papan: naik 4 s (dari 0 ke 4 m), mendatar 2 s, turun 4 s kembali ke 0.",
            "Seorang siswa berjalan di depan kelas di sepanjang meteran untuk \"memerankan\" grafik itu, dengan aba-aba stopwatch. Kelas menilai: sudah sesuai atau belum?",
            "Balik: siswa lain berjalan bebas (maju, diam, mundur), kelas menggambar sketsa grafik x–t-nya."]),
    "U7": ("Dari grafik v–t ke cerita",
           ["Kelompok mendapat grafik v–t angkot (naik 4 s ke 12 m/s, tetap 6 s, turun 4 s ke 0).",
            "Kelompok menulis cerita perjalanan angkot (berangkat, melaju, berhenti di halte) dan menghitung jarak tempuhnya dari luas (120 m).",
            "Tukar cerita antar kelompok: kelompok lain menggambar grafik v–t dari cerita itu."]),
}

# ------------------------------------------------------------------ teacher response per misconception
TANGGAPAN = {
    "M01": "Minta siswa menyebut \"terhadap apa\" setiap kali menyatakan bergerak atau diam. Pakai contoh penumpang KRL dan kegiatan titik acuan.",
    "M02": "Tulis rumus di papan: posisi = angka benda − angka titik acuan. Cek dengan arah: benda di timur acuan harus positif.",
    "M03": "Bedakan \"angka patok\" dan \"posisi\". Tutupi angka patok dan minta siswa menghitung langkah dari bendera acuan.",
    "M04": "Wajibkan dua baris terpisah: \"jarak = …\" dan \"perpindahan = …\". Ulangi gerak bolak-balik di lantai.",
    "M05": "Minta siswa menulis arah positif di pojok jawaban. Jawaban tanpa tanda pada besaran vektor dianggap belum selesai.",
    "M06": "Ucapkan berulang: \"akhir dikurangi awal\". Cek dengan arah gerak: bergerak ke timur harus positif.",
    "M07": "Hubungkan kata: kelajuan–jarak, kecepatan–perpindahan. Pakai kait Ani dan Budi.",
    "M08": "Periksa satuan: m dibagi s menjadi m/s. Jika satuan jawabannya m atau m·s, ada yang terlewat.",
    "M09": "Ingatkan: m/s lebih besar dari km/jam (1 m/s = 3,6 km/jam). Bila hasil konversi ke m/s lebih besar, arahnya terbalik.",
    "M10": "Pakai tabel tanda v dan a. Beri contoh bus ke barat (v negatif) yang mengerem (a positif) dan yang makin cepat (a negatif).",
    "M11": "Tanyakan: \"Apakah kecepatannya berubah?\" Jika tidak, percepatan nol walaupun benda sangat cepat (pesawat 250 m/s).",
    "M12": "Sama dengan M06: Δv = v akhir − v awal. Mengerem harus menghasilkan Δv berlawanan tanda dengan v.",
    "M13": "Minta siswa menulis v₀ dan v terpisah sebelum menghitung. Untuk benda yang mulai bergerak, tulis v₀ = 0 secara eksplisit.",
    "M14": "Tandai dua ujung ruas di grafik dan tulis selisihnya. Kemiringan selalu \"selisih dibagi selisih\".",
    "M15": "Ucapkan: \"tegak dibagi mendatar\". Satuan membantu: Δx : Δt memberi m/s.",
    "M16": "Kegiatan grafik tubuh: siswa berjalan mengikuti grafik x–t; garis datar berarti berdiri diam.",
    "M17": "Bandingkan garis datar pada grafik x–t (diam) dan grafik v–t (kecepatan tetap) berdampingan di papan.",
    "M18": "Gambar luas di bawah grafik dengan arsiran dan bagi menjadi bangun sederhana. v × t hanya untuk persegi panjang (kecepatan tetap).",
    "M19": "Selalu baca label sumbu tegak dulu: x (posisi) atau v (kecepatan).",
    "M20": "Minta siswa mengubah menit ke jam sebelum menghitung; tulis \"20 menit = 1/3 jam\" sebagai baris sendiri.",
    "M21": "Ajarkan urutan: cari t di sumbu mendatar, naik ke garis, lalu geser ke sumbu tegak. Nilai jawaban dari sumbu tegak.",
    "M22": "Pisahkan tiga hal di grafik v–t: nilai = kecepatan, kemiringan = percepatan, luas = perpindahan. Tulis di papan sebagai tabel.",
    "M23": "Peragakan: tepuk tangan saat \"kucing muncul\", siswa baru boleh berhenti setelah bereaksi. Selama reaksi, kendaraan masih melaju.",
    "M24": "Ulangi kegiatan titik acuan: pindahkan bendera dan tunjukkan bahwa selisih dua posisi tidak berubah.",
    "M25": "Tanyakan: \"Saat mengerem, apakah kecepatannya berubah?\" Jika ya, ada percepatan, arahnya berlawanan dengan gerak.",
    "M27": "Tulis kedua kelajuan dalam satuan yang sama sebelum membandingkan. Contoh di papan: 36 km/jam dan 12 m/s; tanyakan dulu mana yang lebih cepat, lalu ubah 36 km/jam menjadi 10 m/s.",
    "M28": "Tulis rantainya: 1 jam = 60 menit = 3.600 s. Untuk m/s, waktu selalu dalam sekon.",
    "M26": "Gambar kedua mobil sebagai dua panah dari garis start; jarak antarmobil adalah selisih panjang kedua panah.",
}

# ------------------------------------------------------------------ reading the teacher view
TAMPILAN = [
    ("Prasyarat", "✓ lulus, ✓* lulus setelah jembatan, ✗ belum lulus, · belum dicek; satu tanda per prasyarat (P1–P4).", "Siswa dengan ✗ didampingi pada unit yang memakai prasyarat itu."),
    ("Paket 1, 2, 3", "Jenis latihan yang dikuasai (Bisa atau Kuat) dari jumlahnya; hijau = semua, kuning = sebagian, abu-abu = belum.", "Paket kuning di akhir pertemuan menjadi tugas rumah."),
    ("TKA", "Soal setara TKA yang dikuasai dari tiga soal.", "Bahas pengecoh soal TKA yang paling sering dipilih."),
    ("Ujian", "Benar/dijawab pada ujian akhir; \"-\" berarti belum ujian.", "Dasar pengelompokan remedial dan pengayaan."),
    ("Menit", "Waktu aktif per paket dan ujian (jeda lebih dari tiga menit tidak dihitung).", "Menit jauh di bawah rata-rata kelas dengan banyak latihan dibantu: cek cara siswa bekerja."),
    ("Kartu dibuka", "Berapa kali Kartu materi dibuka.", "Banyak membuka kartu bukan pelanggaran; itu tanda siswa butuh ringkasan."),
    ("Yakin salah", "Jawaban salah yang ditandai Yakin.", "Angka tinggi berarti miskonsepsi kuat; dahulukan dalam umpan balik."),
]

EXTRA = [
    "Progres tersimpan di peramban siswa. Mode penyamaran, menghapus data situs, atau berganti perangkat membuat progres hilang.",
    "Nama dan kelas dikunci setelah diisi. Untuk mengganti, siswa menghapus progres dan mulai lagi.",
    "Kartu progres dan kode teks adalah alat pantau, bukan rekaman ujian resmi; keduanya tidak aman dari pemalsuan.",
    "Halaman menargetkan sekitar 15 menit per paket. Untuk kelas yang baru pertama kali memakai jalur, sediakan 30–45 menit per paket.",
]


def check():
    def close(a, b, t=1e-9):
        assert abs(a - b) <= t, (a, b)

    for p in PERTEMUAN:
        assert sum(m for m, *_ in p["alur"]) == MENIT, p["judul"]
        if p["paket"]:
            pk = next(x for x in J["paket"] if x["id"] == p["paket"])
            assert pk["unit"] == p["unit"], p["judul"]
    assert [u for p in PERTEMUAN for u in p["unit"]] == [u["id"] for u in J["unit"]]
    assert set(KEGIATAN) == set(UNIT)
    assert set(TANGGAPAN) == set(J["miskonsepsi"])
    used = set()
    for uid in UNIT:
        used |= set(unit_mis(uid))
    for sid in J["akhir"]["soal"]:
        used |= item_mis(sid)
    assert used <= set(J["miskonsepsi"])
    # exit tickets
    close((8 + 3) / 10, 1.1); close((8 - 3) / 10, 0.5)                    # P1
    close((-10 - (-6)) / 2, -2); assert (-10) * (-2) > 0                   # P2: same sign -> speeding up
    close(10 / 5, 2); close(5 * 10 / 2 + 10 * 3, 55)                      # P3
    # activities
    assert (8 - 2, 8 - 5) == (6, 3)                                        # U1: Sekolah from Rumah and from Masjid
    assert (6 + 2, 6 - 2) == (8, 4)                                        # U2
    close(10 / 8 * 3.6, 4.5); close(36 / 3.6, 10)                       # U8 walking speed, motor in the activity
    close(4 * 12 / 2 + 12 * 6 + 4 * 12 / 2, 120)                          # U7 angkot
    assert math.isclose(3.6, 3600 / 1000)                                  # M09 note: 1 m/s = 3,6 km/jam
    return True
