'use client';

import { useState } from 'react';
import { Download } from 'lucide-react';
import { buatIcs, pilihEventIcs } from '@/lib/ics.mjs';

export default function ExportCalendarButton({ events }) {
  const [hari, setHari] = useState(30);
  const [sertakanSelesai, setSertakanSelesai] = useState(false);
  const [pesan, setPesan] = useState('');

  function handleDownload() {
    const sekarang = new Date();
    const terpilih = pilihEventIcs(events, {
      hari,
      sertakanSelesai,
      sekarang,
    });

    if (terpilih.length === 0) {
      setPesan(`Tidak ada deadline untuk diekspor dalam ${hari} hari.`);
      return;
    }

    const isi = buatIcs(terpilih, { sekarang });
    const blob = new Blob([isi], {
      type: 'text/calendar;charset=utf-8',
    });
    const url = URL.createObjectURL(blob);
    const tautan = document.createElement('a');

    tautan.href = url;
    tautan.download = `scele-deadline-${hari}hari-${
      sekarang.toISOString().slice(0, 10)
    }.ics`;
    document.body.appendChild(tautan);
    tautan.click();
    tautan.remove();

    // Beri waktu browser memulai download sebelum URL sementara dibersihkan.
    setTimeout(() => URL.revokeObjectURL(url), 0);
    setPesan(`${terpilih.length} deadline berhasil diunduh.`);
  }

  return (
    <div className="export-calendar">
      <div className="export-calendar-controls">
        <label className="export-calendar-field">
          Rentang
          <select
            value={hari}
            onChange={(e) => {
              setHari(Number(e.target.value));
              setPesan('');
            }}
          >
            <option value={7}>7 hari</option>
            <option value={30}>30 hari</option>
            <option value={90}>90 hari</option>
          </select>
        </label>

        <label className="export-calendar-check">
          <input
            type="checkbox"
            checked={sertakanSelesai}
            onChange={(e) => {
              setSertakanSelesai(e.target.checked);
              setPesan('');
            }}
          />
          Sertakan tugas selesai
        </label>

        <button
          type="button"
          className="export-calendar-button"
          onClick={handleDownload}
        >
          <Download size={16} aria-hidden="true" />
          Unduh .ics
        </button>
      </div>

      {pesan && (
        <p className="export-calendar-message" role="status">
          {pesan}
        </p>
      )}
    </div>
  );
}
