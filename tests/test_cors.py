"""
Tes konfigurasi CORS.

Sebelumnya daftar origin ditulis langsung di kode, sehingga frontend yang
berjalan di port lain (atau dibuka dari HP lewat IP lokal) langsung diblokir
browser. Sekarang daftar itu bisa diatur lewat environment CORS_ORIGINS.
"""

import unittest

from fastapi.testclient import TestClient

import main


class TestParseOrigins(unittest.TestCase):
    """Menguji pembacaan daftar origin dari string environment."""

    def test_nilai_kosong_memakai_bawaan(self):
        self.assertEqual(main._parse_cors_origins(None), main.ORIGIN_CORS_BAWAAN)
        self.assertEqual(main._parse_cors_origins(""), main.ORIGIN_CORS_BAWAAN)
        self.assertEqual(main._parse_cors_origins("   "), main.ORIGIN_CORS_BAWAAN)

    def test_daftar_dipisah_koma(self):
        hasil = main._parse_cors_origins(
            "http://localhost:3000, http://192.168.1.5:3000"
        )

        self.assertEqual(hasil, ["http://localhost:3000", "http://192.168.1.5:3000"])

    def test_garis_miring_di_akhir_dibuang(self):
        hasil = main._parse_cors_origins("http://localhost:3002/")

        self.assertEqual(hasil, ["http://localhost:3002"])

    def test_entri_kosong_diabaikan(self):
        hasil = main._parse_cors_origins("http://a.test,,http://b.test,")

        self.assertEqual(hasil, ["http://a.test", "http://b.test"])


class TestHeaderCORS(unittest.TestCase):
    """Memastikan middleware benar-benar mengirim header CORS yang sesuai."""

    def setUp(self):
        self.client = TestClient(main.app)

    def test_origin_bawaan_diizinkan(self):
        respons = self.client.get(
            "/py/health", headers={"Origin": "http://localhost:3000"}
        )

        self.assertEqual(
            respons.headers.get("access-control-allow-origin"), "http://localhost:3000"
        )

    def test_origin_asing_tidak_diizinkan(self):
        respons = self.client.get(
            "/py/health", headers={"Origin": "http://situs-jahat.test"}
        )

        # Middleware CORS tidak mengirim header izin untuk origin yang tidak
        # terdaftar; permintaan tetap 200 tapi browser akan memblokirnya.
        self.assertNotIn("access-control-allow-origin", respons.headers)

    def test_preflight_berhasil(self):
        respons = self.client.options(
            "/py/events",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )

        self.assertEqual(respons.status_code, 200)
        self.assertEqual(
            respons.headers.get("access-control-allow-origin"), "http://localhost:3000"
        )


if __name__ == "__main__":
    unittest.main()
