# SCELE Notif — Aplikasi Monitoring Akademik & Notifikasi SCELE UI

**SCELE Notif** adalah aplikasi *Progressive Web App* (PWA) dan *backend* Python (FastAPI + CLI) yang terintegrasi langsung dengan **Moodle REST API SCELE Fasilkom Universitas Indonesia** (`https://scele.cs.ui.ac.id`).

Proyek ini dikembangkan dalam struktur *monorepo* untuk memenuhi **Tugas Akhir Dasar-Dasar Pemrograman 1 (DDP 1) Fasilkom UI**, menggabungkan:
1. **Backend & CLI Python** (`FastAPI`, `Uvicorn`, `HTTPX`, `AsyncIO`, serta penyimpanan JSON lokal) untuk komunikasi API Moodle, manajemen data, dan antarmuka terminal interaktif.
2. **Frontend Web & PWA** (`Next.js 16`, `React 19`, `Web Push VAPID`, `Upstash Redis`, dan `Google Gemini AI`) yang responsif dan dapat diinstal langsung di HP (Android & iOS Safari *Add to Home Screen*).

---

## Daftar Isi

- [Arsitektur Sistem](#arsitektur-sistem)
- [Struktur Direktori](#struktur-direktori)
- [Penjelasan Detail Fungsi Backend Python](#penjelasan-detail-fungsi-backend-python)
  - [1. Entrypoint & Server (`main.py`, `run.py`)](#1-entrypoint--server-mainpy-runpy)
  - [2. Antarmuka Terminal Interaktif (`cli.py`)](#2-antarmuka-terminal-interaktif-clipy)
  - [3. Integrasi Moodle REST API (`services/moodle.py`)](#3-integrasi-moodle-rest-api-servicesmoodlepy)
  - [4. Penyimpanan Data JSON Lokal (`services/storage.py`)](#4-penyimpanan-data-json-lokal-servicesstoragepy)
  - [5. Daftar Router & Endpoint FastAPI (`routers/`)](#5-daftar-router--endpoint-fastapi-routers)
  - [6. Utilitas Tambahan (`services/deadline.py`, `cache.py`, `ics.py`, `summary.py`)](#6-utilitas-tambahan-servicesdeadlinepy-cachepy-icspy-summarypy)
- [Penjelasan Detail Fitur & Fungsi Frontend (`scele/`)](#penjelasan-detail-fitur--fungsi-frontend-scele)
  - [1. Halaman & Komponen Utama](#1-halaman--komponen-utama)
  - [2. Modul Utilitas (`scele/lib/`)](#2-modul-utilitas-scelelib)
  - [3. Next.js API Routes & Fitur Lanjutan](#3-nextjs-api-routes--fitur-lanjutan)
- [Konfigurasi Environment Variables](#konfigurasi-environment-variables)
- [Pengujian Otomatis (`tests/`)](#pengujian-otomatis-tests)
- [Cara Instalasi & Menjalankan](#cara-instalasi--menjalankan)
- [Deployment ke Vercel](#deployment-ke-vercel)

---

## Arsitektur Sistem

```
┌───────────────────────────┐       ┌──────────────────────────────────────┐
│   Pengguna (Browser/HP)   │       │         Pengguna (Terminal)          │
│   Next.js PWA (:3000)     │       │           Python CLI (cli.py)        │
└─────────────┬─────────────┘       └──────────────────┬───────────────────┘
              │ HTTP / Rewrite (/py/*, /storage/*)     │ Async Call
              ▼                                        ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                  Python Backend — FastAPI + Uvicorn (:8000)              │
│  ┌───────────────────────────────┐  ┌─────────────────────────────────┐  │
│  │  routers/                     │  │  services/                      │  │
│  │  • auth, user, grades, events │─▶│  • moodle.py (HTTPX + Retry)    │  │
│  │  • calendar, courses          │  │  • storage.py (JSON + Lock)     │  │
│  │  • completion, storage_api    │  └───────────────┬─────────────────┘  │
│  └───────────────────────────────┘                  │                    │
└─────────────────────────────────────────────────────┼────────────────────┘
                                                      │
                        ┌─────────────────────────────┴────────────────────┐
                        ▼                                                  ▼
     ┌─────────────────────────────────────┐         ┌──────────────────────────────────┐
     │  SCELE Fasilkom UI (Moodle REST)    │         │  Penyimpanan Data                │
     │  https://scele.cs.ui.ac.id          │         │  • Lokal: data/*.json (Python)   │
     │  • /login/token.php                 │         │  • Produksi: Upstash Redis       │
     │  • /webservice/rest/server.php      │         └──────────────────────────────────┘
     └─────────────────────────────────────┘
```

---

## Struktur Direktori

```text
ddp1-lab-git/
├── main.py                  # Aplikasi utama FastAPI, middleware CORS, & mounting router
├── run.py                   # Skrip runner cepat untuk menjalankan Uvicorn di port 8000
├── cli.py                   # Aplikasi CLI interaktif berbasis terminal
├── requirements.txt         # Daftar dependensi Python (fastapi, uvicorn, httpx)
├── start-dev.bat            # Skrip otomatis (Windows) untuk menjalankan Backend + Frontend bersamaan
├── .env.example             # Contoh konfigurasi environment Python
├── data/                    # Direktori penyimpanan data JSON lokal (otomatis dibuat)
│   ├── users.json           # Data sesi & token Moodle pengguna
│   ├── subscriptions.json   # Data langganan Web Push Notification
│   ├── cache.json           # Hash SHA-256 untuk deteksi perubahan nilai/tugas
│   └── done_events.json     # Daftar tugas/event yang ditandai selesai oleh pengguna
├── services/
│   ├── moodle.py            # Klien async Moodle Web Service REST API (timeout, retry, cache)
│   ├── storage.py           # Baca/tulis file JSON lokal dengan penulisan atomik (asyncio.Lock)
│   ├── deadline.py          # Perhitungan sisa waktu & klasifikasi urgensi (dipakai semua endpoint)
│   ├── cache.py             # Cache in-memory berdurasi (TTL) untuk respons Moodle
│   ├── ics.py               # Penyusun berkas kalender .ics sesuai RFC 5545
│   └── summary.py           # Ringkasan beban tugas (per urgensi, per mata kuliah, per hari)
├── routers/
│   ├── auth.py              # Endpoint autentikasi SSO UI ke SCELE (/py/auth)
│   ├── user.py              # Endpoint profil pengguna terbaru (/py/user)
│   ├── grades.py            # Endpoint daftar mata kuliah & nilai (/py/grades)
│   ├── events.py            # Endpoint deadline tugas (/py/events & /py/events/ics)
│   ├── summary.py           # Endpoint ringkasan beban tugas (/py/summary)
│   ├── calendar.py          # Endpoint kalender akademik bulanan (/py/calendar)
│   ├── courses.py           # Endpoint isi materi & modul per mata kuliah (/py/courses/{id}/contents)
│   ├── completion.py        # Endpoint update status selesai aktivitas (/py/completion)
│   └── storage_api.py       # REST API proxy untuk storage lokal (/storage/* & /py/storage/*)
├── tests/                   # Pengujian otomatis (unittest bawaan Python, tanpa dependensi baru)
│   ├── test_app.py          # Aplikasi bisa start, endpoint dasar, validasi parameter
│   ├── test_deadline.py     # Batas waktu: 0 detik, 1 jam, 1 hari, 3 hari
│   ├── test_events.py       # Label urgensi, urutan deadline, status selesai
│   ├── test_calendar.py     # Validasi tahun/bulan & perataan event bulanan
│   ├── test_ics.py          # Struktur, escape, dan pelipatan baris berkas .ics
│   ├── test_summary.py      # Perhitungan ringkasan beban tugas
│   ├── test_cache.py        # Kedaluwarsa TTL & batas entri cache
│   ├── test_moodle_cache.py # Cache benar-benar menghemat request ke SCELE
│   ├── test_storage.py      # Simpan/ambil user, hash SHA-256, done-event, logout
│   ├── test_storage_atomic.py # File lama tetap utuh jika penulisan gagal
│   ├── test_error_handling.py # Pesan error 500 tidak membocorkan detail internal
│   ├── test_cli.py          # Pencarian matkul, filter deadline, peta nilai
│   └── test_cors.py         # Origin CORS dari environment & preflight
└── scele/                   # Aplikasi Frontend & PWA (Next.js 16 + React 19)
    ├── app/
    │   ├── page.js          # Halaman Login SSO UI
    │   ├── layout.js        # Root layout, metadata SEO/OpenGraph, & konfigurasi PWA iOS/Android
    │   ├── globals.css      # Styling global & desain mobile-first
    │   ├── dashboard/       # Halaman utama dashboard (Courses, Events, Calendar, Notes)
    │   ├── course/[id]/     # Halaman detail mata kuliah (materi, tugas, nilai, completion)
    │   ├── components/      # Komponen UI (AIChatWidget, CalendarWidget, BubbleTabs, dll.)
    │   └── api/             # Next.js Route Handlers (AI Chat, Polling Cron, Web Push, dll.)
    ├── lib/                 # Modul helper frontend/server (moodle.js, storage.js, push.js, sound.js)
    ├── public/              # Aset statis (manifest.json, sw.js, banner.webp, icons/)
    ├── next.config.mjs      # Konfigurasi Next.js & rewrite proxy ke backend Python (:8000)
    ├── vercel.json          # Konfigurasi Vercel Cron Job (/api/poll)
    └── package.json         # Dependensi Node.js
```

---

## Penjelasan Detail Fungsi Backend Python

Seluruh logika inti Python berada di root repositori (`main.py`, `run.py`, `cli.py`, `services/`, dan `routers/`).

### 1. Entrypoint & Server (`main.py`, `run.py`)

* **`_load_env_file(filepath: Path)`** (`main.py`):
  Membaca file konfigurasi `.env` / `.env.local` secara mandiri menggunakan *standard library* Python (tanpa dependensi eksternal `python-dotenv`), memisahkan pasangan `KEY=VALUE`, mengabaikan komentar `#`, dan memasukkannya ke `os.environ` jika belum ada.
* **Konfigurasi FastAPI & CORS** (`main.py`):
  Menginisialisasi objek `app = FastAPI(...)` dan menambahkan `CORSMiddleware` agar frontend Next.js (`http://localhost:3000`, `http://127.0.0.1:3000`, `http://localhost:3001`) diizinkan mengakses backend Python.
* **Mounting Router**:
  - Router Moodle dipasang di bawah prefix `/py` (`/py/auth`, `/py/events`, `/py/grades`, `/py/courses/{courseId}/contents`, `/py/calendar`, `/py/completion`, `/py/user`).
  - Router penyimpanan dipasang di `/storage` dan `/py/storage`.
* **`GET /` (`root()`)**:
  Mengembalikan status server yang sedang berjalan, lokasi dokumentasi interaktif Swagger (`/docs`), dan daftar seluruh endpoint yang tersedia.
* **`GET /py/health` (`health()`)**:
  Endpoint *health-check* untuk memastikan layanan backend Python aktif (`{"status": "ok", "service": "scele-notif-python-ddp1"}`).
* **`run.py`**:
  Menjalankan server ASGI `uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)` dengan fitur *auto-reload* saat pengembangan.

---

### 2. Antarmuka Terminal Interaktif (`cli.py`)

Aplikasi berbasis konsol/terminal untuk mengakses data SCELE langsung tanpa browser:

* **`menu_login()`**:
  Meminta input `Username SSO` dan `Password SSO` secara aman (password disembunyikan menggunakan `getpass.getpass`), menukarkannya menjadi token via `moodle.get_token()`, mengambil profil pengguna via `moodle.get_site_info()`, lalu menyimpan sesi ke `data/users.json` via `storage.save_user()`.
* **`menu_courses(user)`**:
  Mengambil daftar mata kuliah (`moodle.get_courses`) dan nilai keseluruhan (`moodle.get_grades`), menyaring mata kuliah yang tersembunyi (`visible == 0`), lalu menampilkan nama mata kuliah, *shortname*, ID, nilai, dan persentase progres belajar.
* **`menu_events(user)`**:
  Mengambil daftar tugas/deadline mendatang (`moodle.get_upcoming_events`), menghitung selisih waktu (*countdown* dalam hari atau jam dari `time.time()`), lalu menampilkan judul tugas, nama mata kuliah, sisa waktu, dan tipe modul.
* **`main()`**:
  Loop menu interaktif utama: otomatis mendeteksi sesi login yang sudah tersimpan di `data/users.json` dan menyediakan 9 opsi:
  1. Login / Ganti Akun SSO UI
  2. Lihat Daftar Mata Kuliah & Nilai
  3. Lihat Deadline & Upcoming Tasks
  4. Cari Mata Kuliah (berdasarkan kata kunci pada nama panjang/pendek)
  5. Deadline N Hari ke Depan (bawaan 7 hari, input divalidasi)
  6. Hapus Sesi / Logout (token benar-benar dihapus dari `data/users.json`)
  7. Jalankan FastAPI Server (Port 8000) langsung dari CLI
  8. Ekspor Deadline ke Kalender (.ics) dalam rentang 1–365 hari
  9. Keluar
* **Fungsi bantu murni** (dipisah dari tampilan agar mudah dites):
  - `cari_matkul(courses, kata_kunci)` — menyaring mata kuliah (case-insensitive, membuang `visible == 0`).
  - `filter_deadline(events, hari, sekarang)` — mengambil tugas dalam rentang hari, terurut dari tenggat terdekat.
  - `peta_nilai(grades_data)` — mengubah respons *grade overview* menjadi kamus `{courseid: nilai}`.
  - `format_sisa_waktu(timestart, sekarang)` — teks sisa waktu + label urgensi.

---

### 3. Integrasi Moodle REST API (`services/moodle.py`)

Modul komunikasi *asynchronous* menggunakan `httpx.AsyncClient` ke server SCELE UI (`SCELE_BASE_URL`, default `https://scele.cs.ui.ac.id`):

| Fungsi | Parameter | Penjelasan Detail |
| :--- | :--- | :--- |
| `_load_env_file(filepath)` | `filepath: Path` | Memuat variabel environment dari file `.env` / `.env.local` secara native. |
| `_fetch_with_retry(client, method, url, **kwargs)` | `client`, `method`, `url` | Mengirim HTTP request dengan batas waktu `8.0` detik (`FETCH_TIMEOUT_S`) dan mekanisme *retry* otomatis (`MAX_RETRIES = 1`) dengan *exponential backoff* (`0.5s`) jika terjadi `TimeoutException` atau `ConnectError`. |
| `get_token(username, password)` | `username`, `password` | Melakukan `POST` ke `/login/token.php` dengan service `moodle_mobile_app` untuk memperoleh *Web Service Token* Moodle. |
| `_call_moodle(token, wsfunction, params)` | `token`, `wsfunction`, `params` | Fungsi inti pemanggil `/webservice/rest/server.php` dalam format JSON (`moodlewsrestformat=json`). Memvalidasi respons JSON dan melempar `ValueError` jika Moodle mengembalikan key `exception`. |
| `get_site_info(token)` | `token` | Memanggil `core_webservice_get_site_info` untuk mendapatkan `userid`, `username`, `fullname`, `sitename`, dan `userpictureurl`. |
| `get_courses(token, user_id)` | `token`, `user_id` | Memanggil `core_enrol_get_users_courses` untuk mengambil seluruh mata kuliah yang diikuti mahasiswa. |
| `get_grades(token, user_id)` | `token`, `user_id` | Memanggil `gradereport_overview_get_course_grades` untuk mengambil ringkasan nilai di semua mata kuliah. |
| `get_course_grade_items(token, course_id, user_id)` | `token`, `course_id`, `user_id` | Memanggil `gradereport_user_get_grade_items` untuk rincian komponen nilai (kuis, lab, tugas, UTS/UAS) per mata kuliah. |
| `get_upcoming_events(token)` | `token` | Memanggil `core_calendar_get_calendar_upcoming_view` untuk daftar deadline/aktivitas terdekat. |
| `get_monthly_events(token, year, month)` | `token`, `year`, `month` | Memanggil `core_calendar_get_calendar_monthly_view` untuk seluruh jadwal kalender dalam bulan tertentu. |
| `get_course_contents(token, course_id)` | `token`, `course_id` | Memanggil `core_course_get_contents` untuk mengambil semua *section* mingguan, modul, file materi, dan tautan di dalam mata kuliah. |
| `set_activity_completion(token, cmid, completed)` | `token`, `cmid`, `completed` | Memanggil `core_completion_update_activity_completion_status_manually` untuk menandai selesai (`1`) atau belum selesai (`0`) suatu aktivitas Moodle secara manual. |

> **Cache**: semua fungsi *baca* di atas menyimpan hasilnya selama `MOODLE_CACHE_TTL` detik (bawaan 30, isi `0` untuk mematikan). Kirim `force_refresh=True` — atau `?refresh=1` dari HTTP — untuk memaksa data terbaru. Kunci cache memakai sidik SHA-256 token, jadi token asli tidak tersimpan di memori cache. `set_activity_completion` tidak pernah di-cache karena mengubah data, dan justru mengosongkan cache setelah berhasil.

---

### 4. Penyimpanan Data JSON Lokal (`services/storage.py`)

Pengganti database Redis untuk lingkungan lokal/pengembangan. Semua operasi baca/tulis dilindungi oleh `asyncio.Lock()` agar aman dari *race condition* saat banyak request masuk bersamaan. File tersimpan otomatis di folder `data/`.

| Kategori | Fungsi | Penjelasan Detail |
| :--- | :--- | :--- |
| **Utilitas File** | `_read_json(path)` / `_write_json(path, data)` | Membaca file JSON (mengembalikan `{}` jika file belum ada atau rusak) dan menulis dictionary ke file JSON dengan indentasi rapi (`indent=2`, UTF-8). |
| **Manajemen User** | `save_user(user_id, user_data)` | Menyimpan profil dan token user ke `data/users.json` beserta stempel waktu `updatedAt` (milidetik). |
| | `get_user(user_id)` / `get_all_users()` | Mengambil data satu pengguna berdasarkan `userId` atau seluruh pengguna tersimpan. |
| **Web Push Subscription** | `save_subscription(user_id, subscription)` | Menyimpan objek endpoint/kunci Web Push perangkat user ke `data/subscriptions.json`. |
| | `get_subscription(user_id)` / `get_all_subscriptions()` | Mengambil data langganan notifikasi untuk satu user atau semua user. |
| | `remove_subscription(user_id)` | Menghapus langganan yang sudah kedaluwarsa (`410 Gone` / `404`) atau saat user menonaktifkan notifikasi. |
| **Cache & Deteksi Perubahan** | `hash_data(data)` | Menghasilkan sidik jari **SHA-256** dari objek JSON yang sudah diurutkan key-nya (`sort_keys=True`) untuk mendeteksi perubahan nilai/tugas secara akurat. |
| | `get_cached_hash(user_id, key)` / `set_cached_hash(...)` | Membaca dan menyimpan nilai hash terakhir di `data/cache.json` dengan kunci format `{user_id}:{key}`. |
| **Status Tugas Selesai** | `get_done_events(user_id)` | Mengambil dictionary daftar `eventId` yang ditandai selesai oleh user dari `data/done_events.json`. |
| | `save_done_event(user_id, event_id, is_done)` | Menambahkan (`True`) atau menghapus (`False`) status selesai sebuah event secara persisten. |
| **Helper Waktu** | `_now_ms()` | Mengembalikan timestamp Unix saat ini dalam satuan milidetik. |

---

### 5. Daftar Router & Endpoint FastAPI (`routers/`)

Dokumentasi interaktif seluruh endpoint ini dapat dicoba langsung di **`http://localhost:8000/docs`** (Swagger UI).

#### A. Autentikasi & Pengguna
* **`POST /py/auth`** (`routers/auth.py`)
  - **Body**: `{ "username": "...", "password": "..." }`
  - **Fungsi**: Memvalidasi input, mengambil token dari SCELE, mengambil informasi profil, menyimpan token secara aman hanya di sisi server (`save_user`), dan mengembalikan profil user tanpa mengekspos token ke klien. Menerjemahkan error jaringan/timeout menjadi pesan berbahasa Indonesia yang jelas.
* **`GET /py/user?userId={id}`** (`routers/user.py`)
  - **Fungsi**: Memverifikasi sesi user dari storage dan mengambil profil terbaru langsung dari SCELE (termasuk URL foto profil terbaru).

#### B. Mata Kuliah, Materi, & Nilai
* **`GET /py/grades?userId={id}`** (`routers/grades.py`)
  - **Fungsi**: Mengambil daftar mata kuliah (`get_courses`) dan nilai (`get_grades`) secara **paralel** menggunakan `asyncio.gather()` agar respon lebih cepat. Menggabungkan nilai ke masing-masing mata kuliah dan menyaring mata kuliah yang disembunyikan (`visible == 0`).
* **`GET /py/courses/{courseId}/contents?userId={id}`** (`routers/courses.py`)
  - **Fungsi**: Mengambil struktur section dan modul mata kuliah. Menyaring section kosong serta label tanpa deskripsi, dan mengekstrak daftar file lampiran (`filename`, `fileurl`, `filesize`), tanggal penting, serta status *completion*.
* **`POST /py/completion`** (`routers/completion.py`)
  - **Body**: `{ "userId": "...", "cmid": 12345, "completed": true }`
  - **Fungsi**: Memperbarui status centang selesai (*activity completion*) untuk suatu modul/aktivitas langsung di SCELE.

#### C. Deadline & Kalender
* **`GET /py/events?userId={id}`** (`routers/events.py`)
  - **Fungsi**: Mengambil *upcoming events* dari SCELE dan status tugas selesai (`get_done_events`) secara paralel (`_gather_events_data`). Untuk setiap tugas, backend menghitung:
    - **Tingkat Urgensi (`urgency`)**:
      - `overdue` — deadline sudah lewat (`time_until < 0`)
      - `critical` — sisa waktu kurang dari 24 jam
      - `warning` — sisa waktu kurang dari 3 hari
      - `normal` — sisa waktu 3 hari atau lebih
    - **Teks Sisa Waktu (`timeLeftText`)**: format otomatis (`"Sudah lewat"`, `"X menit lagi"`, `"X jam lagi"`, atau `"X hari lagi"`).
    - Mengurutkan event dari deadline terdekat (`timestart` ascending).
* **`GET /py/calendar?userId={id}&year={YYYY}&month={M}`** (`routers/calendar.py`)
  - **Fungsi**: Mengambil tampilan kalender bulanan SCELE, meratakan (*flatten*) struktur bersarang `weeks -> days -> events` menjadi satu list event datar lengkap dengan atribut urgensi untuk ditampilkan di widget kalender.
  - **Validasi**: `year` dibatasi 2000–2100 dan `month` 1–12. Input di luar itu langsung dijawab `400` beserta pesan Bahasa Indonesia, tanpa meneruskan request ke SCELE.

#### D. Ekspor Kalender, Ringkasan, & Diagnostik
* **`GET /py/events/ics?userId={id}&days=30&refresh=false`** (`routers/events.py`)
  - **Fungsi**: Mengirim daftar deadline sebagai berkas **iCalendar (.ics)** dengan `Content-Disposition: attachment`, sehingga bisa langsung diimpor ke Google Calendar, Apple Calendar, atau Outlook.
  - **Parameter**: `days` (1–365, bawaan 30) membatasi rentang hari ke depan; `hanya_belum_selesai` (bawaan `true`) menyertakan/menyembunyikan tugas yang sudah dicentang.
  - **Detail format**: mengikuti RFC 5545 — pemisah baris `CRLF`, karakter khusus (`; , \` dan baris baru) di-escape, serta pelipatan baris maksimal 75 byte yang aman untuk teks non-ASCII.
* **`GET /py/summary?userId={id}&days=7`** (`routers/summary.py`)
  - **Fungsi**: Ringkasan beban tugas: jumlah per tingkat urgensi, jumlah per mata kuliah, tenggat terdekat, dan sebaran tugas harian selama `days` hari.
  - **Catatan**: dihitung dari fungsi yang sama dengan `/py/events` (`ambil_semua_event`), jadi angkanya tidak mungkin berbeda dengan daftar tugas.
* **`GET /py/cache`** (`main.py`)
  - **Fungsi**: Diagnostik cache Moodle — TTL aktif, jumlah entri, serta hit/miss. Berguna saat demo untuk membuktikan cache bekerja.
* **`?refresh=1`** pada `/py/events`, `/py/grades`, `/py/calendar`, `/py/courses/...`, dan `/py/user` memaksa pengambilan data terbaru dari SCELE (melewati cache).

#### E. Storage API Proxy (`routers/storage_api.py`)
Dipakai oleh frontend Next.js (`lib/storage.js`) saat berjalan dalam mode lokal (`STORAGE_MODE=python`), tersedia di prefix `/storage` dan `/py/storage`:
* `POST /storage/users`, `GET /storage/users`, `GET /storage/users/{user_id}`
* `POST /storage/subscriptions`, `GET /storage/subscriptions`, `GET /storage/subscriptions/{user_id}`, `DELETE /storage/subscriptions/{user_id}`
* `POST /storage/cache`, `GET /storage/cache/{cache_key}`
* `POST /storage/done-events`, `GET /storage/done-events/{user_id}`

---

### 6. Utilitas Tambahan (`services/deadline.py`, `cache.py`, `ics.py`, `summary.py`)

Modul-modul kecil yang dipakai bersama oleh banyak endpoint:

* **`services/deadline.py`** — satu sumber kebenaran untuk perhitungan waktu.
  - `hitung_sisa_detik(timestart, sekarang)` → sisa detik (atau `None` jika event tidak punya jam mulai).
  - `klasifikasi_urgensi(sisa_detik)` → `overdue` / `critical` (<24 jam) / `warning` (<3 hari) / `normal`.
  - `format_sisa_waktu(sisa_detik)` → teks siap tampil ("Sudah lewat", "45 menit lagi", "7 jam lagi", "2 hari lagi").
  - `ringkas_deadline(timestart, sekarang)` → gabungan semuanya dalam satu dictionary (`secondsLeft`, `hoursLeft`, `daysLeft`, `urgency`, `timeLeftText`).
  - Dipakai oleh `routers/events.py`, `routers/calendar.py`, dan `cli.py`, sehingga label urgensi di web, kalender, dan terminal selalu identik.

* **`services/cache.py`** — kelas `TTLCache`.
  - Menyimpan hasil panggilan Moodle selama `MOODLE_CACHE_TTL` detik (bawaan 30) dengan batas 256 entri.
  - Menyediakan statistik `hit` / `miss` / `hitRate` yang bisa dilihat di `GET /py/cache`.
  - Waktu bisa diinjeksi (`jam_sekarang`) sehingga tes kedaluwarsa tidak perlu menunggu sungguhan.

* **`services/ics.py`** — `buat_ics(events, ...)`.
  - Menyusun berkas iCalendar sesuai RFC 5545: `CRLF`, escape `; , \` dan newline, pelipatan baris maksimal 75 byte per karakter (aman untuk emoji/aksen), serta `DTSTART`/`DTEND` dalam UTC.

* **`services/summary.py`** — `ringkas_beban(events, sekarang, horizon_hari)`.
  - Menghitung total tugas, yang sudah selesai, sebaran per urgensi, per mata kuliah (dengan tenggat terdekat), tenggat terdekat keseluruhan, dan beban harian.
  - Tugas yang sudah dicentang selesai tidak dihitung sebagai beban.

#### Pertahanan tambahan pada lapisan backend

* **Penulisan atomik** (`services/storage.py`) — data ditulis ke file sementara, di-`fsync`, lalu dipindahkan dengan `os.replace()`. Kalau proses mati di tengah penulisan, `users.json` versi lama tetap utuh (dulu bisa tersisa setengah jadi dan seluruh data dianggap korup).
* **Logging terpusat** (`main.py`) — format `waktu | level | modul | pesan`, level diatur lewat `LOG_LEVEL`. Setiap request dicatat lengkap dengan status dan durasi.
* **Penanganan error global** (`main.py`) — error tak terduga dijawab `500` dengan pesan umum Bahasa Indonesia; stack trace hanya masuk log server agar detail internal tidak bocor ke pengguna.

---

## Penjelasan Detail Fitur & Fungsi Frontend (`scele/`)

Aplikasi web di dalam folder `scele/` dibangun dengan **Next.js 16 (App Router)** dan **React 19** dengan tampilan *mobile-first* yang ringan.

### 1. Halaman & Komponen Utama

* **Halaman Login (`app/page.js`)**: Antarmuka login akun SSO UI dengan validasi error yang informatif dan penyimpanan sesi lokal.
* **Halaman Dashboard (`app/dashboard/page.js`)**:
  - Menampilkan *Hero Header* dengan foto profil mahasiswa, sapaan dinamis, latar Perpustakaan UI (`public/banner.webp`, terkompresi ringan 32.5 KB), serta tombol aksi cepat (Notifikasi, Refresh, Logout).
  - **Auto-Polling Latar Belakang (5 Menit)**: Secara berkala mengecek tugas baru; jika terdeteksi tugas baru yang belum pernah dilihat (`scele_known_event_ids`), aplikasi memutar efek suara (`playNotificationSound`) dan memunculkan notifikasi browser lokal lengkap dengan *deep-link* ke tugas terkait.
  - **Navigasi 4 Tab (`BubbleTabs.js`)**:
    1. **Courses (`CourseCard.js`)**: Daftar mata kuliah aktif dengan kode warna unik dan ringkasan progres/nilai.
    2. **Upcoming Tasks (`EventCard.js`)**: Kartu deadline 2-baris yang rapi dengan lencana urgensi berwarna, tombol ceklis selesai yang tersinkron lintas perangkat, serta tautan langsung ke SCELE.
    3. **Calendar (`CalendarWidget.js`)**: Kalender bulanan interaktif dengan indikator titik event per tanggal dan daftar detail saat tanggal diklik.
    4. **Notes (`NotesWidget.js`)**: Catatan kuliah pribadi yang tersimpan di perangkat.
* **Halaman Detail Mata Kuliah (`app/course/[id]/page.js`)**: Menampilkan daftar *section* materi perkuliahan, unduhan file, rincian komponen nilai (*grade items*), input simulasi/catatan nilai manual, dan *toggle* status penyelesaian modul.
* **Asisten AI SCELE (`AIChatWidget.js`)**: Widget obrolan interaktif berbasis **Google Gemini** yang memiliki konteks penuh atas mata kuliah, nilai, dan deadline milik pengguna secara *real-time* (streaming).
* **PWA & Service Worker (`ServiceWorkerRegister.js`, `public/manifest.json`, `public/sw.js`)**:
  - Memungkinkan instalasi sebagai aplikasi native di Android maupun iOS Safari (*Add to Home Screen*).
  - Menangani penerimaan *Web Push Notification* di latar belakang dan *deep-linking* saat notifikasi diklik.

### 2. Modul Utilitas (`scele/lib/`)

* **`lib/storage.js`**: Mendukung **dual-mode storage** otomatis:
  - Mode `redis` (Upstash Redis) untuk deployment *serverless* di Vercel.
  - Mode `python` (memanggil endpoint `/storage/*` milik FastAPI lokal) sekaligus berfungsi sebagai *graceful fallback* otomatis ketika Redis tidak dikonfigurasi di lokal.
* **`lib/push.js`**: Pengirim *Web Push Notification* berbasis protokol **VAPID** (`web-push`). Menggunakan inisialisasi *lazy* (`ensureVapidConfigured`) dan sanitasi kunci otomatis agar proses *build* tidak gagal jika VAPID belum diisi. Menyediakan fungsi `sendNotification()`, `notifyGradeChange()`, dan `notifyUpcomingDeadline()`.
* **`lib/moodle.js`**: Klien Moodle REST API versi JavaScript (untuk Next.js API Routes saat berjalan mandiri di Vercel).
* **`lib/sound.js`**: Generator efek suara notifikasi ringan berbasis Web Audio API.

### 3. Next.js API Routes & Fitur Lanjutan

* **`POST /api/ai/chat`**: Menggunakan Vercel AI SDK (`@ai-sdk/google`) untuk melakukan *streaming* jawaban dari Google Gemini. Konteks data SCELE pengguna di-cache selama 5 menit dengan pengaman *timeout race* 3.5 detik agar respons AI tidak pernah macet meski server SCELE melambat.
* **`GET /api/poll`**: Endpoint cron job terjadwal (`vercel.json` / layanan cron eksternal) yang dilindungi `CRON_SECRET`. Membandingkan hash **SHA-256** data nilai per mata kuliah dan daftar event milik seluruh pengguna terdaftar; jika ada nilai baru atau deadline baru, sistem otomatis mengirim *Web Push Notification* ke perangkat pengguna.
* **`POST /api/subscribe` & `POST /api/test-push`**: Mengelola langganan push notification perangkat dan mengirim notifikasi uji coba.
* **Proxy Rewrite (`next.config.mjs`)**: Meneruskan request `/py/:path*` dan `/storage/:path*` ke backend Python (`http://localhost:8000`).

---

## Konfigurasi Environment Variables

### 1. Backend Python (`ddp1-lab-git/.env`)
Salin `.env.example` menjadi `.env`:
```env
SCELE_BASE_URL=https://scele.cs.ui.ac.id
PORT=8000
HOST=0.0.0.0

# Opsional
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001
MOODLE_CACHE_TTL=30   # detik; 0 = cache dimatikan
LOG_LEVEL=INFO        # DEBUG | INFO | WARNING | ERROR
```

### 2. Frontend Next.js (`ddp1-lab-git/scele/.env.local`)
Salin `scele/.env.example` menjadi `scele/.env.local`:
```env
SCELE_BASE_URL=https://scele.cs.ui.ac.id

# Mode penyimpanan lokal menggunakan Python FastAPI:
STORAGE_MODE=python
PYTHON_BACKEND_URL=http://localhost:8000

# Opsional — Upstash Redis (untuk produksi di Vercel):
# UPSTASH_REDIS_REST_URL=
# UPSTASH_REDIS_REST_TOKEN=

# Opsional — Web Push VAPID (generate: npx web-push generate-vapid-keys)
VAPID_PUBLIC_KEY=
VAPID_PRIVATE_KEY=
VAPID_EMAIL=mailto:emailkamu@ui.ac.id

# Opsional — Secret untuk endpoint /api/poll
CRON_SECRET=random-string-rahasia

# Opsional — Google Gemini AI (untuk fitur AI Chat)
GOOGLE_GENERATIVE_AI_API_KEY=
```

---

## Pengujian Otomatis (`tests/`)

Seluruh tes memakai **`unittest` bawaan Python**. Tidak ada paket tambahan yang perlu dipasang, jadi siapa pun yang sudah bisa menjalankan `python main.py` juga bisa menjalankan tesnya.

```bash
# dari root repositori
python -m unittest discover -s tests -t . -v
```

Prinsip yang dipakai:

* **Tanpa jaringan.** Semua panggilan ke SCELE dan penyimpanan diganti tiruan (`unittest.mock`), sehingga tes tetap jalan walau offline atau SCELE sedang down.
* **Tidak menyentuh data asli.** Tes storage memakai folder sementara (`tempfile`) sendiri-sendiri.
* **Tidak bergantung jam mesin.** Perhitungan waktu memakai parameter `sekarang` yang dioper eksplisit, bukan `time.time()` di dalam fungsi.

| Berkas | Yang dijaga |
| :--- | :--- |
| `test_app.py` | Aplikasi bisa start, endpoint dasar benar, parameter wajib divalidasi |
| `test_deadline.py` | Batas waktu: tepat 0 detik, 1 jam, 1 hari, 3 hari, sisa negatif |
| `test_events.py` | Label urgensi, teks sisa waktu, urutan deadline, status selesai |
| `test_calendar.py` | Tahun/bulan tidak valid ditolak sebelum memanggil SCELE, perataan event bulanan |
| `test_ics.py` | Struktur `.ics`, escape karakter khusus, pelipatan baris 75 byte |
| `test_summary.py` | Hitungan per urgensi/mata kuliah/hari, tenggat terdekat |
| `test_cache.py` | Kedaluwarsa TTL, batas entri, statistik hit/miss |
| `test_moodle_cache.py` | Cache benar-benar menghemat request, token tidak bocor, error tidak di-cache |
| `test_storage.py` | Simpan/ambil user, hash SHA-256, done-event, logout |
| `test_storage_atomic.py` | File lama utuh jika penulisan gagal, tidak ada sisa file `.tmp` |
| `test_error_handling.py` | Error 500 memakai pesan umum; detail internal hanya di log |
| `test_cli.py` | Pencarian mata kuliah, filter deadline, peta nilai |
| `test_cors.py` | Parsing `CORS_ORIGINS`, header izin, preflight `OPTIONS` |

---

## Cara Instalasi & Menjalankan

### Prasyarat
* **Python 3.10+** (disarankan Python 3.13)
* **Node.js 18+** dan **npm**

### 1. Instalasi Dependensi
```bash
# 1. Install dependensi Python (dari root folder ddp1-lab-git)
pip install -r requirements.txt

# 2. Install dependensi Frontend Next.js
cd scele
npm install
cd ..
```

### 2. Menjalankan Secara Otomatis (Windows)
Cukup klik dua kali file **`start-dev.bat`** di folder root `ddp1-lab-git`. Skrip ini akan otomatis membuka dua terminal terpisah:
* **Python FastAPI Backend**: `http://localhost:8000` (Swagger Docs: `http://localhost:8000/docs`)
* **Next.js Web Frontend**: `http://localhost:3000`

### 3. Menjalankan Secara Manual

**Terminal 1 — Jalankan Backend Python:**
```bash
python run.py
```

**Terminal 2 — Jalankan Frontend Next.js:**
```bash
cd scele
npm run dev
```

**Atau Jalankan Mode Terminal Interaktif (Python CLI):**
```bash
python cli.py
```

---

## Deployment ke Vercel

Frontend `scele/` dapat langsung di-deploy ke **Vercel**:
1. Hubungkan repositori GitHub ke Vercel dan atur **Root Directory** ke `scele`.
2. Hubungkan integrasi **Upstash for Redis** (untuk penyimpanan produksi lintas serverless function).
3. Tambahkan Environment Variables di Vercel (`VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_EMAIL`, `CRON_SECRET`, dan `GOOGLE_GENERATIVE_AI_API_KEY`).
4. Klik **Deploy**. Setelah aktif, pengguna iPhone dapat membuka URL di **Safari → Share → Add to Home Screen** untuk menggunakan aplikasi dalam mode PWA penuh.
