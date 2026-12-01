"""
Cache in-memory berdurasi (TTL) untuk menekan jumlah request ke SCELE.

Kenapa perlu? Satu halaman dashboard bisa memicu beberapa endpoint sekaligus
(events, calendar, grades) dan pengguna sering menekan "Refresh" berulang kali.
Tanpa cache, semuanya menembak server SCELE — lambat, dan berisiko dianggap
spam oleh server kampus.

Desain sengaja sederhana: satu proses Python, satu dictionary, tanpa Redis.
Cocok untuk pemakaian lokal/demo. Saat deploy di Vercel, frontend tetap
memakai Upstash Redis seperti sebelumnya.
"""

import threading
import time
from typing import Any, Callable, Optional


class TTLCache:
    """
    Cache kecil dengan masa berlaku per entri dan batas jumlah entri.

    Parameter `jam_sekarang` bisa diganti fungsi waktu lain saat pengujian,
    sehingga tes kedaluwarsa tidak perlu benar-benar menunggu 30 detik.
    """

    def __init__(
        self,
        ttl_detik: float = 30.0,
        max_entri: int = 256,
        jam_sekarang: Callable[[], float] = time.monotonic,
    ) -> None:
        if ttl_detik < 0:
            raise ValueError("ttl_detik tidak boleh negatif")
        if max_entri < 1:
            raise ValueError("max_entri minimal 1")

        self.ttl_detik = float(ttl_detik)
        self.max_entri = int(max_entri)
        self._jam = jam_sekarang

        # Isi cache: kunci -> (waktu_kedaluwarsa, nilai)
        self._isi: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()

        # Statistik sederhana, berguna untuk endpoint /py/cache
        self._hit = 0
        self._miss = 0

    @property
    def aktif(self) -> bool:
        """Cache dengan ttl 0 berarti dimatikan."""
        return self.ttl_detik > 0

    def get(self, kunci: str) -> Optional[Any]:
        """Ambil nilai dari cache; None jika tidak ada atau sudah kedaluwarsa."""
        if not self.aktif:
            self._miss += 1
            return None

        with self._lock:
            entri = self._isi.get(kunci)
            if entri is None:
                self._miss += 1
                return None

            kedaluwarsa_pada, nilai = entri
            if self._jam() >= kedaluwarsa_pada:
                # Dibuang saat diakses supaya memori tidak menumpuk entri mati
                del self._isi[kunci]
                self._miss += 1
                return None

            self._hit += 1
            return nilai

    def set(self, kunci: str, nilai: Any) -> None:
        """Simpan nilai dengan masa berlaku self.ttl_detik dari sekarang."""
        if not self.aktif:
            return

        with self._lock:
            if kunci not in self._isi and len(self._isi) >= self.max_entri:
                self._buang_yang_paling_cepat_kedaluwarsa()
            self._isi[kunci] = (self._jam() + self.ttl_detik, nilai)

    def hapus(self, kunci: str) -> None:
        """Hapus satu entri (dipakai setelah data di SCELE diubah)."""
        with self._lock:
            self._isi.pop(kunci, None)

    def clear(self) -> None:
        """Kosongkan seluruh isi cache (statistik hit/miss tidak diubah)."""
        with self._lock:
            self._isi.clear()

    def reset_statistik(self) -> None:
        """Nolkan penghitung hit/miss, mis. sebelum pengukuran di tes."""
        self._hit = 0
        self._miss = 0

    @property
    def ukuran(self) -> int:
        return len(self._isi)

    def info(self) -> dict:
        """Ringkasan kondisi cache untuk endpoint diagnostik."""
        total = self._hit + self._miss
        return {
            "ttlDetik": self.ttl_detik,
            "entri": self.ukuran,
            "maxEntri": self.max_entri,
            "hit": self._hit,
            "miss": self._miss,
            "hitRate": round(self._hit / total, 3) if total else 0.0,
        }

    def _buang_yang_paling_cepat_kedaluwarsa(self) -> None:
        """Buang entri dengan waktu kedaluwarsa paling awal (paling lama dibuat)."""
        if not self._isi:
            return
        kunci_lama = min(self._isi, key=lambda k: self._isi[k][0])
        del self._isi[kunci_lama]
