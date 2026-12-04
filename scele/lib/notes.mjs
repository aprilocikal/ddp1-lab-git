const LEGACY_STORAGE_KEY = 'scele_notes';

export function notesStorageKey(userId) {
  const id = String(userId ?? '').trim();
  if (!id) throw new Error('userId diperlukan untuk membaca catatan');

  // userId tetap menjadi bagian key agar setiap akun punya catatan sendiri.
  return `scele_notes_${encodeURIComponent(id)}`;
}

export function loadNotes(storage, userId) {
  try {
    const key = notesStorageKey(userId);
    const tersimpan = storage.getItem(key);

    if (tersimpan !== null) {
      const data = JSON.parse(tersimpan);
      return Array.isArray(data) ? data : [];
    }

    // Migrasi satu kali: pengguna pertama yang membuka versi baru mewarisi
    // catatan dari key global lama. Key lama hanya dihapus setelah salinan
    // untuk akun tersebut berhasil disimpan.
    const legacyRaw = storage.getItem(LEGACY_STORAGE_KEY);
    if (legacyRaw === null) return [];

    const legacyNotes = JSON.parse(legacyRaw);
    if (!Array.isArray(legacyNotes)) return [];

    try {
      storage.setItem(key, JSON.stringify(legacyNotes));
      storage.removeItem(LEGACY_STORAGE_KEY);
    } catch {
      // Kalau migrasi gagal, data lama dibiarkan utuh agar tidak hilang.
    }

    return legacyNotes;
  } catch {
    return [];
  }
}

export function saveNotes(storage, userId, notes) {
  try {
    if (!Array.isArray(notes)) return false;

    storage.setItem(notesStorageKey(userId), JSON.stringify(notes));
    return true;
  } catch {
    // localStorage bisa penuh atau tidak tersedia. Jangan sampai error
    // penyimpanan membuat seluruh komponen catatan crash.
    return false;
  }
}
