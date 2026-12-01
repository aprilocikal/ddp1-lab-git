"""
Tes untuk logging request dan penanganan error terpusat di main.py.

Yang dibuktikan di sini:
- Setiap request tercatat di log beserta status dan durasinya.
- Error tak terduga dijawab 500 dengan pesan umum, tanpa membocorkan
  detail internal (nama exception / stack trace) ke klien.
- LOG_LEVEL dari environment dibaca dengan aman.
"""

import logging
import unittest

from fastapi.testclient import TestClient

import main


class TestKonfigurasiLog(unittest.TestCase):
    """Menguji pembacaan level logging dari environment."""

    def test_level_dikenali(self):
        self.assertEqual(main._level_log("debug"), logging.DEBUG)
        self.assertEqual(main._level_log("WARNING"), logging.WARNING)
        self.assertEqual(main._level_log(" info "), logging.INFO)

    def test_level_kosong_atau_ngawur_jatuh_ke_info(self):
        self.assertEqual(main._level_log(None), logging.INFO)
        self.assertEqual(main._level_log(""), logging.INFO)
        self.assertEqual(main._level_log("INFOO"), logging.INFO)


class TestLogRequest(unittest.TestCase):
    """Memeriksa bahwa middleware mencatat request yang masuk."""

    def setUp(self):
        self.client = TestClient(main.app)

    def test_request_tercatat_dengan_status(self):
        with self.assertLogs("scele", level="INFO") as catatan:
            self.client.get("/py/health")

        gabungan = "\n".join(catatan.output)
        self.assertIn("GET /py/health", gabungan)
        self.assertIn("-> 200", gabungan)


class TestPenangananErrorTakTerduga(unittest.TestCase):
    """
    Memastikan error 500 tidak membocorkan detail internal.

    Route percobaan ditambahkan saat tes berjalan lalu dihapus kembali,
    jadi tidak pernah ikut terkirim ke repository sebagai endpoint sungguhan.
    """

    PESAN_RAHASIA = "kunci-database-super-rahasia"

    def setUp(self):
        async def meledak():
            raise RuntimeError(f"detail internal: {self.PESAN_RAHASIA}")

        # add_api_route hanya dipakai di tes; route dicabut lagi di tearDown.
        main.app.add_api_route("/__uji_error", meledak, methods=["GET"])
        self.route = main.app.router.routes[-1]

        # raise_server_exceptions=False meniru perilaku server sungguhan:
        # exception tidak dilempar ke pemanggil, tapi dijawab sebagai respons 500.
        self.client = TestClient(main.app, raise_server_exceptions=False)

    def tearDown(self):
        main.app.router.routes.remove(self.route)

    def test_klien_menerima_pesan_umum(self):
        # Dibungkus assertLogs supaya jejak error yang memang diharapkan ini
        # tidak mengotori tampilan hasil tes.
        with self.assertLogs("scele", level="ERROR"):
            respons = self.client.get("/__uji_error")

        self.assertEqual(respons.status_code, 500)
        self.assertEqual(
            respons.json()["error"],
            "Terjadi kesalahan pada server. Silakan coba lagi.",
        )

    def test_detail_internal_tidak_bocor_ke_klien(self):
        with self.assertLogs("scele", level="ERROR"):
            respons = self.client.get("/__uji_error")

        self.assertNotIn(self.PESAN_RAHASIA, respons.text)
        self.assertNotIn("RuntimeError", respons.text)

    def test_detail_internal_masuk_ke_log_server(self):
        """Detail tetap harus terekam, tapi hanya di sisi server."""
        with self.assertLogs("scele", level="ERROR") as catatan:
            self.client.get("/__uji_error")

        gabungan = "\n".join(catatan.output)
        self.assertIn(self.PESAN_RAHASIA, gabungan)
        self.assertIn("Traceback", gabungan)


if __name__ == "__main__":
    unittest.main()
