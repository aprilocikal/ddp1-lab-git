"""
Tes untuk services/summary.py dan endpoint GET /py/summary.

Waktu selalu dioper eksplisit (parameter `sekarang`) supaya hasilnya tidak
bergantung pada jam mesin saat tes dijalankan.
"""

import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

import main
from services.summary import ringkas_beban

SEKARANG = 1_800_000_000
SEHARI = 86_400


def _event(event_id, nama, sisa_hari, matkul="DDP 1", urgency="normal", selesai=False):
    return {
        "id": event_id,
        "name": nama,
        "courseName": matkul,
        "timestart": SEKARANG + int(sisa_hari * SEHARI),
        "urgency": urgency,
        "timeLeftText": f"{sisa_hari} hari lagi",
        "isDone": selesai,
    }


class TestRingkasBeban(unittest.TestCase):
    """Menguji perhitungan ringkasan tanpa jaringan."""

    def test_daftar_kosong_tetap_mengembalikan_struktur(self):
        hasil = ringkas_beban([], SEKARANG, 7)

        self.assertEqual(hasil["totalTugas"], 0)
        self.assertEqual(hasil["belumSelesai"], 0)
        self.assertIsNone(hasil["tenggatTerdekat"])
        self.assertEqual(len(hasil["bebanHarian"]), 7)

    def test_tugas_selesai_tidak_dihitung_sebagai_beban(self):
        events = [
            _event(1, "Sudah dikerjakan", 1, selesai=True),
            _event(2, "Belum dikerjakan", 2),
        ]

        hasil = ringkas_beban(events, SEKARANG, 7)

        self.assertEqual(hasil["totalTugas"], 2)
        self.assertEqual(hasil["selesai"], 1)
        self.assertEqual(hasil["belumSelesai"], 1)
        self.assertEqual(hasil["perUrgensi"]["normal"], 1)

    def test_hitungan_per_urgensi(self):
        events = [
            _event(1, "A", -1, urgency="overdue"),
            _event(2, "B", 0.5, urgency="critical"),
            _event(3, "C", 2, urgency="warning"),
            _event(4, "D", 9, urgency="normal"),
            _event(5, "E", 9, urgency="normal"),
        ]

        hasil = ringkas_beban(events, SEKARANG, 7)

        self.assertEqual(
            hasil["perUrgensi"],
            {"overdue": 1, "critical": 1, "warning": 1, "normal": 2},
        )

    def test_tenggat_terdekat_mengabaikan_yang_sudah_lewat(self):
        events = [
            _event(1, "Sudah lewat", -3, urgency="overdue"),
            _event(2, "Besok", 1),
            _event(3, "Minggu depan", 7),
        ]

        hasil = ringkas_beban(events, SEKARANG, 7)

        self.assertEqual(hasil["tenggatTerdekat"]["name"], "Besok")
        self.assertEqual(hasil["tenggatTerdekat"]["id"], 2)

    def test_per_mata_kuliah_urut_tenggat_terdekat(self):
        events = [
            _event(1, "Tugas MATDAS", 5, matkul="MATDAS"),
            _event(2, "Tugas DDP", 1, matkul="DDP 1"),
            _event(3, "Tugas DDP 2", 2, matkul="DDP 1"),
        ]

        hasil = ringkas_beban(events, SEKARANG, 7)

        self.assertEqual(
            [m["courseName"] for m in hasil["perMataKuliah"]], ["DDP 1", "MATDAS"]
        )
        ddp = hasil["perMataKuliah"][0]
        self.assertEqual(ddp["belumSelesai"], 2)
        self.assertEqual(ddp["tenggatTerdekat"], SEKARANG + SEHARI)

    def test_sebaran_beban_harian(self):
        events = [
            _event(1, "Hari ini", 0.1),
            _event(2, "Hari ini juga", 0.2),
            _event(3, "Besok", 1.1),
            _event(4, "Terlalu jauh", 20),
        ]

        hasil = ringkas_beban(events, SEKARANG, 7)

        self.assertEqual(hasil["bebanHarian"][0]["jumlah"], 2)
        self.assertEqual(hasil["bebanHarian"][1]["jumlah"], 1)
        self.assertEqual(hasil["bebanHarian"][2]["jumlah"], 0)
        # Tugas 20 hari lagi di luar horizon 7 hari
        self.assertEqual(sum(h["jumlah"] for h in hasil["bebanHarian"]), 3)

    def test_tanggal_harian_berformat_iso(self):
        hasil = ringkas_beban([], SEKARANG, 3)

        for item in hasil["bebanHarian"]:
            self.assertRegex(item["tanggal"], r"^\d{4}-\d{2}-\d{2}$")

    def test_urgensi_tak_dikenal_dihitung_normal(self):
        hasil = ringkas_beban([_event(1, "A", 1, urgency="entah")], SEKARANG, 7)

        self.assertEqual(hasil["perUrgensi"]["normal"], 1)


class TestEndpointSummary(unittest.TestCase):
    """Menguji endpoint /py/summary memakai Moodle tiruan."""

    def setUp(self):
        sekarang = int(__import__("time").time())
        moodle_palsu = {
            "events": [
                {
                    "id": 1,
                    "name": "Kuis 2",
                    "timestart": sekarang + 3_600,
                    "course": {"fullname": "DDP 1"},
                },
                {
                    "id": 2,
                    "name": "Tugas besar",
                    "timestart": sekarang + 5 * SEHARI,
                    "course": {"fullname": "MATDAS"},
                },
            ]
        }
        self._patch = [
            # get_user di-patch di kedua router karena masing-masing mengimpor
            # fungsinya sendiri dari services.storage.
            patch(
                "routers.events.get_user",
                new=AsyncMock(return_value={"userId": "u1", "token": "token-palsu"}),
            ),
            patch(
                "routers.summary.get_user",
                new=AsyncMock(return_value={"userId": "u1", "token": "token-palsu"}),
            ),
            patch(
                "routers.events.get_upcoming_events",
                new=AsyncMock(return_value=moodle_palsu),
            ),
            patch("routers.events.get_done_events", new=AsyncMock(return_value={})),
        ]
        for p in self._patch:
            p.start()

        self.client = TestClient(main.app)

    def tearDown(self):
        for p in self._patch:
            p.stop()

    def test_ringkasan_dihitung_dari_event_sungguhan(self):
        respons = self.client.get("/py/summary", params={"userId": "u1"})

        self.assertEqual(respons.status_code, 200)
        ringkasan = respons.json()["summary"]
        self.assertEqual(ringkasan["belumSelesai"], 2)
        self.assertEqual(ringkasan["perUrgensi"]["critical"], 1)  # Kuis 2 satu jam lagi
        self.assertEqual(ringkasan["tenggatTerdekat"]["name"], "Kuis 2")
        self.assertEqual(len(ringkasan["bebanHarian"]), 7)

    def test_rentang_hari_bisa_diatur(self):
        respons = self.client.get(
            "/py/summary", params={"userId": "u1", "days": 30}
        )

        self.assertEqual(len(respons.json()["summary"]["bebanHarian"]), 30)

    def test_rentang_hari_tidak_valid_ditolak(self):
        self.assertEqual(
            self.client.get("/py/summary", params={"userId": "u1", "days": 0}).status_code,
            422,
        )

    def test_user_tidak_dikenal_404(self):
        with patch("routers.summary.get_user", new=AsyncMock(return_value=None)):
            respons = self.client.get("/py/summary", params={"userId": "u1"})

        self.assertEqual(respons.status_code, 404)


if __name__ == "__main__":
    unittest.main()
