"""
GET /py/calendar?userId=xxx&year=YYYY&month=M
Mirror of app/api/calendar/route.js
"""

import time

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from services.deadline import ringkas_deadline
from services.moodle import get_monthly_events
from services.storage import get_user

router = APIRouter()


@router.get("/calendar")
async def calendar(
    userId: str = Query(...),
    year: int = Query(...),
    month: int = Query(...),
    refresh: bool = Query(False, description="Lewati cache dan ambil data terbaru"),
):
    if not userId:
        return JSONResponse({"error": "Parameter tidak lengkap"}, status_code=400)

    # Rentang tahun/bulan divalidasi manual (bukan lewat Query(ge=..., le=...))
    # supaya pesan errornya berbahasa Indonesia dan seragam dengan endpoint lain.
    # Tanpa ini, month=13 diteruskan ke Moodle dan berakhir sebagai error 500.
    if not 2000 <= year <= 2100:
        return JSONResponse(
            {"error": "Tahun harus di antara 2000 dan 2100"}, status_code=400
        )
    if not 1 <= month <= 12:
        return JSONResponse(
            {"error": "Bulan harus di antara 1 dan 12"}, status_code=400
        )

    try:
        user = await get_user(userId)
        if not user:
            return JSONResponse({"error": "User tidak ditemukan"}, status_code=404)

        data = await get_monthly_events(user["token"], year, month, force_refresh=refresh)

        # Extract all events from the weekly view structure
        all_events: list = []
        if isinstance(data, dict) and data.get("weeks"):
            for week in data["weeks"]:
                for day in (week.get("days") or []):
                    day_events = day.get("events") or []
                    if day_events:
                        all_events.extend(day_events)

        now = int(time.time())
        events = []
        for event in all_events:
            # Hitungan urgensi memakai modul yang sama dengan /py/events
            # sehingga warna badge di kalender konsisten dengan daftar tugas.
            jadwal = ringkas_deadline(event.get("timestart"), now)

            course = event.get("course") or {}
            action = event.get("action") or None

            events.append(
                {
                    "id": event.get("id"),
                    "name": event.get("name"),
                    "description": event.get("description"),
                    "courseName": course.get("fullname") or event.get("coursename") or "Unknown",
                    "courseId": course.get("id") or event.get("courseid"),
                    "timestart": event.get("timestart"),
                    "timeduration": event.get("timeduration"),
                    "eventtype": event.get("eventtype"),
                    "modulename": event.get("modulename"),
                    "url": event.get("url") or (action.get("url") if action else None),
                    "action": action,
                    "instance": event.get("instance"),
                    "urgency": jadwal["urgency"],
                }
            )

        return JSONResponse({"events": events})

    except Exception as error:
        return JSONResponse({"error": str(error)}, status_code=500)
