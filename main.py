"""
FastAPI app entrypoint for SCELE Notif Python backend.
All routes are mounted under the /py prefix and /storage prefix.
"""

import logging
import os
import sys
import time
from pathlib import Path

# Pastikan direktori ini selalu ada di sys.path agar import routers berjalan mulus
_base_dir = Path(__file__).resolve().parent
if str(_base_dir) not in sys.path:
    sys.path.insert(0, str(_base_dir))

# Fungsi pembaca file .env bawaan (tidak membutuhkan library eksternal)
def _load_env_file(filepath: Path) -> None:
    if not filepath.exists():
        return
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip("'\"")
                if k and k not in os.environ:
                    os.environ[k] = v
    except Exception:
        pass

for _env_path in [
    _base_dir / ".env",
    _base_dir / ".env.local",
    _base_dir.parent / "scele" / ".env.local",
    _base_dir.parent / ".env",
]:
    _load_env_file(_env_path)

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse


def _level_log(nama: str | None) -> int:
    """
    Terjemahkan nama level dari environment variable LOG_LEVEL menjadi
    konstanta logging. Nilai tak dikenal (mis. typo "INFOO") tidak membuat
    aplikasi gagal start, cukup jatuh ke INFO.
    """
    if not nama:
        return logging.INFO

    level = getattr(logging, str(nama).strip().upper(), None)
    return level if isinstance(level, int) else logging.INFO


# Konfigurasi logging global: waktu | level | nama modul | pesan
# basicConfig tidak melakukan apa-apa jika handler sudah ada (mis. saat uvicorn
# --reload), sehingga log tidak tercetak dua kali.
logging.basicConfig(
    level=_level_log(os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)

logger = logging.getLogger("scele")

from routers import (
    auth,
    calendar,
    completion,
    courses,
    events,
    grades,
    storage_api,
    summary,
    user,
)
from services import moodle

# ── Konfigurasi CORS ─────────────────────────────────────────────────────────
# Origin yang diizinkan mengakses backend selama pengembangan. Bisa ditimpa
# lewat environment CORS_ORIGINS (dipisah koma) — misalnya kalau port dev
# Next.js diganti atau frontend diakses dari HP lewat IP lokal.
ORIGIN_CORS_BAWAAN = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
]


def _parse_cors_origins(mentah: str | None) -> list[str]:
    """
    Baca daftar origin dari environment.

    Format: "http://localhost:3000,http://192.168.1.5:3000".
    Spasi dan garis miring di akhir dibuang supaya tidak salah cocok, dan
    nilai kosong/ngawur jatuh ke daftar bawaan agar aplikasi tetap jalan.
    """
    if not mentah or not str(mentah).strip():
        return list(ORIGIN_CORS_BAWAAN)

    hasil = [
        origin.strip().rstrip("/")
        for origin in str(mentah).split(",")
        if origin.strip()
    ]
    return hasil or list(ORIGIN_CORS_BAWAAN)


app = FastAPI(
    title="SCELE Notif Python Backend (DDP1)",
    description="Python backend untuk SCELE Notif — Moodle integration & storage",
    version="1.0.0",
)

# CORS — allow the Next.js dev server (daftar origin bisa diatur lewat env)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_cors_origins(os.getenv("CORS_ORIGINS")),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_setiap_request(request: Request, call_next):
    """
    Catat setiap request beserta status dan durasinya.

    Berguna saat demo: kelihatan jelas endpoint mana yang lambat atau error,
    tanpa harus menebak dari pesan di browser.
    """
    mulai = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        # Dicatat dulu di sini karena exception yang lolos dari router tidak
        # lagi membawa informasi durasi.
        logger.exception("GAGAL %s %s", request.method, request.url.path)
        raise

    durasi_ms = (time.perf_counter() - mulai) * 1000
    logger.info(
        "%s %s -> %s (%.1f ms)",
        request.method,
        request.url.path,
        response.status_code,
        durasi_ms,
    )
    return response


@app.exception_handler(Exception)
async def tangani_error_tak_terduga(request: Request, exc: Exception):
    """
    Jaring terakhir untuk error yang tidak tertangkap router.

    Detail teknis (stack trace) hanya masuk ke log server. Yang dikirim ke
    klien cukup pesan umum Bahasa Indonesia agar isi kode & path server tidak
    bocor ke pengguna.
    """
    logger.exception("Error tak terduga di %s %s", request.method, request.url.path)
    return JSONResponse(
        {"error": "Terjadi kesalahan pada server. Silakan coba lagi."},
        status_code=500,
    )

# Include all Moodle routers with /py prefix
app.include_router(auth.router, prefix="/py", tags=["Auth"])
app.include_router(events.router, prefix="/py", tags=["Events"])
app.include_router(grades.router, prefix="/py", tags=["Grades"])
app.include_router(courses.router, prefix="/py", tags=["Courses"])
app.include_router(calendar.router, prefix="/py", tags=["Calendar"])
app.include_router(completion.router, prefix="/py", tags=["Completion"])
app.include_router(user.router, prefix="/py", tags=["User"])
app.include_router(summary.router, prefix="/py", tags=["Summary"])

# Include Storage API for Next.js storage.js integration
app.include_router(storage_api.router, prefix="/storage", tags=["Storage"])
app.include_router(storage_api.router, prefix="/py/storage", tags=["Storage"])


@app.get("/")
async def root():
    return {
        "project": "SCELE Notif - DDP1 Python Backend",
        "status": "running",
        "docs": "/docs",
        "endpoints": [
            "/py/auth",
            "/py/events",
            "/py/events/ics",
            "/py/summary",
            "/py/grades",
            "/py/courses/{courseId}/contents",
            "/py/calendar",
            "/py/completion",
            "/py/user",
            "/py/cache",
            "/storage/users",
            "/storage/subscriptions",
            "/storage/done-events",
        ],
    }


@app.get("/py/health")
async def health():
    return {"status": "ok", "service": "scele-notif-python-ddp1"}


@app.get("/py/cache")
async def cache_status():
    """
    Diagnostik cache panggilan Moodle.

    Menampilkan lama cache, jumlah entri tersimpan, serta berapa kali cache
    berhasil dipakai (hit) dibanding harus memanggil SCELE lagi (miss).
    Berguna saat demo untuk membuktikan cache benar-benar bekerja.
    """
    return {"success": True, "cache": moodle.cache_info()}
