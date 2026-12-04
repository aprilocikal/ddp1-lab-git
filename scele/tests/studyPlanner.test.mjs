import test from 'node:test';
import assert from 'node:assert/strict';
import { buatRencanaBelajar } from '../lib/studyPlanner.mjs';

const SEKARANG = new Date(2026, 11, 4, 8, 0, 0);

function event(id, tanggal, tambahan = {}) {
  return {
    id,
    name: `Tugas ${id}`,
    courseName: 'DDP 1',
    timestart: tanggal ? tanggal.getTime() / 1000 : null,
    isDone: false,
    ...tambahan,
  };
}

function semuaSesi(rencana) {
  return rencana.hari.flatMap((hari) => hari.sesi);
}

test('deadline terdekat didahulukan dan tugas selesai dibuang', () => {
  const rencana = buatRencanaBelajar([
    event(2, new Date(2026, 11, 5, 10)),
    event(1, new Date(2026, 11, 4, 10)),
    event(3, new Date(2026, 11, 3, 10), { isDone: true }),
  ], { sekarang: SEKARANG, menitPerHari: 60 });

  const sesi = semuaSesi(rencana);
  assert.equal(sesi[0].id, 1);
  assert.equal(sesi[1].id, 2);
  assert.equal(sesi.some((item) => item.id === 3), false);
});

test('tugas panjang dibagi tanpa melebihi kapasitas harian', () => {
  const rencana = buatRencanaBelajar([
    event(1, new Date(2026, 11, 7, 10), { estimasiMenit: 180 }),
  ], {
    sekarang: SEKARANG,
    menitPerHari: 90,
    maksimalSesi: 90,
  });

  assert.deepEqual(
    rencana.hari.slice(0, 2).map((hari) => hari.sesi[0].menit),
    [90, 90]
  );
  assert.equal(rencana.totalMenit, 180);
  assert.equal(rencana.tidakTerjadwal.length, 0);

  for (const hari of rencana.hari) {
    assert.ok(hari.sisaMenit >= 0);
    assert.ok(hari.sesi.every((sesi) => sesi.menit <= 90));
  }
});

test('tidak ada sesi setelah tanggal deadline', () => {
  const rencana = buatRencanaBelajar([
    event(1, new Date(2026, 11, 5, 10), { estimasiMenit: 60 }),
  ], { sekarang: SEKARANG, menitPerHari: 30 });

  assert.equal(rencana.hari[0].sesi[0].menit, 30);
  assert.equal(rencana.hari[1].sesi[0].menit, 30);
  assert.equal(rencana.hari[2].sesi.length, 0);
});

test('kekurangan waktu dilaporkan sebagai belum terjadwal', () => {
  const rencana = buatRencanaBelajar([
    event(1, new Date(2026, 11, 4, 10), { estimasiMenit: 120 }),
  ], { sekarang: SEKARANG, menitPerHari: 30 });

  assert.equal(rencana.totalMenit, 30);
  assert.equal(rencana.tidakTerjadwal.length, 1);
  assert.equal(rencana.tidakTerjadwal[0].sisaMenit, 90);
});

test('tugas terlambat hanya dijadwalkan hari ini', () => {
  const rencana = buatRencanaBelajar([
    event(1, new Date(2026, 11, 3, 10), { estimasiMenit: 90 }),
  ], { sekarang: SEKARANG, menitPerHari: 60 });

  assert.equal(rencana.hari[0].sesi[0].menit, 60);
  assert.equal(rencana.hari[0].sesi[0].terlambat, true);
  assert.equal(rencana.hari[1].sesi.length, 0);
  assert.equal(rencana.tidakTerjadwal[0].sisaMenit, 30);
});

test('input kosong tetap menghasilkan tujuh hari kosong', () => {
  const rencana = buatRencanaBelajar(null, { sekarang: SEKARANG });

  assert.equal(rencana.hari.length, 7);
  assert.equal(rencana.totalMenit, 0);
  assert.deepEqual(rencana.tidakTerjadwal, []);
});
