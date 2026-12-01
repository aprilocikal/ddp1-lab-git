"""
GET /py/summary?userId=xxx&days=7

Ringkasan beban tugas: jumlah per urgensi, per mata kuliah, tenggat terdekat,
dan sebaran tugas harian. Dipakai untuk kartu ringkasan di dashboard.
"""

import time

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from routers.events import ambil_semua_event
from services.storage import get_user
from services.summary import ringkas_beban

router = APIRouter()


@router.get("/summary")
async def summary(
    userId: str = Query(...),
    days: int = Query(7, ge=1, le=30, description="Rentang hari untuk beban harian"),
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

        # mengambil daftar event lewat jalur yang sama dengan /py/events,
        # jadi angka ringkasan tidak mungkin berbeda dengan daftar tugasnya.
        events = await ambil_semua_event(user, userId, refresh)
        return JSONResponse(
            {
                "success": True,
                "summary": ringkas_beban(events, int(time.time()), days),
            }
        )

    except Exception as error:
        return JSONResponse(
            {"error": str(error) or "Gagal membuat ringkasan tugas"}, status_code=500
        )
