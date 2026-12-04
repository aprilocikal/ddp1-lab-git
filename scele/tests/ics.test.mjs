import test from 'node:test';
import assert from 'node:assert/strict';
import { BATAS_BARIS, buatIcs, pilihEventIcs } from '../lib/ics.mjs';

const SEKARANG = new Date('2026-12-01T08:00:00.000Z');
const encoder = new TextEncoder();

function event(tambahan = {}) {
  return {
    id: 1,
    name: 'Tugas DDP 1',
    courseName: 'DDP 1',
    description: 'Kerjakan latihan',
    url: 'https://scele.cs.ui.ac.id/mod/assign/view.php?id=1',
    timestart: Date.UTC(2026, 11, 2, 9) / 1000,
    timeduration: 3600,
    ...tambahan,
  };
}

test('struktur kalender dan waktu UTC dibentuk dengan benar', () => {
  const isi = buatIcs([event()], { sekarang: SEKARANG });

  assert.ok(isi.startsWith('BEGIN:VCALENDAR\r\n'));
  assert.ok(isi.endsWith('END:VCALENDAR\r\n'));
  assert.match(isi, /VERSION:2\.0/);
  assert.match(isi, /DTSTAMP:20261201T080000Z/);
  assert.match(isi, /DTSTART:20261202T090000Z/);
  assert.match(isi, /DTEND:20261202T100000Z/);
  assert.match(isi, /SUMMARY:\[DDP 1\] Tugas DDP 1/);
  assert.equal(isi.replace(/\r\n/g, '').includes('\n'), false);
});

test('karakter khusus dan baris baru di-escape', () => {
  const isi = buatIcs([
    event({
      name: 'Tugas, UTS; penting',
      description: 'baris satu\nbaris dua',
    }),
  ], { sekarang: SEKARANG });

  assert.match(isi, /Tugas\\, UTS\\; penting/);
  assert.match(isi, /baris satu\\nbaris dua/);
});

test('event tanpa tanggal dilewati dan input non-array aman', () => {
  const kosong = buatIcs([event({ timestart: null })], {
    sekarang: SEKARANG,
  });

  assert.equal(kosong.includes('BEGIN:VEVENT'), false);
  assert.equal(
    buatIcs(null, { sekarang: SEKARANG }).includes('BEGIN:VEVENT'),
    false
  );
});

test('semua baris maksimal 75 byte dan Unicode tidak rusak', () => {
  const nama = 'Tugas résumé '.repeat(20);
  const isi = buatIcs([event({ name: nama })], {
    sekarang: SEKARANG,
  });

  for (const baris of isi.split('\r\n')) {
    assert.ok(encoder.encode(baris).length <= BATAS_BARIS);
  }

  const tanpaLipat = isi.replace(/\r\n /g, '');
  assert.ok(tanpaLipat.includes(`SUMMARY:[DDP 1] ${nama}`));
});

test('filter ekspor membuang event lewat, selesai, dan di luar rentang', () => {
  const sekarang = new Date('2026-12-01T08:00:00.000Z');
  const epoch = (tanggal) => Date.parse(tanggal) / 1000;
  const events = [
    event({ id: 1, timestart: epoch('2026-11-30T09:00:00Z') }),
    event({ id: 2, timestart: epoch('2026-12-02T09:00:00Z'), isDone: true }),
    event({ id: 3, timestart: epoch('2026-12-03T09:00:00Z') }),
    event({ id: 4, timestart: epoch('2026-12-20T09:00:00Z') }),
    event({ id: 5, timestart: null }),
  ];

  assert.deepEqual(
    pilihEventIcs(events, { hari: 7, sekarang }).map((item) => item.id),
    [3]
  );
  assert.deepEqual(
    pilihEventIcs(events, {
      hari: 7,
      sertakanSelesai: true,
      sekarang,
    }).map((item) => item.id),
    [2, 3]
  );
  assert.deepEqual(
    pilihEventIcs(events, { hari: 30, sekarang }).map((item) => item.id),
    [3, 4]
  );
});
