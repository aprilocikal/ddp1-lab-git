"""
GET /py/events?userId=xxx
Mirror of app/api/events/route.js
"""

import time

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from services.deadline import ringkas_deadline
from services.moodle import get_upcoming_events
from services.storage import get_user, get_done_events

router = APIRouter()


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

        data, done_events = await _gather_events_data(user["token"], userId, refresh)

        now = int(time.time())
        raw_events = data.get("events", []) if isinstance(data, dict) else []

        formatted = []
        for event in raw_events:
            # Semua hitungan "berapa lama lagi" dan tingkat urgensi diserahkan
            # ke services/deadline.py supaya hasilnya sama dengan CLI & kalender.
            jadwal = ringkas_deadline(event.get("timestart"), now)

            course = event.get("course") or {}
            action = event.get("action") or None

            formatted.append(
                {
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
            )

        # Sort by timestart ascending (soonest first)
        formatted.sort(key=lambda e: e.get("timestart") or 0)

        return JSONResponse({"success": True, "events": formatted})

    except Exception as error:
        return JSONResponse(
            {"error": str(error) or "Gagal mengambil data events"}, status_code=500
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
