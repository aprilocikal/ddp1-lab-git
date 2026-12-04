"""
CLI Interactive Tool untuk SCELE Notif (DDP1)
Bisa digunakan langsung dari terminal untuk cek mata kuliah, nilai, dan deadline!
Usage: python cli.py
"""
import asyncio
import getpass
import sys
from services import moodle, storage
from services.deadline import ringkas_deadline

# Jumlah hari bawaan untuk menu "deadline N hari ke depan"
HARI_BAWAAN = 7


# ─────────────────────────────────────────────────────────────────────────────
# Fungsi bantu murni (tanpa input/output) — dipakai menu sekaligus dites
# ─────────────────────────────────────────────────────────────────────────────

def cari_matkul(courses: list | None, kata_kunci: str) -> list:
    """
    Saring daftar mata kuliah berdasarkan kata kunci.

    Pencocokan dilakukan pada nama panjang maupun nama pendek, tanpa peduli
    huruf besar/kecil, sehingga "ddp" tetap menemukan "Dasar-Dasar Pemrograman 1".
    Mata kuliah tersembunyi (visible == 0) selalu dibuang.
    """
    kunci = (kata_kunci or "").strip().lower()

    hasil = []
    for course in courses or []:
        if course.get("visible") == 0:
            continue

        teks = f"{course.get('fullname', '')} {course.get('shortname', '')}".lower()
        if not kunci or kunci in teks:
            hasil.append(course)

    return hasil


def filter_deadline(events: list | None, hari: int, sekarang: int) -> list:
    """
    Ambil tugas yang tenggatnya jatuh dalam `hari` hari ke depan.

    Tugas yang sudah lewat tidak ikut (tidak bisa dikerjakan lagi), dan
    hasilnya diurutkan dari tenggat paling dekat.
    """
    batas_akhir = sekarang + hari * 86_400

    terpilih = [
        event
        for event in events or []
        if event.get("timestart") and sekarang <= event["timestart"] <= batas_akhir
    ]
    terpilih.sort(key=lambda e: e["timestart"])
    return terpilih


def peta_nilai(grades_data) -> dict:
    """
    Ubah respons gradereport_overview menjadi {courseid: nilai}.

    Nilai kosong ditampilkan sebagai "-" supaya tabel tetap rapi.
    """
    peta = {}
    if isinstance(grades_data, dict):
        for grade in grades_data.get("grades") or []:
            peta[grade.get("courseid")] = grade.get("grade") or "-"
    return peta


def format_sisa_waktu(timestart, sekarang: int) -> str:
    """Teks sisa waktu + label urgensi untuk ditampilkan di terminal."""
    jadwal = ringkas_deadline(timestart, sekarang)
    return f"{jadwal['timeLeftText']} ({jadwal['urgency']})"


# ─────────────────────────────────────────────────────────────────────────────
# Menu interaktif
# ─────────────────────────────────────────────────────────────────────────────

async def menu_login():
    print("\n--- LOGIN SCELE (SSO UI) ---")
    username = input("Username SSO: ").strip()
    password = getpass.getpass("Password SSO: ").strip()

    if not username or not password:
        print("❌ Username dan password tidak boleh kosong!")
        return None

    print("Sedang menghubungi server SCELE...")
    try:
        token = await moodle.get_token(username, password)
        info = await moodle.get_site_info(token)
        user_id = str(info["userid"])
        user_data = {
            "userId": user_id,
            "username": info["username"],
            "fullname": info["fullname"],
            "siteUrl": info.get("siteurl", "https://scele.cs.ui.ac.id"),
            "token": token,
        }
        await storage.save_user(user_id, user_data)
        print(f"✅ Login berhasil! Selamat datang, {info['fullname']} ({info['username']})")
        return user_data
    except Exception as e:
        print(f"❌ Login gagal: {e}")
        return None


async def menu_courses(user):
    print(f"\n--- DAFTAR MATA KULIAH ({user['fullname']}) ---")
    try:
        semua_courses = await moodle.get_courses(user["token"], user["userId"])

        # Saring mata kuliah tersembunyi sejak awal agar jumlah total dan
        # nomor urut benar-benar sesuai dengan daftar yang tampil di terminal.
        courses = [c for c in semua_courses if c.get("visible") != 0]

        grades_data = await moodle.get_grades(user["token"], user["userId"])
        grade_map = peta_nilai(grades_data)

        print(f"Total: {len(courses)} mata kuliah ditemukan\n")
        for idx, c in enumerate(courses, start=1):
            grade = grade_map.get(c["id"], "Belum ada nilai")
            progress = c.get("progress")
            prog_str = f"{progress}%" if progress is not None else "-"
            print(f"{idx}. {c.get('fullname')} [{c.get('shortname')}]")
            print(f"   ID: {c.get('id')} | Nilai: {grade} | Progress: {prog_str}")
    except Exception as e:
        print(f"❌ Gagal mengambil data courses: {e}")


