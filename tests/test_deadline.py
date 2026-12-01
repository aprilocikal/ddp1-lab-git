"""
Tes untuk services/deadline.py.

Fokus tes ini adalah batas (boundary) waktu: tepat 0 detik, tepat 1 jam,
tepat 1 hari, tepat 3 hari. Bagian inilah yang paling rawan salah hitung,
dan sekarang dikunci supaya tidak berubah tanpa sengaja.
"""

import time
import unittest

from services import deadline


class TestHitungSisaDetik(unittest.TestCase):
    """Menguji perhitungan dasar sisa waktu."""

    def test_selisih_dihitung_dari_sekarang(self):
        self.assertEqual(deadline.hitung_sisa_detik(2_000, sekarang=1_000), 1_000)

    def test_tanpa_timestart_menghasilkan_none(self):
        """Event tanpa jam mulai tidak punya sisa waktu."""
        self.assertIsNone(deadline.hitung_sisa_detik(None))
        self.assertIsNone(deadline.hitung_sisa_detik(0))

    def test_sekarang_default_memakai_waktu_sekarang(self):
        """Tanpa parameter `sekarang`, fungsi memakai jam sistem."""
        timestart = int(time.time()) + 600

        sisa = deadline.hitung_sisa_detik(timestart)

        assert sisa is not None
        self.assertAlmostEqual(sisa, 600, delta=5)


class TestKlasifikasiUrgensi(unittest.TestCase):
    """Menguji empat label urgensi pada titik-titik batas."""

    def test_sudah_lewat(self):
        self.assertEqual(deadline.klasifikasi_urgensi(-1), deadline.OVERDUE)
        self.assertEqual(deadline.klasifikasi_urgensi(-86_400), deadline.OVERDUE)

    def test_tepat_nol_detik_masih_critical(self):
        """Tepat pada jam deadline belum dianggap lewat."""
        self.assertEqual(deadline.klasifikasi_urgensi(0), deadline.CRITICAL)

    def test_kurang_dari_24_jam_critical(self):
        self.assertEqual(deadline.klasifikasi_urgensi(3_600), deadline.CRITICAL)
        self.assertEqual(deadline.klasifikasi_urgensi(23 * 3_600), deadline.CRITICAL)

    def test_tepat_24_jam_naik_ke_warning(self):
        self.assertEqual(deadline.klasifikasi_urgensi(24 * 3_600), deadline.WARNING)

    def test_kurang_dari_3_hari_warning(self):
        self.assertEqual(deadline.klasifikasi_urgensi(2 * 86_400), deadline.WARNING)

    def test_tepat_3_hari_normal(self):
        self.assertEqual(deadline.klasifikasi_urgensi(3 * 86_400), deadline.NORMAL)

    def test_tanpa_data_dianggap_normal(self):
        self.assertEqual(deadline.klasifikasi_urgensi(None), deadline.NORMAL)


class TestFormatSisaWaktu(unittest.TestCase):
    """Menguji teks yang dibaca langsung oleh pengguna."""

    def test_lewat(self):
        self.assertEqual(deadline.format_sisa_waktu(-10), "Sudah lewat")

    def test_kurang_dari_semenit(self):
        """30 detik lagi tidak boleh dibulatkan menjadi 'Sudah lewat'."""
        self.assertEqual(deadline.format_sisa_waktu(30), "0 menit lagi")

    def test_menit(self):
        self.assertEqual(deadline.format_sisa_waktu(45 * 60), "45 menit lagi")

    def test_jam(self):
        self.assertEqual(deadline.format_sisa_waktu(59 * 60), "59 menit lagi")
        self.assertEqual(deadline.format_sisa_waktu(3_600), "1 jam lagi")
        self.assertEqual(deadline.format_sisa_waktu(7 * 3_600), "7 jam lagi")

    def test_hari(self):
        self.assertEqual(deadline.format_sisa_waktu(86_400), "1 hari lagi")
        self.assertEqual(deadline.format_sisa_waktu(5 * 86_400 + 7_200), "5 hari lagi")

    def test_tanpa_deadline(self):
        self.assertEqual(deadline.format_sisa_waktu(None), "Tanpa tenggat")


class TestRingkasDeadline(unittest.TestCase):
    """Menguji fungsi gabungan yang dipakai router."""

    def test_semua_kunci_tersedia(self):
        hasil = deadline.ringkas_deadline(10_000, sekarang=4_000)

        self.assertEqual(
            set(hasil),
            {"secondsLeft", "hoursLeft", "daysLeft", "urgency", "timeLeftText"},
        )
        self.assertEqual(hasil["secondsLeft"], 6_000)
        self.assertEqual(hasil["hoursLeft"], 1)
        self.assertEqual(hasil["daysLeft"], 0)
        self.assertEqual(hasil["urgency"], deadline.CRITICAL)
        self.assertEqual(hasil["timeLeftText"], "1 jam lagi")

    def test_sisa_negatif_tidak_menghasilkan_angka_minus(self):
        """hoursLeft/daysLeft tidak boleh negatif agar tampilan tetap rapi."""
        hasil = deadline.ringkas_deadline(1_000, sekarang=90_000)

        self.assertEqual(hasil["hoursLeft"], 0)
        self.assertEqual(hasil["daysLeft"], 0)
        self.assertEqual(hasil["urgency"], deadline.OVERDUE)
        self.assertEqual(hasil["timeLeftText"], "Sudah lewat")

    def test_tanpa_timestart(self):
        hasil = deadline.ringkas_deadline(None)

        self.assertIsNone(hasil["hoursLeft"])
        self.assertEqual(hasil["urgency"], deadline.NORMAL)
        self.assertEqual(hasil["timeLeftText"], "Tanpa tenggat")


if __name__ == "__main__":
    unittest.main()
