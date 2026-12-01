"""
Pembuat berkas iCalendar (.ics) dari daftar deadline SCELE.

Format yang dipakai mengikuti RFC 5545. Hasilnya bisa langsung diimpor ke
Google Calendar, Apple Calendar, atau Outlook, sehingga mahasiswa bisa melihat
deadline SCELE di aplikasi kalender masing-masing.

Modul ini murni: tidak menyentuh jaringan, hanya menyusun teks.
"""

from datetime import datetime, timezone
from typing import Any, Iterable, Optional

# RFC 5545 mewajibkan CRLF sebagai pemisah baris (bukan LF biasa)
CRLF = "\r\n"

# Panjang maksimal satu baris .ics adalah 75 oktet (byte UTF-8).
BATAS_BARIS = 75


def _escape_teks(teks: Any) -> str:
    """
    Amankan teks agar tidak merusak struktur .ics.

    Karakter yang punya arti khusus di iCalendar (backslash, titik koma, koma,
    dan baris baru) harus di-escape. Nama tugas dari Moodle sering memuat koma
    atau enter, jadi langkah ini wajib.
    """
    if teks is None:
        return ""

    hasil = str(teks)
    hasil = hasil.replace("\\", "\\\\")
    hasil = hasil.replace(";", "\\;")
    hasil = hasil.replace(",", "\\,")
    hasil = hasil.replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n")
    return hasil


def _lipat_baris(baris: str) -> str:
    """
    Potong baris yang lebih panjang dari 75 byte (RFC 5545 bagian 3.1).

    Pemotongan dilakukan per karakter lalu dihitung panjang byte-nya, supaya
    karakter non-ASCII (é, emoji, huruf China) tidak terbelah di tengah dan
    menghasilkan berkas rusak. Baris lanjutan diawali satu spasi.
    """
    byte_baris = baris.encode("utf-8")
    if len(byte_baris) <= BATAS_BARIS:
        return baris

    potongan: list[str] = []
    buffer = ""
    batas = BATAS_BARIS

    for karakter in baris:
        # Baris lanjutan menyisakan 1 byte untuk spasi di awal
        if len((buffer + karakter).encode("utf-8")) > batas:
            potongan.append(buffer)
            buffer = karakter
            batas = BATAS_BARIS - 1
        else:
            buffer += karakter

    potongan.append(buffer)
    return CRLF.join([potongan[0]] + [" " + p for p in potongan[1:]])


def _waktu_utc(epoch: Optional[int]) -> str:
    """Ubah timestamp Unix menjadi format UTC iCalendar: 20261201T093000Z."""
    if not epoch:
        return ""
    return datetime.fromtimestamp(int(epoch), tz=timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def buat_ics(
    events: Iterable[dict],
    nama_kalender: str = "Deadline SCELE",
    sekarang: Optional[int] = None,
    base_url: str = "https://scele.cs.ui.ac.id",
) -> str:
    """
    Susun isi berkas .ics dari daftar event yang sudah diformat backend.

    Setiap event harus punya setidaknya `id`, `name`, dan `timestart`.
    Kunci lain (`courseName`, `description`, `url`, `timeduration`) dipakai
    bila tersedia.
    """
    if sekarang is None:
        sekarang = int(datetime.now(tz=timezone.utc).timestamp())

    stempel = _waktu_utc(sekarang)
    baris: list[str] = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//SCELE Notif DDP1//ID",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_escape_teks(nama_kalender)}",
    ]

    for event in events:
        timestart = event.get("timestart")
        if not timestart:
            # Event tanpa jam mulai (mis. catatan) tidak bisa jadi VEVENT
            continue

        event_id = event.get("id") or f"{timestart}-{event.get('name', '')}"
        nama = event.get("name") or "Tugas SCELE"
        course = event.get("courseName")
        ringkasan = f"[{course}] {nama}" if course and course != "Unknown" else nama

        baris.extend(
            [
                "BEGIN:VEVENT",
                f"UID:scele-{_escape_teks(event_id)}@scele-notif",
                f"DTSTAMP:{stempel}",
                f"DTSTART:{_waktu_utc(timestart)}",
            ]
        )

        durasi = int(event.get("timeduration") or 0)
        if durasi > 0:
            baris.append(f"DTEND:{_waktu_utc(int(timestart) + durasi)}")

        baris.append(f"SUMMARY:{_escape_teks(ringkasan)}")

        deskripsi = event.get("description") or ""
        if not deskripsi and event.get("modulename"):
            deskripsi = f"Jenis aktivitas: {event['modulename']}"
        if deskripsi:
            baris.append(f"DESCRIPTION:{_escape_teks(deskripsi)}")

        url_tugas = event.get("url")
        if url_tugas:
            baris.append(f"URL:{_escape_teks(url_tugas)}")

        baris.append("END:VEVENT")

    baris.append("END:VCALENDAR")

    # Setiap baris dilipat sesuai batas RFC, lalu digabung dengan CRLF.
    return CRLF.join(_lipat_baris(b) for b in baris) + CRLF