async def menu_cari_matkul(user):
    """Pencarian mata kuliah berdasarkan kata kunci."""
    kata_kunci = input("\nKata kunci mata kuliah (kosongkan untuk semua): ").strip()

    print("Mengambil data mata kuliah...")
    try:
        courses = await moodle.get_courses(user["token"], user["userId"])
        hasil = cari_matkul(courses, kata_kunci)

        if not hasil:
            print(f"🔍 Tidak ada mata kuliah yang cocok dengan '{kata_kunci}'.")
            return

        print(f"\nDitemukan {len(hasil)} mata kuliah:\n")
        for idx, c in enumerate(hasil, start=1):
            print(f"{idx}. {c.get('fullname')} [{c.get('shortname')}]")
            print(f"   ID: {c.get('id')}")
    except Exception as e:
        print(f"❌ Gagal mencari mata kuliah: {e}")


async def menu_events(user):
    print(f"\n--- DEADLINE & TUGAS MENDATANG ---")
    try:
        events_data = await moodle.get_upcoming_events(user["token"])
        events = events_data.get("events", [])
        if not events:
            print("🎉 Tidak ada deadline atau tugas mendatang!")
            return

        print(f"Ditemukan {len(events)} event/tugas:\n")
        import time
        now = int(time.time())
        for idx, e in enumerate(events, start=1):
            # Sisa waktu & label urgensi memakai modul yang sama dengan
            # endpoint /py/events, jadi tampilan CLI dan web tidak pernah beda.
            print(f"{idx}. {e.get('name')}")
            print(f"   Mata Kuliah: {e.get('course', {}).get('fullname', 'SCELE')}")
            print(f"   Sisa Waktu : {format_sisa_waktu(e.get('timestart'), now)}")
            print(f"   Tipe Modul : {e.get('modulename', '-')}")
    except Exception as e:
        print(f"❌ Gagal mengambil data events: {e}")


async def menu_deadline_hari(user):
    """Tampilkan hanya tugas yang jatuh tempo dalam N hari ke depan."""
    import time

    jawaban = input(f"\nTampilkan deadline berapa hari ke depan? [{HARI_BAWAAN}]: ").strip()
    try:
        hari = int(jawaban) if jawaban else HARI_BAWAAN
    except ValueError:
        print(
            f"⚠️  Masukan harus berupa angka. Memakai nilai bawaan {HARI_BAWAAN} hari."
        )
        hari = HARI_BAWAAN

    if hari < 1:
        print("⚠️  Jumlah hari minimal 1. Memakai nilai bawaan 7 hari.")
        hari = HARI_BAWAAN

    try:
        events_data = await moodle.get_upcoming_events(user["token"])
        sekarang = int(time.time())
        terpilih = filter_deadline(events_data.get("events", []), hari, sekarang)

        if not terpilih:
            print(f"\n🎉 Tidak ada tugas dalam {hari} hari ke depan.")
            return

        print(f"\n--- {len(terpilih)} TUGAS DALAM {hari} HARI KE DEPAN ---\n")
        for idx, e in enumerate(terpilih, start=1):
            print(f"{idx}. {e.get('name')}")
            print(f"   Mata Kuliah: {e.get('course', {}).get('fullname', 'SCELE')}")
            print(f"   Sisa Waktu : {format_sisa_waktu(e.get('timestart'), sekarang)}")
    except Exception as e:
        print(f"❌ Gagal mengambil data deadline: {e}")


