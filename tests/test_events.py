"""
Tes untuk endpoint GET /py/events.

Seluruh panggilan ke SCELE dan storage diganti tiruan (mock), jadi tes ini
berjalan tanpa jaringan dan tanpa akun SSO. Yang diuji adalah hasil olahan
backend: label urgensi, teks sisa waktu, dan urutan data.
"""

import time
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

import main


def _event(event_id, nama, sisa_detik, course="DDP 1"):
    """Buat satu objek event Moodle tiruan dengan deadline `sisa_detik` lagi."""
    return {
        "id": event_id,
        "name": nama,
        "timestart": int(time.time()) + sisa_detik,
        "timeduration": 0,
        "eventtype": "due",
        "modulename": "assign",
        "course": {"id": 7, "fullname": course},
        "url": f"https://scele.cs.ui.ac.id/mod/assign/view.php?id={event_id}",
    }


class TestEndpointEvents(unittest.TestCase):
    """Menguji pengolahan daftar deadline pada endpoint /py/events."""

    def setUp(self):
        self.client = TestClient(main.app)

        # get_user & get_done_events berasal dari storage, get_upcoming_events dari Moodle.
        self._p_user = patch(
            "routers.events.get_user",
            new=AsyncMock(return_value={"userId": "u1", "token": "token-palsu"}),
        )
        self._p_moodle = patch(
            "routers.events.get_upcoming_events",
            new=AsyncMock(
                return_value={
                    "events": [
                        _event(1, "Tugas jauh", 10 * 86_400),
                        _event(2, "Tugas lewat", -100),
                        _event(3, "Tugas besok", 3_600),
                    ]
                }
            ),
        )
        self._p_done = patch(
            "routers.events.get_done_events", new=AsyncMock(return_value={"2": True})
        )
        for p in (self._p_user, self._p_moodle, self._p_done):
            p.start()

    def tearDown(self):
        for p in (self._p_user, self._p_moodle, self._p_done):
            p.stop()

    def test_urutan_dari_deadline_terdekat(self):
        """Event harus terurut naik berdasarkan timestart."""
        data = self.client.get("/py/events", params={"userId": "u1"}).json()

        self.assertEqual(
            [e["name"] for e in data["events"]],
            ["Tugas lewat", "Tugas besok", "Tugas jauh"],
        )

    def test_label_urgensi_sesuai_sisa_waktu(self):
        data = self.client.get("/py/events", params={"userId": "u1"}).json()
        per_nama = {e["name"]: e for e in data["events"]}

        self.assertEqual(per_nama["Tugas lewat"]["urgency"], "overdue")
        self.assertEqual(per_nama["Tugas lewat"]["timeLeftText"], "Sudah lewat")
        self.assertEqual(per_nama["Tugas besok"]["urgency"], "critical")
        self.assertEqual(per_nama["Tugas besok"]["timeLeftText"], "1 jam lagi")
        self.assertEqual(per_nama["Tugas jauh"]["urgency"], "normal")
        self.assertEqual(per_nama["Tugas jauh"]["timeLeftText"], "10 hari lagi")

    def test_hours_left_tidak_pernah_negatif(self):
        """Tugas yang sudah lewat dilaporkan 0 jam, bukan angka minus."""
        data = self.client.get("/py/events", params={"userId": "u1"}).json()
        lewat = [e for e in data["events"] if e["name"] == "Tugas lewat"][0]

        self.assertEqual(lewat["hoursLeft"], 0)

    def test_status_selesai_ikut_dikirim(self):
        """isDone harus mengikuti data dari storage, bukan selalu False."""
        data = self.client.get("/py/events", params={"userId": "u1"}).json()
        per_nama = {e["name"]: e for e in data["events"]}

        self.assertTrue(per_nama["Tugas lewat"]["isDone"])
        self.assertFalse(per_nama["Tugas besok"]["isDone"])

    def test_tanpa_event_tetap_sukses(self):
        """Daftar kosong bukan error."""
        with patch(
            "routers.events.get_upcoming_events",
            new=AsyncMock(return_value={"events": []}),
        ):
            respons = self.client.get("/py/events", params={"userId": "u1"})

        self.assertEqual(respons.status_code, 200)
        self.assertEqual(respons.json()["events"], [])


if __name__ == "__main__":
    unittest.main()
