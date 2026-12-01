"""
Tes untuk endpoint GET /py/calendar.

Dua hal yang dijaga di sini:
1. Parameter tahun/bulan yang tidak masuk akal ditolak SEBELUM memanggil SCELE,
   sehingga tidak berubah menjadi error 500 dari server Moodle.
2. Struktur bersarang weeks -> days -> events diratakan dengan benar.
"""

import time
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

import main


class TestValidasiParameterKalender(unittest.TestCase):
    """Memastikan input ngawur ditolak lebih awal."""

    def setUp(self):
        self.client = TestClient(main.app)
        self._p_user = patch(
            "routers.calendar.get_user",
            new=AsyncMock(return_value={"userId": "u1", "token": "token-palsu"}),
        )
        self._p_moodle = patch("routers.calendar.get_monthly_events", new=AsyncMock())
        self._p_user.start()
        self.mock_moodle = self._p_moodle.start()

    def tearDown(self):
        self._p_user.stop()
        self._p_moodle.stop()

    def test_bulan_13_ditolak_400(self):
        respons = self.client.get(
            "/py/calendar", params={"userId": "u1", "year": 2026, "month": 13}
        )

        self.assertEqual(respons.status_code, 400)
        self.assertIn("Bulan", respons.json()["error"])

    def test_bulan_0_ditolak_400(self):
        respons = self.client.get(
            "/py/calendar", params={"userId": "u1", "year": 2026, "month": 0}
        )

        self.assertEqual(respons.status_code, 400)

    def test_tahun_di_luar_rentang_ditolak_400(self):
        respons = self.client.get(
            "/py/calendar", params={"userId": "u1", "year": 1999, "month": 12}
        )

        self.assertEqual(respons.status_code, 400)
        self.assertIn("Tahun", respons.json()["error"])

    def test_input_tidak_valid_tidak_memanggil_moodle(self):
        """Validasi harus murah: tidak boleh ada request ke SCELE."""
        self.client.get(
            "/py/calendar", params={"userId": "u1", "year": 2026, "month": 13}
        )

        self.mock_moodle.assert_not_awaited()

    def test_bulan_tidak_berupa_angka_ditolak_422(self):
        """Parameter bertipe int tetap divalidasi oleh FastAPI."""
        respons = self.client.get(
            "/py/calendar", params={"userId": "u1", "year": 2026, "month": "januari"}
        )

        self.assertEqual(respons.status_code, 422)


class TestPerataanEventKalender(unittest.TestCase):
    """Menguji pengubahan struktur bulanan Moodle menjadi daftar datar."""

    def setUp(self):
        self.client = TestClient(main.app)
        sekarang = int(time.time())
        tiruan = {
            "weeks": [
                {
                    "days": [
                        {"events": [{"id": 1, "name": "Kuis", "timestart": sekarang + 7_200}]},
                        {"events": []},  # hari kosong harus dilewati
                    ]
                },
                {
                    "days": [
                        {"events": [{"id": 2, "name": "UTS", "timestart": sekarang + 5 * 86_400}]}
                    ]
                },
            ]
        }
        self._patch = [
            patch(
                "routers.calendar.get_user",
                new=AsyncMock(return_value={"userId": "u1", "token": "token-palsu"}),
            ),
            patch("routers.calendar.get_monthly_events", new=AsyncMock(return_value=tiruan)),
        ]
        for p in self._patch:
            p.start()

    def tearDown(self):
        for p in self._patch:
            p.stop()

    def test_event_dari_semua_minggu_terkumpul(self):
        data = self.client.get(
            "/py/calendar", params={"userId": "u1", "year": 2026, "month": 12}
        ).json()

        self.assertEqual([e["name"] for e in data["events"]], ["Kuis", "UTS"])

    def test_urgensi_konsisten_dengan_endpoint_events(self):
        data = self.client.get(
            "/py/calendar", params={"userId": "u1", "year": 2026, "month": 12}
        ).json()
        per_nama = {e["name"]: e for e in data["events"]}

        self.assertEqual(per_nama["Kuis"]["urgency"], "critical")  # 2 jam lagi
        self.assertEqual(per_nama["UTS"]["urgency"], "normal")  # 5 hari lagi


if __name__ == "__main__":
    unittest.main()