async def menu_ekspor_ics(user):
    """Simpan deadline dalam rentang N hari sebagai berkas iCalendar."""
    import time
    from pathlib import Path

    from services.ics import buat_ics

    jawaban = input("\nEkspor deadline berapa hari ke depan? [30]: ").strip()
    try:
        hari = int(jawaban) if jawaban else 30
    except ValueError:
        print("⚠️  Masukan harus berupa angka.")
        return

    if not 1 <= hari <= 365:
        print("⚠️  Jumlah hari harus antara 1 sampai 365.")
        return

    try:
        events_data = await moodle.get_upcoming_events(user["token"])
        sekarang = int(time.time())
        terpilih = filter_deadline(
            events_data.get("events", []), hari, sekarang
        )

        if not terpilih:
            print(f"\n🎉 Tidak ada deadline dalam {hari} hari ke depan.")
            return

        # buat_ics membaca courseName, sedangkan respons Moodle memakai
        # objek course. Salin event sambil menambahkan nama mata kuliahnya.
        events = [
            {
                **event,
                "courseName": (event.get("course") or {}).get(
                    "fullname", "SCELE"
                ),
            }
            for event in terpilih
        ]

        isi = buat_ics(
            events, nama_kalender="Deadline SCELE Notif", sekarang=sekarang
        )
        nama_file = Path.cwd() / time.strftime(
            "scele-deadline-%Y%m%d-%H%M%S.ics", time.localtime(sekarang)
        )

        # write_bytes menjaga pemisah baris CRLF sesuai standar iCalendar,
        # termasuk saat program dijalankan di Windows.
        nama_file.write_bytes(isi.encode("utf-8"))
        print(f"\n✅ {len(events)} deadline berhasil diekspor ke:\n{nama_file}")
    except Exception as e:
        print(f"❌ Gagal mengekspor deadline: {e}")


async def menu_logout(user):
    """
    Hapus sesi yang tersimpan di perangkat ini.

    Token di data/users.json ikut terhapus, jadi ini benar-benar keluar dari
    akun — bukan sekadar berpindah tampilan.
    """
    nama = user.get("fullname") or user.get("username") or "pengguna ini"
    jawaban = input(f"\nYakin ingin menghapus sesi {nama}? (y/N): ").strip().lower()

    if jawaban != "y":
        print("Dibatalkan.")
        return user

    await storage.hapus_user(user["userId"])
    print("✅ Sesi dihapus. Token di perangkat ini sudah tidak berlaku.")
    return None


async def main():
    print("=" * 55)
    print("   🎓 SCELE NOTIF - CLI HELPER (DDP 1 FASILKOM UI)   ")
    print("=" * 55)

    # Cek user tersimpan
    users = await storage.get_all_users()
    active_user = None

    if users:
        first_id = list(users.keys())[0]
        active_user = users[first_id]
        print(f"ℹ️  Sesi tersimpan: {active_user.get('fullname')} ({active_user.get('username')})")

    while True:
        print("\nMenu Pilihan:")
        print("1. Login / Ganti Akun SSO UI")
        print("2. Lihat Daftar Mata Kuliah & Nilai")
        print("3. Lihat Deadline & Upcoming Tasks")
        print("4. Cari Mata Kuliah")
        print("5. Deadline N Hari ke Depan")
        print("6. Hapus Sesi (Logout)")
        print("7. Jalankan FastAPI Server (Port 8000)")
        print("8. Ekspor Deadline ke Kalender (.ics)")
        print("9. Keluar")

        choice = input("\nPilih menu (1-9): ").strip()

        if choice == "1":
            new_user = await menu_login()
            if new_user:
                active_user = new_user
        elif choice == "2":
            if not active_user:
                print("⚠️  Silakan login terlebih dahulu (Pilihan 1)")
            else:
                await menu_courses(active_user)
        elif choice == "3":
            if not active_user:
                print("⚠️  Silakan login terlebih dahulu (Pilihan 1)")
            else:
                await menu_events(active_user)
        elif choice == "4":
            if not active_user:
                print("⚠️  Silakan login terlebih dahulu (Pilihan 1)")
            else:
                await menu_cari_matkul(active_user)
        elif choice == "5":
            if not active_user:
                print("⚠️  Silakan login terlebih dahulu (Pilihan 1)")
            else:
                await menu_deadline_hari(active_user)
        elif choice == "6":
            if not active_user:
                print("ℹ️  Tidak ada sesi yang tersimpan.")
            else:
                active_user = await menu_logout(active_user)
        elif choice == "7":
            print("\n🚀 Menjalankan Uvicorn FastAPI Server di http://localhost:8000 ...")
            print("   Tekan Ctrl+C untuk kembali ke terminal\n")
            import uvicorn
            uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
        elif choice == "8":
            if not active_user:
                print("⚠️  Silakan login terlebih dahulu (Pilihan 1)")
            else:
                await menu_ekspor_ics(active_user)
        elif choice == "9":
            print("\nSampai jumpa! Semangat tugas akhirnya! 👋")
            break
        else:
            print("⚠️  Pilihan tidak valid.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nSelesai.")
        sys.exit(0)
