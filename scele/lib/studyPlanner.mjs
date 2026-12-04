const ESTIMASI_DEFAULT = 60;

function awalHari(tanggal) {
  const hasil = new Date(tanggal);
  hasil.setHours(0, 0, 0, 0);
  return hasil;
}

function tambahHari(tanggal, jumlah) {
  const hasil = new Date(tanggal);
  hasil.setDate(hasil.getDate() + jumlah);
  return hasil;
}

function timestampEvent(event) {
  const timestamp = Number(event?.timestart);
  return Number.isFinite(timestamp) && timestamp > 0
    ? timestamp * 1000
    : null;
}

export function buatRencanaBelajar(
  events,
  {
    sekarang = new Date(),
    jumlahHari = 7,
    menitPerHari = 60,
    maksimalSesi = 90,
  } = {}
) {
  const waktuSekarang = new Date(sekarang);
  const mulaiHariIni = awalHari(waktuSekarang);
  const totalHari = Math.min(
    14,
    Math.max(1, Math.floor(Number(jumlahHari) || 7))
  );
  const kapasitas = Math.max(0, Math.floor(Number(menitPerHari) || 0));
  const batasSesi = Math.max(15, Math.floor(Number(maksimalSesi) || 90));

  const hari = Array.from({ length: totalHari }, (_, index) => ({
    tanggal: tambahHari(mulaiHariIni, index),
    menitTersedia: kapasitas,
    sisaMenit: kapasitas,
    sesi: [],
  }));

  // Buat salinan tugas agar proses pengurutan dan pengurangan estimasi tidak
  // mengubah objek event yang dipakai komponen lain.
  const tugas = (Array.isArray(events) ? events : [])
    .filter((event) => !event?.isDone)
    .map((event) => {
      const estimasi = Math.floor(Number(event.estimasiMenit));
      return {
        event,
        deadline: timestampEvent(event),
        sisaMenit: Number.isFinite(estimasi) && estimasi > 0
          ? estimasi
          : ESTIMASI_DEFAULT,
      };
    })
    .filter((item) => item.deadline !== null)
    .sort((a, b) => a.deadline - b.deadline);

  const tidakTerjadwal = [];

  for (const item of tugas) {
    const terlambat = item.deadline < waktuSekarang.getTime();

    // Tugas terlambat hanya boleh ditempatkan hari ini. Tugas lain boleh
    // ditempatkan paling lambat pada tanggal deadline-nya.
    const batasTanggal = terlambat
      ? mulaiHariIni
      : awalHari(new Date(item.deadline));

    for (const jadwal of hari) {
      if (item.sisaMenit <= 0) break;
      if (jadwal.sisaMenit <= 0) continue;
      if (jadwal.tanggal.getTime() > batasTanggal.getTime()) continue;

      const menit = Math.min(
        item.sisaMenit,
        jadwal.sisaMenit,
        batasSesi
      );
      if (menit <= 0) continue;

      jadwal.sesi.push({
        id: item.event.id,
        name: item.event.name,
        courseName: item.event.courseName || 'SCELE',
        deadline: item.event.timestart,
        timeLeftText: item.event.timeLeftText,
        terlambat,
        menit,
      });
      jadwal.sisaMenit -= menit;
      item.sisaMenit -= menit;
    }

    if (item.sisaMenit > 0) {
      tidakTerjadwal.push({
        event: item.event,
        sisaMenit: item.sisaMenit,
      });
    }
  }

  return {
    hari,
    tidakTerjadwal,
    totalMenit: hari.reduce(
      (total, jadwal) => total +
        jadwal.sesi.reduce((subtotal, sesi) => subtotal + sesi.menit, 0),
      0
    ),
  };
}
