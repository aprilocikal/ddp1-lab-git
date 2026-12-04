'use client';

import { useMemo, useState } from 'react';
import {
  AlertTriangle,
  CalendarCheck2,
  Clock3,
  PartyPopper,
} from 'lucide-react';
import { buatRencanaBelajar } from '@/lib/studyPlanner.mjs';

export default function StudyPlannerWidget({ events, loading = false }) {
  const [menitPerHari, setMenitPerHari] = useState(60);
  const rencana = useMemo(
    () => buatRencanaBelajar(events, { menitPerHari }),
    [events, menitPerHari]
  );

  if (loading && (!Array.isArray(events) || events.length === 0)) {
    return (
      <section className="focus-widget" aria-label="Memuat Rencana Belajar">
        <div className="focus-loading-title skeleton" />
        <div className="focus-loading-stats skeleton" />
        <div className="focus-loading-content skeleton" />
      </section>
    );
  }

  const adaTugas = Array.isArray(events) && events.some(
    (event) => !event.isDone && Number(event.timestart) > 0
  );

  return (
    <section className="focus-widget planner-widget" aria-labelledby="planner-title">
      <div className="focus-header">
        <div className="focus-heading">
          <span className="focus-heading-icon" aria-hidden="true">
            <CalendarCheck2 size={20} />
          </span>
          <div>
            <h2 id="planner-title">Rencana Belajar</h2>
            <p>{rencana.totalMenit} menit sesi belajar terjadwal</p>
          </div>
        </div>
      </div>

      <div className="planner-controls">
        <label>
          Waktu belajar per hari
          <select
            value={menitPerHari}
            onChange={(e) => setMenitPerHari(Number(e.target.value))}
          >
            <option value={30}>30 menit</option>
            <option value={60}>60 menit</option>
            <option value={90}>90 menit</option>
            <option value={120}>120 menit</option>
          </select>
        </label>
        <span>Jadwal otomatis diperbarui saat pengaturan diubah.</span>
      </div>

      {!adaTugas ? (
        <div className="focus-empty">
          <PartyPopper size={22} aria-hidden="true" />
          <span>Tidak ada tugas yang perlu dijadwalkan.</span>
        </div>
      ) : (
        <>
          <div className="planner-days">
            {rencana.hari.map((hari, index) => (
              <section className="planner-day" key={hari.tanggal.getTime()}>
                <header>
                  <div>
                    <strong>
                      {index === 0
                        ? 'Hari ini'
                        : hari.tanggal.toLocaleDateString('id-ID', {
                            weekday: 'long',
                          })}
                    </strong>
                    <span>
                      {hari.tanggal.toLocaleDateString('id-ID', {
                        day: 'numeric',
                        month: 'short',
                      })}
                    </span>
                  </div>
                  <span className="planner-day-capacity">
                    {hari.sisaMenit > 0
                      ? `${hari.sisaMenit} menit luang`
                      : 'Penuh'}
                  </span>
                </header>

                {hari.sesi.length > 0 ? (
                  <div className="planner-sessions">
                    {hari.sesi.map((sesi) => (
                      <div className="planner-session" key={sesi.id}>
                        <span className="planner-duration">
                          <Clock3 size={13} aria-hidden="true" />
                          {sesi.menit}m
                        </span>
                        <div className="planner-session-name">
                          <strong title={sesi.name}>{sesi.name}</strong>
                          <span>{sesi.courseName}</span>
                        </div>
                        <span
                          className={`planner-deadline ${
                            sesi.terlambat ? 'planner-deadline--late' : ''
                          }`}
                        >
                          {sesi.timeLeftText || 'Ada tenggat'}
                        </span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="planner-free">Tidak ada sesi. Waktu luang.</p>
                )}
              </section>
            ))}
          </div>

          {rencana.tidakTerjadwal.length > 0 && (
            <div className="planner-warning" role="alert">
              <AlertTriangle size={20} aria-hidden="true" />
              <div>
                <strong>Tambahkan waktu belajar untuk tugas berikut:</strong>
                <ul>
                  {rencana.tidakTerjadwal.map((item) => (
                    <li key={item.event.id}>
                      {item.event.name} — {item.sisaMenit} menit lagi
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </>
      )}
    </section>
  );
}
