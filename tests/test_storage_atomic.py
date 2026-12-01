"""
Tes tambahan untuk services/storage.py — khusus perilaku penulisan atomik.

Tujuannya membuktikan data lama tidak rusak kalau penulisan gagal di tengah
jalan, dan tidak ada file sementara yang tertinggal di folder data/.
"""

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from services import storage


class TestTulisAtomik(unittest.TestCase):
    """Menguji _write_json yang memakai file sementara + os.replace."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        self.file = self.folder / "users.json"

    def tearDown(self):
        self._tmp.cleanup()

    def test_isi_file_benar_dan_bisa_dibaca_ulang(self):
        storage._write_json(self.file, {"a": 1, "b": "é"})

        self.assertEqual(json.loads(self.file.read_text(encoding="utf-8")), {"a": 1, "b": "é"})

    def test_tidak_ada_file_sementara_tertinggal(self):
        """Setelah penulisan sukses, folder hanya berisi file tujuan."""
        storage._write_json(self.file, {"a": 1})

        self.assertEqual([p.name for p in self.folder.iterdir()], ["users.json"])

    def test_file_lama_utuh_jika_penulisan_gagal(self):
        """Kalau json.dump meledak, file versi lama tidak boleh ikut rusak."""
        storage._write_json(self.file, {"versi": "lama"})

        with patch("services.storage.json.dump", side_effect=RuntimeError("disk penuh")):
            with self.assertRaises(RuntimeError):
                storage._write_json(self.file, {"versi": "baru"})

        self.assertEqual(
            json.loads(self.file.read_text(encoding="utf-8")), {"versi": "lama"}
        )

    def test_tidak_ada_file_sementara_tertinggal_saat_gagal(self):
        """Kegagalan penulisan juga tidak boleh meninggalkan file .tmp."""
        with patch("services.storage.json.dump", side_effect=RuntimeError("disk penuh")):
            with self.assertRaises(RuntimeError):
                storage._write_json(self.file, {"a": 1})

        self.assertEqual(list(self.folder.iterdir()), [])

    def test_folder_tujuan_dibuat_otomatis(self):
        """Folder yang belum ada dibuat dulu, tidak error."""
        target = self.folder / "sub" / "cache.json"

        storage._write_json(target, {"x": 1})

        self.assertTrue(target.exists())

    def test_save_user_tetap_berfungsi_setelah_perubahan(self):
        """Uji integrasi: save_user memakai jalur tulis baru dan tetap benar."""
        asal = storage._USERS_FILE
        storage._USERS_FILE = self.file
        try:
            asyncio.run(storage.save_user("42", {"fullname": "Sari"}))
            hasil = asyncio.run(storage.get_user("42"))
        finally:
            storage._USERS_FILE = asal

        self.assertIsNotNone(hasil)
        assert hasil is not None
        self.assertEqual(hasil["fullname"], "Sari")


if __name__ == "__main__":
    unittest.main()
