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
  const fokus = [...bertanggal]
    .sort((a, b) => a.waktu - b.waktu)
    .slice(0, 3)
    .map((item) => item.event);

  const bebanHarian = Array.from({ length: JUMLAH_HARI }, (_, index) => {
    const tanggal = tambahHari(mulaiHariIni, index);
    const batasBesok = tambahHari(tanggal, 1);

    return {
      tanggal,
      jumlah: bertanggal.filter(
        (item) => item.waktu >= tanggal.getTime() &&
                  item.waktu < batasBesok.getTime()
      ).length,
    };
  });

  return {
    totalBelumSelesai: aktif.length,
    terlambat: bertanggal.filter(
      (item) => item.waktu < waktuSekarang.getTime()
    ).length,
    hariIni: bertanggal.filter(
      (item) => item.waktu >= mulaiHariIni.getTime() &&
                item.waktu < mulaiBesok.getTime()
    ).length,
    tujuhHari: bertanggal.filter(
      (item) => item.waktu >= mulaiHariIni.getTime() &&
                item.waktu < akhirRentang.getTime()
    ).length,
    fokus,
    bebanHarian,
  };
}
