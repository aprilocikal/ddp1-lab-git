"""
Tes untuk ekspor kalender (.ics) — services/ics.py dan endpoint /py/events/ics.

Yang dijaga: berkas valid menurut RFC 5545 (CRLF, escape karakter khusus,
panjang baris maksimal 75 byte), serta isi endpoint hanya memuat deadline
yang relevan.
"""

import time
import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

import main
from services.ics import BATAS_BARIS, buat_ics


def _epoch(tahun, bulan, tanggal, jam=9):
    return int(datetime(tahun, bulan, tanggal, jam, tzinfo=timezone.utc).timestamp())


def _event(event_id=1, nama="Tugas 1", timestart=1_800_000_000, **tambahan):
    data = {
        "id": event_id,
        "name": nama,
        "timestart": timestart,
        "timeduration": 0,
        "courseName": "DDP 1",
        "description": "Kerjakan latihan",
        "url": "https://scele.cs.ui.ac.id/mod/assign/view.php?id=1",
    }
    data.update(tambahan)
    return data


class TestStrukturICS(unittest.TestCase):
    """Menguji kerangka berkas iCalendar."""

    def setUp(self):
        self.isi = buat_ics([_event()], sekarang=_epoch(2026, 12, 1))

    def test_dibuka_dan_ditutup_dengan_benar(self):
        self.assertTrue(self.isi.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertTrue(self.isi.endswith("END:VCALENDAR\r\n"))

    def test_metadata_wajib_ada(self):
        self.assertIn("VERSION:2.0", self.isi)
        self.assertIn("PRODID:-//SCELE Notif DDP1//ID", self.isi)

    def test_setiap_event_dibungkus_vevent(self):
        self.assertEqual(self.isi.count("BEGIN:VEVENT"), 1)
        self.assertEqual(self.isi.count("END:VEVENT"), 1)

    def test_memakai_crlf_bukan_lf(self):
        """RFC 5545 mewajibkan CRLF; LF tunggal membuat beberapa klien menolak."""
        tanpa_crlf = self.isi.replace("\r\n", "")
        self.assertNotIn("\n", tanpa_crlf)
        self.assertNotIn("\r", tanpa_crlf)

    def test_dtstart_dalam_utc(self):
        isi = buat_ics([_event(timestart=_epoch(2026, 12, 1, 9))], sekarang=_epoch(2026, 11, 1))
        self.assertIn("DTSTART:20261201T090000Z", isi)

    def test_dtend_muncul_jika_ada_durasi(self):
        isi = buat_ics(
            [_event(timestart=_epoch(2026, 12, 1, 9), timeduration=3600)],
            sekarang=_epoch(2026, 11, 1),
        )
        self.assertIn("DTSTART:20261201T090000Z", isi)
        self.assertIn("DTEND:20261201T100000Z", isi)

    def test_event_tanpa_timestart_dilewati(self):
        isi = buat_ics([_event(timestart=0)], sekarang=_epoch(2026, 12, 1))
        self.assertNotIn("BEGIN:VEVENT", isi)


class TestEscapeDanPelipatan(unittest.TestCase):
    """Menguji keamanan teks dan panjang baris."""

    def test_karakter_khusus_di_escape(self):
        isi = buat_ics(
            [_event(nama="Tugas, UTS; penting")], sekarang=_epoch(2026, 12, 1)
        )
        baris = [b for b in isi.split("\r\n") if b.startswith("SUMMARY:")][0]

        self.assertIn("Tugas\\, UTS\\; penting", baris)

    def test_baris_baru_di_deskripsi_di_escape(self):
        isi = buat_ics(
            [_event(description="baris satu\nbaris dua")], sekarang=_epoch(2026, 12, 1)
        )
        baris = [b for b in isi.split("\r\n") if b.startswith("DESCRIPTION:")][0]

        self.assertIn("baris satu\\nbaris dua", baris)

    def test_nama_mata_kuliah_masuk_ringkasan(self):
        isi = buat_ics([_event()], sekarang=_epoch(2026, 12, 1))
        self.assertIn("SUMMARY:[DDP 1] Tugas 1", isi)

    def test_semua_baris_maksimal_75_byte(self):
        """Nama tugas panjang harus dilipat, bukan dibiarkan melebihi batas."""
        isi = buat_ics(
            [_event(nama="Tugas " * 40)], sekarang=_epoch(2026, 12, 1)
        )

        for baris in isi.split("\r\n"):
            self.assertLessEqual(len(baris.encode("utf-8")), BATAS_BARIS)

    def test_pelipatan_tidak_merusak_karakter_non_ascii(self):
        """Karakter multibyte tidak boleh terbelah di tengah."""
        nama = "Tugas résumé " * 20
        isi = buat_ics([_event(nama=nama)], sekarang=_epoch(2026, 12, 1))

        # Baris lanjutan diawali spasi; setelah spasi itu dibuang, teks harus
        # menyatu kembali menjadi nama asli tanpa karakter rusak.
        potongan = []
        for baris in isi.split("\r\n"):
            if baris.startswith(" ") and potongan:
                potongan[-1] += baris[1:]
            else:
                potongan.append(baris)

        ringkasan = [b for b in potongan if b.startswith("SUMMARY:")][0]
        self.assertEqual(ringkasan, f"SUMMARY:[DDP 1] {nama}")

    def test_karakter_pelipatan_muncul_di_deskripsi(self):
        isi = buat_ics([_event()], sekarang=_epoch(2026, 12, 1))
        self.assertIn("URL:https://scele.cs.ui.ac.id/mod/assign/view.php?id=1", isi)


class TestEndpointICS(unittest.TestCase):
    """Menguji endpoint /py/events/ics dengan Moodle tiruan."""

    def setUp(self):
        sekarang = int(time.time())
        self.sekarang = sekarang
        self.events_moodle = {
            "events": [
                {
                    "id": 1,
                    "name": "Tugas minggu ini",
                    "timestart": sekarang + 2 * 86_400,
                    "course": {"fullname": "DDP 1"},
                },
                {
                    "id": 2,
                    "name": "Tugas sudah selesai",
                    "timestart": sekarang + 3 * 86_400,
                    "course": {"fullname": "DDP 1"},
                },
                {
                    "id": 3,
                    "name": "Tugas bulan depan",
                    "timestart": sekarang + 40 * 86_400,
                    "course": {"fullname": "MATDAS"},
                },
                {
                    "id": 4,
                    "name": "Tugas sudah lewat",
                    "timestart": sekarang - 86_400,
                    "course": {"fullname": "MATDAS"},
                },
            ]
        }

        self._patch = [
            patch(
                "routers.events.get_user",
                new=AsyncMock(return_value={"userId": "u1", "token": "token-palsu"}),
            ),
            patch(
                "routers.events.get_upcoming_events",
                new=AsyncMock(return_value=self.events_moodle),
            ),
            patch(
                "routers.events.get_done_events", new=AsyncMock(return_value={"2": True})
            ),
        ]
        for p in self._patch:
            p.start()

        self.client = TestClient(main.app)

    def tearDown(self):
        for p in self._patch:
            p.stop()

    def _ambil(self, **params):
        dasar = {"userId": "u1"}
        dasar.update(params)
        return self.client.get("/py/events/ics", params=dasar)

    def test_berkas_dikirim_sebagai_kalender(self):
        respons = self._ambil()

        self.assertEqual(respons.status_code, 200)
        self.assertIn("text/calendar", respons.headers["content-type"])
        self.assertIn("attachment", respons.headers["content-disposition"])
        self.assertIn(".ics", respons.headers["content-disposition"])

    def test_isi_berupa_kalender_valid(self):
        isi = self._ambil().text

        self.assertTrue(isi.startswith("BEGIN:VCALENDAR"))
        self.assertIn("END:VCALENDAR", isi)
        self.assertIn("Tugas minggu ini", isi)

    def test_tugas_selesai_tidak_ikut(self):
        isi = self._ambil().text

        self.assertNotIn("Tugas sudah selesai", isi)

    def test_bisa_meminta_tugas_selesai_ikut(self):
        isi = self._ambil(hanya_belum_selesai="false").text

        self.assertIn("Tugas sudah selesai", isi)

    def test_deadline_di_luar_rentang_hari_tidak_ikut(self):
        isi = self._ambil(days=7).text

        self.assertIn("Tugas minggu ini", isi)
        self.assertNotIn("Tugas bulan depan", isi)

    def test_tugas_yang_sudah_lewat_tidak_ikut(self):
        isi = self._ambil().text

        self.assertNotIn("Tugas sudah lewat", isi)

    def test_hari_tidak_valid_ditolak(self):
        self.assertEqual(self._ambil(days=0).status_code, 422)
        self.assertEqual(self._ambil(days=400).status_code, 422)

    def test_user_tidak_dikenal_404(self):
        with patch("routers.events.get_user", new=AsyncMock(return_value=None)):
            respons = self._ambil()

        self.assertEqual(respons.status_code, 404)


if __name__ == "__main__":
    unittest.main()
