"""
Tes untuk cache pada services/moodle.py.

Panggilan HTTP ke SCELE diganti fungsi tiruan yang menghitung berapa kali
dipanggil, sehingga bisa dibuktikan bahwa cache benar-benar menghemat request.
"""

import asyncio
import unittest
from unittest.mock import patch

from services import moodle


class ResponsPalsu:
    """Tiruan objek httpx.Response: cukup punya method .json()."""

    def __init__(self, data):
        self._data = data

    def json(self):
        return self._data


class TestCachePanggilanMoodle(unittest.TestCase):
    """Memastikan cache dipakai, bisa dilewati, dan tidak bocor antar pengguna."""

    def setUp(self):
        # Cache harus bersih di awal setiap tes agar hitungannya pasti.
        moodle.reset_cache()
        self.jumlah_request = 0

    def _pasang_fetch_palsu(self, data):
        """Ganti _fetch_with_retry dengan tiruan yang menghitung panggilan."""

        async def fetch_palsu(client, method, url, **kwargs):
            self.jumlah_request += 1
            return ResponsPalsu(data)

        return patch("services.moodle._fetch_with_retry", new=fetch_palsu)

    def test_panggilan_kedua_dilayani_cache(self):
        with self._pasang_fetch_palsu([{"id": 1, "fullname": "DDP 1"}]):
            pertama = asyncio.run(moodle.get_courses("token-a", "1"))
            kedua = asyncio.run(moodle.get_courses("token-a", "1"))

        self.assertEqual(self.jumlah_request, 1)  # SCELE hanya dihubungi sekali
        self.assertEqual(pertama, kedua)

    def test_force_refresh_melewati_cache(self):
        with self._pasang_fetch_palsu({"events": []}):
            asyncio.run(moodle.get_upcoming_events("token-a"))
            asyncio.run(moodle.get_upcoming_events("token-a"))
            asyncio.run(moodle.get_upcoming_events("token-a", force_refresh=True))

        self.assertEqual(self.jumlah_request, 2)

    def test_parameter_berbeda_tidak_berbagi_cache(self):
        """Mata kuliah berbeda harus menghasilkan request berbeda."""
        with self._pasang_fetch_palsu([]):
            asyncio.run(moodle.get_course_contents("token-a", 10))
            asyncio.run(moodle.get_course_contents("token-a", 11))

        self.assertEqual(self.jumlah_request, 2)

    def test_token_berbeda_tidak_berbagi_cache(self):
        """Cache tidak boleh membocorkan data antar pengguna."""
        with self._pasang_fetch_palsu([]):
            asyncio.run(moodle.get_courses("token-a", "1"))
            asyncio.run(moodle.get_courses("token-b", "1"))

        self.assertEqual(self.jumlah_request, 2)

    def test_respons_error_tidak_disimpan_di_cache(self):
        """Token kedaluwarsa tidak boleh 'menempel' di cache selama TTL."""
        error_moodle = {"exception": "moodle_exception", "message": "Invalid token"}

        with self._pasang_fetch_palsu(error_moodle):
            for _ in range(2):
                with self.assertRaises(ValueError):
                    asyncio.run(moodle.get_courses("token-a", "1"))

        self.assertEqual(self.jumlah_request, 2)
        self.assertEqual(moodle.cache_info()["entri"], 0)

    def test_token_tidak_disimpan_mentah_di_kunci_cache(self):
        """Kunci cache hanya memuat sidik SHA-256, bukan token asli."""
        kunci = moodle._kunci_cache("token-sangat-rahasia", "core_x", {"userid": "1"})

        self.assertNotIn("token-sangat-rahasia", kunci)
        self.assertTrue(kunci.startswith(moodle.hashlib.sha256(b"token-sangat-rahasia").hexdigest()[:16]))

    def test_update_completion_mengosongkan_cache(self):
        """Setelah data di SCELE diubah, cache lama tidak boleh dipakai lagi."""
        with self._pasang_fetch_palsu([]):
            asyncio.run(moodle.get_courses("token-a", "1"))
            self.assertEqual(moodle.cache_info()["entri"], 1)

        with self._pasang_fetch_palsu({"status": True}):
            asyncio.run(moodle.set_activity_completion("token-a", 99, True))

        self.assertEqual(moodle.cache_info()["entri"], 0)

    def test_statistik_cache_bertambah(self):
        with self._pasang_fetch_palsu([]):
            asyncio.run(moodle.get_courses("token-a", "1"))  # miss
            asyncio.run(moodle.get_courses("token-a", "1"))  # hit

        info = moodle.cache_info()

        self.assertEqual(info["miss"], 1)
        self.assertEqual(info["hit"], 1)


class TestEndpointCache(unittest.TestCase):
    """Endpoint diagnostik /py/cache harus bisa diakses tanpa login."""

    def test_cache_status_mengembalikan_angka(self):
        from fastapi.testclient import TestClient

        import main

        moodle.reset_cache()
        respons = TestClient(main.app).get("/py/cache")

        self.assertEqual(respons.status_code, 200)
        data = respons.json()["cache"]
        for kunci in ("ttlDetik", "entri", "maxEntri", "hit", "miss", "hitRate"):
            self.assertIn(kunci, data)


if __name__ == "__main__":
    unittest.main()
