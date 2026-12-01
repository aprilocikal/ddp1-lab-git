"""
Ringkasan beban tugas mahasiswa.

Modul ini menjawab pertanyaan yang sering muncul menjelang UTS/UAS:
"minggu ini aku ada berapa tugas, dan mata kuliah mana yang paling menumpuk?"

Fungsi utamanya murni (tanpa I/O) sehingga mudah dites dan bisa dipakai ulang
oleh CLI maupun endpoint HTTP.
"""

from collections import Counter
from datetime import datetime, timezone
from typing import Any, Optional

URGENSI_VALID = ("overdue", "critical", "warning", "normal")


def _tanggal_utc(epoch: int) -> str:
    """Ubah timestamp menjadi tanggal UTC berformat YYYY-MM-DD."""
    return datetime.fromtimestamp(int(epoch), tz=timezone.utc).strftime("%Y-%m-%d")


def ringkas_beban(
    events: list[dict], sekarang: Optional[int] = None, horizon_hari: int = 7
) -> dict:
    """
    Susun ringkasan dari daftar event yang sudah diformat backend.

    Parameter:
      events       : hasil susun_event() — memakai kunci urgency, courseName,
                     timestart, isDone, name, timeLeftText
      sekarang     : timestamp Unix "sekarang" (bisa dioper saat pengujian)
      horizon_hari : berapa hari ke depan yang dihitung sebagai beban terdekat

    Tugas yang sudah ditandai selesai tetap dihitung di total, tetapi tidak
    dihitung sebagai beban maupun sebagai tenggat terdekat.
    """
    if sekarang is None:
        sekarang = int(datetime.now(tz=timezone.utc).timestamp())

    belum_selesai = [event for event in events if not event.get("isDone")]

    # 1. Hitung per tingkat urgensi
    per_urgensi = {urgensi: 0 for urgensi in URGENSI_VALID}
    for event in belum_selesai:
        urgensi = event.get("urgency")
        if urgensi not in per_urgensi:
            urgensi = "normal"
        per_urgensi[urgensi] += 1

    # 2. Hitung per mata kuliah + tenggat terdekatnya
    per_matkul: dict[str, dict[str, Any]] = {}
    for event in belum_selesai:
        nama = event.get("courseName") or "Tanpa mata kuliah"
        catatan = per_matkul.setdefault(
            nama,
            {"courseName": nama, "belumSelesai": 0, "tenggatTerdekat": None},
        )
        catatan["belumSelesai"] += 1

        timestart = event.get("timestart")
        if timestart and (
            catatan["tenggatTerdekat"] is None or timestart < catatan["tenggatTerdekat"]
        ):
            catatan["tenggatTerdekat"] = timestart

    # Mata kuliah dengan tenggat paling dekat tampil lebih dulu; yang tidak
    # punya tenggat diletakkan paling bawah.
    daftar_matkul = sorted(
        per_matkul.values(),
        key=lambda item: item["tenggatTerdekat"] or float("inf"),
    )

    # 3. Tenggat terdekat yang belum lewat
    akan_datang = [
        event
        for event in belum_selesai
        if event.get("timestart") and event["timestart"] >= sekarang
    ]
    terdekat = min(akan_datang, key=lambda e: e["timestart"]) if akan_datang else None

    # 4. Sebaran beban harian dalam `horizon_hari` hari ke depan
    hitung_harian = Counter()
    for event in belum_selesai:
        timestart = event.get("timestart")
        if timestart and sekarang <= timestart < sekarang + horizon_hari * 86_400:
            hari_ke = (timestart - sekarang) // 86_400
            hitung_harian[hari_ke] += 1

    beban_harian = [
        {
            "hariKe": hari,
            "tanggal": _tanggal_utc(sekarang + hari * 86_400),
            "jumlah": hitung_harian.get(hari, 0),
        }
        for hari in range(horizon_hari)
    ]

    return {
        "totalTugas": len(events),
        "belumSelesai": len(belum_selesai),
        "selesai": len(events) - len(belum_selesai),
        "perUrgensi": per_urgensi,
        "perMataKuliah": daftar_matkul,
        "tenggatTerdekat": (
            {
                "id": terdekat.get("id"),
                "name": terdekat.get("name"),
                "courseName": terdekat.get("courseName"),
                "timestart": terdekat.get("timestart"),
                "timeLeftText": terdekat.get("timeLeftText"),
            }
            if terdekat
            else None
        ),
        "horizonHari": horizon_hari,
        "bebanHarian": beban_harian,
    }
