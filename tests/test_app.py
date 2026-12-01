"""
Tes dasar untuk backend FastAPI SCELE Notif.

Semua tes di file ini sengaja dibuat TANPA jaringan:
- Tidak memanggil SCELE sungguhan.
- Tidak butuh akun SSO.

Jalankan dari root repo:
    python -m unittest discover -s tests -t . -v
"""

import unittest

from fastapi.testclient import TestClient

import main


class TestAplikasiDasar(unittest.TestCase):
    """Memastikan aplikasi bisa start dan endpoint dasar merespons benar."""

    @classmethod
    def setUpClass(cls):
        # TestClient menjalankan aplikasi di dalam memori (tanpa server & port),
        # jadi tes tidak butuh uvicorn menyala.
        cls.client = TestClient(main.app)

    def test_health_mengembalikan_status_ok(self):
        """GET /py/health harus 200 dan melaporkan service aktif."""
        respons = self.client.get("/py/health")

        self.assertEqual(respons.status_code, 200)
        self.assertEqual(respons.json()["status"], "ok")
        self.assertEqual(respons.json()["service"], "scele-notif-python-ddp1")

    def test_root_menampilkan_daftar_endpoint(self):
        """GET / harus 200 dan memuat metadata proyek + daftar endpoint."""
        respons = self.client.get("/")

        self.assertEqual(respons.status_code, 200)
        data = respons.json()
        self.assertEqual(data["status"], "running")
        self.assertEqual(data["docs"], "/docs")
        self.assertIn("/py/auth", data["endpoints"])

    def test_openapi_mendaftarkan_semua_router(self):
        """Skema OpenAPI harus memuat endpoint dari setiap router."""
        respons = self.client.get("/openapi.json")

        self.assertEqual(respons.status_code, 200)
        jalur = respons.json()["paths"]

        wajib_ada = [
            "/py/auth",
            "/py/events",
            "/py/grades",
            "/py/user",
            "/py/calendar",
            "/py/completion",
            "/py/courses/{courseId}/contents",
            "/storage/users",
        ]
        for endpoint in wajib_ada:
            # subTest membuat satu kegagalan tidak menghentikan pengecekan endpoint lain
            with self.subTest(endpoint=endpoint):
                self.assertIn(endpoint, jalur)

    def test_user_tidak_dikenal_menghasilkan_404(self):
        """userId yang tidak ada di storage harus 404, bukan 500."""
        respons = self.client.get(
            "/py/events", params={"userId": "__user_tidak_ada__"}
        )

        self.assertEqual(respons.status_code, 404)
        self.assertIn("error", respons.json())

    def test_tanpa_userid_menghasilkan_422(self):
        """Parameter userId wajib; tanpa itu FastAPI menolak dengan 422."""
        respons = self.client.get("/py/events")

        self.assertEqual(respons.status_code, 422)


if __name__ == "__main__":
    unittest.main()
