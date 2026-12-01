"""
Tes untuk services/cache.py.

Waktu dibuat palsu (bisa dimajukan manual), jadi tes kedaluwarsa berjalan
instan tanpa time.sleep().
"""

import unittest

from services.cache import TTLCache


class JamPalsu:
    """Pengganti time.monotonic() yang bisa dimajukan sesuai kebutuhan tes."""

    def __init__(self, awal: float = 1_000.0):
        self.sekarang = awal

    def __call__(self) -> float:
        return self.sekarang

    def maju(self, detik: float) -> None:
        self.sekarang += detik


class TestTTLCache(unittest.TestCase):
    """Menguji perilaku dasar cache berdurasi."""

    def setUp(self):
        self.jam = JamPalsu()
        self.cache = TTLCache(ttl_detik=30, max_entri=3, jam_sekarang=self.jam)

    def test_kunci_tidak_ada_mengembalikan_none(self):
        self.assertIsNone(self.cache.get("tidak-ada"))

    def test_nilai_tersimpan_bisa_diambil_lagi(self):
        self.cache.set("kunci", {"a": 1})

        self.assertEqual(self.cache.get("kunci"), {"a": 1})

    def test_kedaluwarsa_setelah_ttl_habis(self):
        self.cache.set("kunci", "nilai")

        self.jam.maju(29.9)
        self.assertEqual(self.cache.get("kunci"), "nilai")  # belum kedaluwarsa

        self.jam.maju(0.1)  # total tepat 30 detik
        self.assertIsNone(self.cache.get("kunci"))

    def test_entri_kedaluwarsa_dibuang_dari_memori(self):
        self.cache.set("kunci", "nilai")
        self.jam.maju(31)

        self.cache.get("kunci")

        self.assertEqual(self.cache.ukuran, 0)

    def test_ttl_nol_mematikan_cache(self):
        cache_mati = TTLCache(ttl_detik=0, jam_sekarang=self.jam)

        cache_mati.set("kunci", "nilai")

        self.assertFalse(cache_mati.aktif)
        self.assertIsNone(cache_mati.get("kunci"))
        self.assertEqual(cache_mati.ukuran, 0)

    def test_batas_entri_membuang_yang_paling_lama(self):
        self.cache.set("a", 1)
        self.jam.maju(1)
        self.cache.set("b", 2)
        self.jam.maju(1)
        self.cache.set("c", 3)
        self.jam.maju(1)
        # Cache penuh (maks 3); entri "a" paling lama harus dibuang.
        self.cache.set("d", 4)

        self.assertIsNone(self.cache.get("a"))
        self.assertEqual(self.cache.get("d"), 4)
        self.assertEqual(self.cache.ukuran, 3)

    def test_hapus_dan_clear(self):
        self.cache.set("a", 1)
        self.cache.set("b", 2)

        self.cache.hapus("a")
        self.assertIsNone(self.cache.get("a"))

        self.cache.clear()
        self.assertEqual(self.cache.ukuran, 0)

    def test_reset_statistik_tidak_menghapus_isi(self):
        """Statistik bisa dinolkan terpisah tanpa membuang data cache."""
        self.cache.set("a", 1)
        self.cache.get("a")

        self.cache.reset_statistik()

        info = self.cache.info()
        self.assertEqual((info["hit"], info["miss"]), (0, 0))
        self.assertEqual(info["entri"], 1)

    def test_statistik_hit_dan_miss(self):
        self.cache.set("a", 1)
        self.cache.get("a")  # hit
        self.cache.get("b")  # miss

        info = self.cache.info()

        self.assertEqual(info["hit"], 1)
        self.assertEqual(info["miss"], 1)
        self.assertEqual(info["hitRate"], 0.5)
        self.assertEqual(info["entri"], 1)
        self.assertEqual(info["ttlDetik"], 30)

    def test_parameter_tidak_valid_ditolak(self):
        with self.assertRaises(ValueError):
            TTLCache(ttl_detik=-1)
        with self.assertRaises(ValueError):
            TTLCache(max_entri=0)


if __name__ == "__main__":
    unittest.main()
