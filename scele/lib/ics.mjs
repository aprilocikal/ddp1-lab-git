const CRLF = '\r\n';
export const BATAS_BARIS = 75;

const encoder = new TextEncoder();

function panjangByte(teks) {
  return encoder.encode(teks).length;
}

function escapeTeks(teks) {
  // Karakter ini punya arti khusus dalam iCalendar sehingga wajib
  // di-escape agar isi tugas tidak merusak struktur file.
  return String(teks ?? '')
    .replace(/\\/g, '\\\\')
    .replace(/;/g, '\\;')
    .replace(/,/g, '\\,')
    .replace(/\r\n|\n|\r/g, '\\n');
}

function lipatBaris(baris) {
  if (panjangByte(baris) <= BATAS_BARIS) return baris;

  const potongan = [];
  let buffer = '';
  let batas = BATAS_BARIS;

  // Iterasi per karakter, bukan per byte, agar karakter non-ASCII tidak
  // terbelah. Baris lanjutan menyisakan satu byte untuk spasi di awal.
  for (const karakter of baris) {
    if (panjangByte(buffer + karakter) > batas) {
      potongan.push(buffer);
      buffer = karakter;
      batas = BATAS_BARIS - 1;
    } else {
      buffer += karakter;
    }
  }

  potongan.push(buffer);
  return potongan.join(`${CRLF} `);
}

function waktuUtc(epoch) {
  const tanggal = new Date(Number(epoch) * 1000);
  if (!Number.isFinite(tanggal.getTime())) return '';

  return tanggal
    .toISOString()
    .replace(/[-:]/g, '')
    .replace(/\.\d{3}Z$/, 'Z');
}

export function buatIcs(
  events,
  { namaKalender = 'Deadline SCELE Notif', sekarang = new Date() } = {}
) {
  const daftar = Array.isArray(events) ? events : [];
  const stempel = waktuUtc(sekarang.getTime() / 1000);
  const baris = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//SCELE Notif DDP1//ID',
    'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH',
    `X-WR-CALNAME:${escapeTeks(namaKalender)}`,
  ];

  for (const event of daftar) {
    const timestart = Number(event?.timestart);
    if (!Number.isFinite(timestart) || timestart <= 0) continue;

    const id = event.id ?? `${timestart}-${event.name ?? ''}`;
    const nama = event.name || 'Tugas SCELE';
    const ringkasan = event.courseName
      ? `[${event.courseName}] ${nama}`
      : nama;

    baris.push(
      'BEGIN:VEVENT',
      `UID:scele-${escapeTeks(id)}@scele-notif`,
      `DTSTAMP:${stempel}`,
      `DTSTART:${waktuUtc(timestart)}`
    );

    const durasi = Number(event.timeduration || 0);
    if (Number.isFinite(durasi) && durasi > 0) {
      baris.push(`DTEND:${waktuUtc(timestart + durasi)}`);
    }

    baris.push(`SUMMARY:${escapeTeks(ringkasan)}`);

    const deskripsi = event.description ||
      (event.modulename ? `Jenis aktivitas: ${event.modulename}` : '');
    if (deskripsi) {
      baris.push(`DESCRIPTION:${escapeTeks(deskripsi)}`);
    }

    if (event.url) {
      baris.push(`URL:${escapeTeks(event.url)}`);
    }

    baris.push('END:VEVENT');
  }

  baris.push('END:VCALENDAR');

  // RFC 5545 memakai CRLF, bukan LF biasa.
  return baris.map(lipatBaris).join(CRLF) + CRLF;
}

export function pilihEventIcs(
  events,
  { hari = 30, sertakanSelesai = false, sekarang = new Date() } = {}
) {
  const rentang = Number(hari);
  if (!Number.isFinite(rentang) || rentang < 1) return [];

  const awal = Math.floor(sekarang.getTime() / 1000);
  const akhir = awal + rentang * 86_400;

  // Hanya deadline dalam rentang yang diekspor. Tugas selesai dibuang
  // secara default, kecuali pengguna memilih untuk menyertakannya.
  return (Array.isArray(events) ? events : [])
    .filter((event) => {
      const waktu = Number(event?.timestart);
      return Number.isFinite(waktu) &&
        waktu >= awal &&
        waktu <= akhir &&
        (sertakanSelesai || !event.isDone);
    })
    .sort((a, b) => Number(a.timestart) - Number(b.timestart));
}
