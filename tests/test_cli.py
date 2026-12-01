"""
Tes untuk fungsi bantu CLI (cli.py).

Yang diuji adalah bagian murni/pengolahan data — bagian yang membaca input
terminal tidak diuji di sini karena hanya memanggil fungsi-fungsi ini.
"""

import unittest

import cli

SEKARANG = 1_800_000_000
SEHARI = 86_400


class TestCariMatkul(unittest.TestCase):
    """Pencarian mata kuliah berdasarkan kata kunci."""

    def setUp(self):
        self.courses = [
            {"id": 1, "fullname": "Dasar-Dasar Pemrograman 1", "shortname": "DDP1"},
            {"id": 2, "fullname": "Matematika Dasar 1", "shortname": "MATDAS1"},
            {"id": 3, "fullname": "Mata Kuliah Tersembunyi", "shortname": "HIDDEN", "visible": 0},
        ]

    def test_kata_kunci_cocok_pada_nama_panjang(self):
        hasil = cli.cari_matkul(self.courses, "pemrograman")

        self.assertEqual([c["id"] for c in hasil], [1])

    def test_kata_kunci_cocok_pada_nama_pendek(self):
        hasil = cli.cari_matkul(self.courses, "MATDAS")

        self.assertEqual([c["id"] for c in hasil], [2])

    def test_tidak_peduli_huruf_besar_kecil(self):
        self.assertEqual(len(cli.cari_matkul(self.courses, "ddp")), 1)
        self.assertEqual(len(cli.cari_matkul(self.courses, "DDP")), 1)

    def test_mata_kuliah_tersembunyi_selalu_dibuang(self):
        hasil = cli.cari_matkul(self.courses, "tersembunyi")

        self.assertEqual(hasil, [])

    def test_kata_kunci_kosong_menampilkan_semua_yang_terlihat(self):
        hasil = cli.cari_matkul(self.courses, "   ")

        self.assertEqual([c["id"] for c in hasil], [1, 2])

    def test_daftar_kosong_tidak_error(self):
        self.assertEqual(cli.cari_matkul([], "apa saja"), [])
        self.assertEqual(cli.cari_matkul(None, "apa saja"), [])


class TestFilterDeadline(unittest.TestCase):
    """Penyaringan tugas dalam rentang N hari."""

    def setUp(self):
        self.events = [
            {"id": 1, "name": "Sudah lewat", "timestart": SEKARANG - SEHARI},
            {"id": 2, "name": "Besok", "timestart": SEKARANG + SEHARI},
            {"id": 3, "name": "Tiga hari lagi", "timestart": SEKARANG + 3 * SEHARI},
            {"id": 4, "name": "Dua puluh hari lagi", "timestart": SEKARANG + 20 * SEHARI},
            {"id": 5, "name": "Tanpa tenggat", "timestart": 0},
        ]

    def test_hanya_dalam_rentang_hari(self):
        hasil = cli.filter_deadline(self.events, 7, SEKARANG)

        self.assertEqual([e["id"] for e in hasil], [2, 3])

    def test_rentang_satu_hari(self):
        hasil = cli.filter_deadline(self.events, 1, SEKARANG)

        self.assertEqual([e["id"] for e in hasil], [2])

    def test_tugas_lewat_dan_tanpa_tenggat_dibuang(self):
        hasil = cli.filter_deadline(self.events, 30, SEKARANG)

        self.assertNotIn(1, [e["id"] for e in hasil])
        self.assertNotIn(5, [e["id"] for e in hasil])

    def test_hasil_urut_dari_tenggat_terdekat(self):
        hasil = cli.filter_deadline(self.events, 30, SEKARANG)

        waktu = [e["timestart"] for e in hasil]
        self.assertEqual(waktu, sorted(waktu))


class TestPetaNilai(unittest.TestCase):
    """Konversi respons grade overview menjadi kamus nilai."""

    def test_nilai_dipetakan_per_mata_kuliah(self):
        data = {"grades": [{"courseid": 1, "grade": "A"}, {"courseid": 2, "grade": "B+"}]}

        self.assertEqual(cli.peta_nilai(data), {1: "A", 2: "B+"})

    def test_nilai_kosong_menjadi_strip(self):
        data = {"grades": [{"courseid": 1, "grade": None}]}

        self.assertEqual(cli.peta_nilai(data), {1: "-"})

    def test_respons_tidak_lengkap_tidak_error(self):
        self.assertEqual(cli.peta_nilai({}), {})
        self.assertEqual(cli.peta_nilai(None), {})


class TestFormatSisaWaktu(unittest.TestCase):
    def test_menampilkan_teks_dan_urgensi(self):
        self.assertEqual(
            cli.format_sisa_waktu(SEKARANG + 3_600, SEKARANG), "1 jam lagi (critical)"
        )
        self.assertEqual(
            cli.format_sisa_waktu(SEKARANG - 10, SEKARANG), "Sudah lewat (overdue)"
        )


if __name__ == "__main__":
    unittest.main()
