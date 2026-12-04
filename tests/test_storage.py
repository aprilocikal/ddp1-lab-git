"""
Tes untuk services/storage.py — penyimpanan JSON lokal.

Setiap tes memakai folder sementara sendiri, jadi file asli di data/*.json
milik pengguna tidak pernah tersentuh.
"""

import asyncio
import tempfile
import unittest
from pathlib import Path

from services import storage


class TestStorageJSON(unittest.TestCase):
    """Menguji baca/tulis JSON tanpa menyentuh data/*.json yang asli."""

    def setUp(self):
        # Buat folder sementara, lalu arahkan semua path file storage ke sana.
        self._tmp = tempfile.TemporaryDirectory()
        self._asal = {
            "users": storage._USERS_FILE,
            "subs": storage._SUBSCRIPTIONS_FILE,
            "cache": storage._CACHE_FILE,
            "done": storage._DONE_EVENTS_FILE,
        }
        dasar = Path(self._tmp.name)
        storage._USERS_FILE = dasar / "users.json"
        storage._SUBSCRIPTIONS_FILE = dasar / "subscriptions.json"
        storage._CACHE_FILE = dasar / "cache.json"
        storage._DONE_EVENTS_FILE = dasar / "done_events.json"

    def tearDown(self):
        # Kembalikan path asli supaya tes lain tidak ikut terpengaruh.
        storage._USERS_FILE = self._asal["users"]
        storage._SUBSCRIPTIONS_FILE = self._asal["subs"]
        storage._CACHE_FILE = self._asal["cache"]
        storage._DONE_EVENTS_FILE = self._asal["done"]
        self._tmp.cleanup()

    def test_file_belum_ada_dibaca_sebagai_dict_kosong(self):
        """File yang belum ada tidak boleh melempar error."""
        self.assertEqual(storage._read_json(storage._USERS_FILE), {})

    def test_file_rusak_dibaca_sebagai_dict_kosong(self):
        """JSON yang korup harus dianggap kosong, bukan bikin crash."""
        storage._CACHE_FILE.write_text("{ini bukan json", encoding="utf-8")

        self.assertEqual(storage._read_json(storage._CACHE_FILE), {})

    def test_json_valid_tapi_bukan_dict_dibaca_sebagai_dict_kosong(self):
        """JSON seperti [], null, string, dan angka tidak boleh lolos."""
        for isi in ("[]", "null", '"teks"', "123"):
            with self.subTest(isi=isi):
                storage._CACHE_FILE.write_text(isi, encoding="utf-8")

                self.assertEqual(storage._read_json(storage._CACHE_FILE), {})

    def test_save_user_pulih_dari_file_json_bukan_dict(self):
        """File users.json berisi [] tidak boleh membuat save_user crash."""
        storage._USERS_FILE.write_text("[]", encoding="utf-8")

        asyncio.run(storage.save_user("123", {"fullname": "Budi"}))
        hasil = asyncio.run(storage.get_user("123"))

        self.assertIsNotNone(hasil)
        self.assertEqual(hasil["fullname"], "Budi")

    def test_simpan_dan_ambil_user(self):
        """save_user lalu get_user harus mengembalikan data yang sama."""
        asyncio.run(storage.save_user("123", {"fullname": "Budi"}))

        hasil = asyncio.run(storage.get_user("123"))

        self.assertIsNotNone(hasil)
        assert hasil is not None  # penegasan untuk type checker
        self.assertEqual(hasil["fullname"], "Budi")
        # updatedAt ditambahkan otomatis oleh save_user
        self.assertIn("updatedAt", hasil)

    def test_get_user_tidak_ditemukan_mengembalikan_none(self):
        """User yang tidak pernah disimpan harus menghasilkan None."""
        self.assertIsNone(asyncio.run(storage.get_user("tidak-ada")))

    def test_hash_data_stabil_terhadap_urutan_key(self):
        """Hash harus sama walau urutan key dictionary berbeda."""
        a = storage.hash_data({"b": 2, "a": 1})
        b = storage.hash_data({"a": 1, "b": 2})

        self.assertEqual(a, b)
        # 64 karakter = panjang hexdigest SHA-256
        self.assertEqual(len(a), 64)

    def test_hash_data_berubah_jika_isi_berubah(self):
        """Nilai berbeda harus menghasilkan hash berbeda."""
        self.assertNotEqual(
            storage.hash_data({"nilai": 80}), storage.hash_data({"nilai": 90})
        )

    def test_done_event_bisa_ditandai_dan_dibatalkan(self):
        """save_done_event(True) menambah, save_done_event(False) menghapus."""
        asyncio.run(storage.save_done_event("123", 99, True))
        sesudah_tandai = asyncio.run(storage.get_done_events("123"))
        self.assertTrue(sesudah_tandai["99"])

        asyncio.run(storage.save_done_event("123", 99, False))
        sesudah_batal = asyncio.run(storage.get_done_events("123"))
        self.assertNotIn("99", sesudah_batal)

    def test_hapus_user_menghilangkan_data_dan_token(self):
        """Logout harus benar-benar membuang user beserta tokennya."""
        asyncio.run(storage.save_user("777", {"fullname": "Sari", "token": "rahasia"}))

        berhasil = asyncio.run(storage.hapus_user("777"))

        self.assertTrue(berhasil)
        self.assertIsNone(asyncio.run(storage.get_user("777")))
        # File di disk juga tidak boleh lagi menyimpan token tersebut
        self.assertNotIn("rahasia", storage._USERS_FILE.read_text(encoding="utf-8"))

    def test_hapus_user_tidak_ada_mengembalikan_false(self):
        self.assertFalse(asyncio.run(storage.hapus_user("tidak-pernah-ada")))


if __name__ == "__main__":
    unittest.main()
