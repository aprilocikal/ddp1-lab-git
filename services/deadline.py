"""
Helper perhitungan deadline — satu sumber kebenaran untuk seluruh backend.

Sebelum modul ini ada, logika "berapa lama lagi" dan "seberapa mendesak"
ditulis ulang di tiga tempat (routers/events.py, routers/calendar.py, cli.py)
sehingga hasilnya bisa berbeda. Semua perhitungan sekarang dipusatkan di sini
supaya endpoint HTTP dan CLI selalu memberi jawaban yang sama.

Semua fungsi di modul ini murni (pure): tidak ada I/O, tidak ada jaringan,
waktu "sekarang" bisa dioper sebagai parameter sehingga mudah dites.
"""

import math
import time
from typing import Any, Optional

# Batas waktu (dalam detik) yang dipakai untuk menentukan tingkat urgensi
SEHARI = 24 * 60 * 60
TIGA_HARI = 3 * SEHARI

# Label urgensi yang dikirim ke frontend. Nilainya sengaja berupa string
# (bukan angka) karena langsung dipakai sebagai nama class CSS di EventCard.js.
OVERDUE = "overdue"
CRITICAL = "critical"
WARNING = "warning"
NORMAL = "normal"

# Label yang ditampilkan ke pengguna saat tidak ada data waktu yang valid
TEKS_TANPA_DEADLINE = "Tanpa tenggat"


def hitung_sisa_detik(timestart: Optional[int], sekarang: Optional[int] = None) -> Optional[int]:
    """
    Hitung sisa waktu dalam detik menuju `timestart`.

    Mengembalikan None jika `timestart` kosong/0, karena event seperti
    "catatan kalender" di Moodle tidak punya jam mulai.
    """
    if not timestart:
        return None

    if sekarang is None:
        sekarang = int(time.time())

    return int(timestart) - int(sekarang)


def klasifikasi_urgensi(sisa_detik: Optional[int]) -> str:
    """
    Petakan sisa detik menjadi salah satu label urgensi.

    Aturannya sama persis dengan yang dipakai frontend:
      overdue  -> tenggat sudah lewat
      critical -> kurang dari 24 jam lagi
      warning  -> kurang dari 3 hari lagi
      normal   -> 3 hari atau lebih
    """
    if sisa_detik is None:
        return NORMAL

    # math.floor dipakai (bukan pembagian biasa) supaya konsisten dengan
    # perhitungan lama: 23 jam 59 menit tetap dihitung 23 jam.
    jam_tersisa = math.floor(sisa_detik / 3600)
    hari_tersisa = math.floor(jam_tersisa / 24)

    if sisa_detik < 0:
        return OVERDUE
    if jam_tersisa < 24:
        return CRITICAL
    if hari_tersisa < 3:
        return WARNING
    return NORMAL


def format_sisa_waktu(sisa_detik: Optional[int]) -> str:
    """
    Ubah sisa detik menjadi teks Bahasa Indonesia yang enak dibaca.

    Contoh: "Sudah lewat", "45 menit lagi", "7 jam lagi", "2 hari lagi".
    """
    if sisa_detik is None:
        return TEKS_TANPA_DEADLINE

    if sisa_detik < 0:
        return "Sudah lewat"

    jam_tersisa = math.floor(sisa_detik / 3600)
    hari_tersisa = math.floor(jam_tersisa / 24)

    if jam_tersisa < 1:
        return f"{math.floor(sisa_detik / 60)} menit lagi"
    if jam_tersisa < 24:
        return f"{jam_tersisa} jam lagi"
    return f"{hari_tersisa} hari lagi"


def ringkas_deadline(timestart: Optional[int], sekarang: Optional[int] = None) -> dict[str, Any]:
    """
    Gabungkan semua perhitungan deadline dalam satu dictionary.

    Kunci yang dihasilkan:
      secondsLeft  : sisa detik apa adanya (bisa negatif jika sudah lewat)
      hoursLeft    : sisa jam, dibatasi minimal 0 agar frontend tidak
                     menampilkan angka negatif
      daysLeft     : sisa hari, dibatasi minimal 0
      urgency      : "overdue" | "critical" | "warning" | "normal"
      timeLeftText : teks siap tampil, mis. "2 hari lagi"
    """
    sisa = hitung_sisa_detik(timestart, sekarang)

    if sisa is None:
        return {
            "secondsLeft": None,
            "hoursLeft": None,
            "daysLeft": None,
            "urgency": NORMAL,
            "timeLeftText": TEKS_TANPA_DEADLINE,
        }

    jam = math.floor(sisa / 3600)
    hari = math.floor(jam / 24)

    return {
        "secondsLeft": sisa,
        "hoursLeft": max(0, jam),
        "daysLeft": max(0, hari),
        "urgency": klasifikasi_urgensi(sisa),
        "timeLeftText": format_sisa_waktu(sisa),
    }
