"""
Endpoint deadline SCELE.

GET /py/events?userId=xxx      -> daftar deadline dalam format JSON
GET /py/events/ics?userId=xxx  -> daftar deadline sebagai berkas kalender .ics

Mirror of app/api/events/route.js
"""

import time

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse, Response

from services.deadline import ringkas_deadline
from services.ics import buat_ics
from services.moodle import get_upcoming_events
from services.storage import get_user, get_done_events

router = APIRouter()


def susun_event(event: dict, done_events: dict, sekarang: int) -> dict:
    """
    Ubah satu event mentah dari Moodle menjadi bentuk yang dipakai aplikasi.

    Dipakai bersama oleh endpoint JSON dan endpoint .ics, sehingga kedua
    keluaran selalu berisi data yang sama (tidak ada logika ganda).
    """
    # Hitungan "berapa lama lagi" & urgensi diserahkan ke services/deadline.py
    jadwal = ringkas_deadline(event.get("timestart"), sekarang)

    course = event.get("course") or {}
    action = event.get("action") or None

    return {
        "id": event.get("id"),
        "name": event.get("name"),
        "description": event.get("description"),
        "courseName": course.get("fullname") or event.get("coursename") or "Unknown",
        "courseId": event.get("courseid"),
        "timestart": event.get("timestart"),
        "timeduration": event.get("timeduration"),
        "eventtype": event.get("eventtype"),
        "modulename": event.get("modulename"),
        "url": event.get("url") or (action.get("url") if action else None),
        "action": action,
        "instance": event.get("instance"),
        "urgency": jadwal["urgency"],
        "timeLeftText": jadwal["timeLeftText"],
        "hoursLeft": jadwal["hoursLeft"],
        "isDone": bool(done_events.get(str(event.get("id")))),
    }


async def ambil_semua_event(user: dict, userId: str, refresh: bool) -> list[dict]:
    """
    Ambil event dari Moodle + status selesai, lalu kembalikan versi terformat.

    Fungsi publik karena dipakai juga oleh endpoint /py/summary agar angka
    ringkasan selalu berasal dari data yang sama dengan daftar tugas.
    """
    data, done_events = await _gather_events_data(user["token"], userId, refresh)

    sekarang = int(time.time())
    mentah = data.get("events", []) if isinstance(data, dict) else []

    hasil = [susun_event(event, done_events, sekarang) for event in mentah]
    hasil.sort(key=lambda e: e.get("timestart") or 0)
    return hasil


@router.get("/events")
async def events(
    userId: str = Query(...),
    refresh: bool = Query(False, description="Lewati cache dan ambil data terbaru"),
):
    if not userId:
        return JSONResponse({"error": "userId diperlukan"}, status_code=400)

    try:
        user = await get_user(userId)
        if not user:
            return JSONResponse(
                {"error": "User tidak ditemukan. Silakan login ulang."}, status_code=404
            )

        return JSONResponse(
            {"success": True, "events": await ambil_semua_event(user, userId, refresh)}
        )

    except Exception as error:
        return JSONResponse(
            {"error": str(error) or "Gagal mengambil data events"}, status_code=500
        )


@router.get("/events/ics")
async def events_ics(
    userId: str = Query(...),
    days: int = Query(
        30, ge=1, le=365, description="Ambil deadline dalam N hari ke depan"
    ),
    hanya_belum_selesai: bool = Query(
        True, description="Lewati tugas yang sudah ditandai selesai"
    ),
    refresh: bool = Query(False, description="Lewati cache dan ambil data terbaru"),
):
    """
    Ekspor deadline ke berkas .ics.

    Berkas hasilnya bisa dibuka di Google Calendar (Setelan > Impor & ekspor)
    atau langsung lewat tautan /py/events/ics?userId=... di browser.
    Hanya deadline yang belum lewat dan berada dalam rentang `days` hari yang
    ikut diekspor, supaya kalender tidak penuh tugas lama.
    """
    if not userId:
        return JSONResponse({"error": "userId diperlukan"}, status_code=400)

    try:
        user = await get_user(userId)
        if not user:
            return JSONResponse(
                {"error": "User tidak ditemukan. Silakan login ulang."}, status_code=404
            )

        semua = await ambil_semua_event(user, userId, refresh)

        sekarang = int(time.time())
        batas_akhir = sekarang + days * 86_400
        dipilih = [
            event
            for event in semua
            if event.get("timestart")
            and sekarang <= event["timestart"] <= batas_akhir
            and not (hanya_belum_selesai and event.get("isDone"))
        ]

        isi = buat_ics(dipilih, nama_kalender="Deadline SCELE Notif", sekarang=sekarang)
        nama_berkas = time.strftime("scele-deadline-%Y%m%d.ics", time.localtime(sekarang))

        return Response(
            content=isi,
            media_type="text/calendar; charset=utf-8",
            headers={
                # Membuat browser langsung mengunduh berkas, bukan menampilkannya
                "Content-Disposition": f'attachment; filename="{nama_berkas}"',
            },
        )

    except Exception as error:
        return JSONResponse(
            {"error": str(error) or "Gagal membuat berkas kalender"}, status_code=500
        )


async def _gather_events_data(token: str, user_id: str, force_refresh: bool = False):
    """
    Ambil data Moodle dan status "selesai" secara paralel.

    force_refresh diteruskan ke Moodle supaya tombol Refresh di dashboard
    benar-benar melewati cache, bukan mengembalikan data lama.
    """
    import asyncio

    return await asyncio.gather(
        get_upcoming_events(token, force_refresh=force_refresh),
        get_done_events(user_id),
    )
