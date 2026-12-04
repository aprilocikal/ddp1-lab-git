import test from 'node:test';
import assert from 'node:assert/strict';
import { ringkasFokus } from '../lib/focus.mjs';

const SEKARANG = new Date(2026, 11, 4, 8, 0, 0);

function event(id, tanggal, tambahan = {}) {
  return {
    id,
    name: `Tugas ${id}`,
    timestart: tanggal === null ? null : tanggal.getTime() / 1000,
    isDone: false,
    ...tambahan,
  };
}

test('tiga fokus diurutkan dari deadline terdekat', () => {
  const events = [
    event(3, new Date(2026, 11, 5, 9)),
    event(1, new Date(2026, 11, 3, 9)),
    event(2, new Date(2026, 11, 4, 10)),
    event(4, new Date(2026, 11, 2, 9), { isDone: true }),
    event(5, null),
  ];
  const asli = JSON.stringify(events);

  const hasil = ringkasFokus(events, SEKARANG);

  assert.deepEqual(hasil.fokus.map((item) => item.id), [1, 2, 3]);
  assert.equal(hasil.totalBelumSelesai, 4);
  assert.equal(JSON.stringify(events), asli);
});

test('hitungan harian memakai batas tanggal yang benar', () => {
  const hasil = ringkasFokus([
    event(1, new Date(2026, 11, 4, 7)),   // hari ini, sudah lewat
    event(2, new Date(2026, 11, 4, 10)),  // hari ini
    event(3, new Date(2026, 11, 5, 9)),   // besok
    event(4, new Date(2026, 11, 10, 9)),  // hari keenam
    event(5, new Date(2026, 11, 11, 9)),  // di luar rentang
    event(6, new Date(2026, 11, 3, 9)),   // kemarin
  ], SEKARANG);

  assert.equal(hasil.hariIni, 2);
  assert.equal(hasil.tujuhHari, 4);
  assert.equal(hasil.terlambat, 2);
  assert.deepEqual(
    hasil.bebanHarian.map((item) => item.jumlah),
    [2, 1, 0, 0, 0, 0, 1],
  );
});

test('tugas selesai tidak dihitung sebagai beban', () => {
  const hasil = ringkasFokus([
    event(1, new Date(2026, 11, 4, 10), { isDone: true }),
  ], SEKARANG);

  assert.equal(hasil.totalBelumSelesai, 0);
  assert.equal(hasil.hariIni, 0);
  assert.equal(hasil.fokus.length, 0);
});

test('data kosong atau bukan array aman ditampilkan', () => {
  for (const input of [[], null, undefined, {}]) {
    const hasil = ringkasFokus(input, SEKARANG);

    assert.equal(hasil.totalBelumSelesai, 0);
    assert.equal(hasil.bebanHarian.length, 7);
    assert.deepEqual(hasil.fokus, []);
  }
});
