const JUMLAH_HARI = 7;

// Gunakan awal hari kalender lokal, bukan sekadar "24 jam terakhir",
// supaya arti "hari ini" sama dengan tanggal yang dilihat pengguna.
function awalHari(tanggal) {
  const hasil = new Date(tanggal);
  hasil.setHours(0, 0, 0, 0);
  return hasil;
}

// setDate lebih aman daripada menambahkan 86.400 detik karena bisa
// menangani perubahan panjang hari pada zona waktu tertentu.
function tambahHari(tanggal, jumlah) {
  const hasil = new Date(tanggal);
  hasil.setDate(hasil.getDate() + jumlah);
  return hasil;
}

function waktuEvent(event) {
  const timestamp = Number(event?.timestart);
  return Number.isFinite(timestamp) && timestamp > 0
    ? timestamp * 1000
    : null;
}

export function ringkasFokus(events, sekarang = new Date()) {
  const daftar = Array.isArray(events) ? events : [];
  const aktif = daftar.filter((event) => !event?.isDone);
  const waktuSekarang = new Date(sekarang);

  // Pasangkan event dengan waktunya sekali saja agar pengurutan dan
  // perhitungan berikutnya tidak berulang kali mengonversi timestamp.
  const bertanggal = aktif
    .map((event) => ({ event, waktu: waktuEvent(event) }))
    .filter((item) => item.waktu !== null);

  const mulaiHariIni = awalHari(waktuSekarang);
  const mulaiBesok = tambahHari(mulaiHariIni, 1);
  const akhirRentang = tambahHari(mulaiHariIni, JUMLAH_HARI);

  // Sorting dilakukan pada array hasil map, jadi urutan props asli tidak
  // berubah. Deadline yang sudah lewat tetap tampil paling atas.
  const terurut = [...bertanggal].sort((a, b) => a.waktu - b.waktu);
  const fokus = terurut.slice(0, 3).map((item) => item.event);

  const daftarTerlambat = terurut
    .filter((item) => item.waktu < waktuSekarang.getTime())
    .map((item) => item.event);

  const daftarHariIni = terurut
    .filter(
      (item) => item.waktu >= mulaiHariIni.getTime() &&
                item.waktu < mulaiBesok.getTime()
    )
    .map((item) => item.event);

  const daftarTujuhHari = terurut
    .filter(
      (item) => item.waktu >= mulaiHariIni.getTime() &&
                item.waktu < akhirRentang.getTime()
    )
    .map((item) => item.event);

  const bebanHarian = Array.from({ length: JUMLAH_HARI }, (_, index) => {
    const tanggal = tambahHari(mulaiHariIni, index);
    const batasBesok = tambahHari(tanggal, 1);
    const eventsHari = terurut
      .filter(
        (item) => item.waktu >= tanggal.getTime() &&
                  item.waktu < batasBesok.getTime()
      )
      .map((item) => item.event);

    return {
      tanggal,
      jumlah: eventsHari.length,
      events: eventsHari,
    };
  });

  return {
    totalBelumSelesai: aktif.length,
    terlambat: daftarTerlambat.length,
    hariIni: daftarHariIni.length,
    tujuhHari: daftarTujuhHari.length,
    fokus,
    daftarHariIni,
    daftarTujuhHari,
    daftarTerlambat,
    bebanHarian,
  };
}

/**
 * Bersihkan prefix/suffix tahun ajaran dan kode kelas pada nama mata kuliah.
 */
export function bersihkanNamaMatkul(nama) {
  if (!nama || typeof nama !== 'string') return 'SCELE';
  return (
    nama
      .replace(/^\[Reg\]\s*/i, '')
      .replace(/^\d{4}[-/]\d{4}\s*(Gasal|Genap)?\s*/i, '')
      .replace(/\s*(Gasal|Genap)\s*\d{4}[-/]\d{4}.*/i, '')
      .replace(/\s*\([A-H,\s]+\)/i, '')
      .trim() || nama || 'SCELE'
  );
}

/**
 * Bangun tautan langsung ke aktivitas atau halaman mata kuliah di SCELE.
 */
export function buatUrlScele(event) {
  if (!event || typeof event !== 'object') return null;
  if (event.url) return event.url;
  if (event.action?.url) return event.action.url;

  const base = 'https://scele.cs.ui.ac.id';
  if (event.modulename === 'assign' && event.instance) {
    return `${base}/mod/assign/view.php?id=${event.instance}`;
  }
  if (event.modulename === 'quiz' && event.instance) {
    return `${base}/mod/quiz/view.php?id=${event.instance}`;
  }
  if (event.courseId) {
    return `${base}/course/view.php?id=${event.courseId}`;
  }
  return null;
}
