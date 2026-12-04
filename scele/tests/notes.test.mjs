import test from 'node:test';
import assert from 'node:assert/strict';
import {
  loadNotes,
  notesStorageKey,
  saveNotes,
} from '../lib/notes.mjs';

function buatStorage() {
  const data = new Map();

  return {
    getItem: (key) => data.has(key) ? data.get(key) : null,
    setItem: (key, value) => data.set(key, String(value)),
    removeItem: (key) => data.delete(key),
  };
}

test('setiap userId mendapat key penyimpanan berbeda', () => {
  assert.equal(notesStorageKey('123'), 'scele_notes_123');
  assert.equal(notesStorageKey('456'), 'scele_notes_456');
});

test('catatan satu akun tidak terbaca oleh akun lain', () => {
  const storage = buatStorage();
  const catatanA = [{ id: 'a', title: 'Catatan A' }];
  const catatanB = [{ id: 'b', title: 'Catatan B' }];

  assert.equal(saveNotes(storage, '123', catatanA), true);
  assert.equal(saveNotes(storage, '456', catatanB), true);

  assert.deepEqual(loadNotes(storage, '123'), catatanA);
  assert.deepEqual(loadNotes(storage, '456'), catatanB);
});

test('catatan global lama dimigrasikan hanya satu kali', () => {
  const storage = buatStorage();
  const legacy = [{ id: 'lama', title: 'Catatan lama' }];
  storage.setItem('scele_notes', JSON.stringify(legacy));

  assert.deepEqual(loadNotes(storage, '123'), legacy);
  assert.deepEqual(
    JSON.parse(storage.getItem('scele_notes_123')),
    legacy
  );
  assert.equal(storage.getItem('scele_notes'), null);

  // Akun lain tidak dapat mengambil catatan lama yang sama.
  assert.deepEqual(loadNotes(storage, '456'), []);
});

test('JSON rusak atau bukan array tidak membuat aplikasi crash', () => {
  const storage = buatStorage();

  storage.setItem('scele_notes_123', '{rusak');
  assert.deepEqual(loadNotes(storage, '123'), []);

  storage.setItem('scele_notes_123', 'null');
  assert.deepEqual(loadNotes(storage, '123'), []);
});

test('data non-array tidak disimpan dan userId kosong aman', () => {
  const storage = buatStorage();

  assert.equal(saveNotes(storage, '123', {}), false);
  assert.equal(saveNotes(storage, '123', []), true);
  assert.deepEqual(loadNotes(storage, ''), []);
});
