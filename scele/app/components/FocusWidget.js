'use client';

import { useMemo } from 'react';
import {
  ArrowRight,
  CalendarDays,
  PartyPopper,
  Target,
} from 'lucide-react';
import { ringkasFokus } from '@/lib/focus.mjs';

function labelHari(tanggal) {
  return tanggal.toLocaleDateString('id-ID', { weekday: 'short' });
}

export default function FocusWidget({
  events,
  loading = false,
  onLihatSemua,
}) {
  const ringkasan = useMemo(() => ringkasFokus(events), [events]);

  // Jangan menampilkan "tidak ada tugas" ketika data pertama sebenarnya
  // masih diambil dari SCELE.
  if (loading && (!Array.isArray(events) || events.length === 0)) {
    return (
      <section className="focus-widget" aria-label="Memuat Fokus Hari Ini">
        <div className="focus-loading-title skeleton" />
        <div className="focus-loading-stats skeleton" />
        <div className="focus-loading-content skeleton" />
      </section>
    );
  }

  const maksimum = Math.max(
    1,
    ...ringkasan.bebanHarian.map((item) => item.jumlah)
  );
  const deskripsiGrafik = ringkasan.bebanHarian
    .map((item) => `${labelHari(item.tanggal)}: ${item.jumlah} tugas`)
    .join(', ');

  return (
    <section className="focus-widget" aria-labelledby="focus-title">
      <div className="focus-header">
        <div className="focus-heading">
          <span className="focus-heading-icon" aria-hidden="true">
            <Target size={20} />
          </span>
          <div>
            <h2 id="focus-title">Fokus Hari Ini</h2>
            <p>{ringkasan.totalBelumSelesai} tugas belum selesai</p>
          </div>
        </div>

        {onLihatSemua && (
          <button
            type="button"
            className="focus-link"
            onClick={onLihatSemua}
          >
            Lihat semua <ArrowRight size={14} />
          </button>
        )}
      </div>

      <div className="focus-stats">
        <div className="focus-stat">
          <strong>{ringkasan.hariIni}</strong>
          <span>Hari ini</span>
        </div>
        <div className="focus-stat">
          <strong>{ringkasan.tujuhHari}</strong>
          <span>7 hari ke depan</span>
        </div>
        <div
          className={`focus-stat ${
            ringkasan.terlambat > 0 ? 'focus-stat--danger' : ''
          }`}
        >
          <strong>{ringkasan.terlambat}</strong>
          <span>Terlambat</span>
        </div>
      </div>

      <div className="focus-content">
        <div className="focus-priorities">
          <h3>Prioritas terdekat</h3>

          {ringkasan.fokus.length > 0 ? (
            <ol className="focus-list">
              {ringkasan.fokus.map((event) => (
                <li key={event.id ?? `${event.name}-${event.timestart}`}>
                  <span
                    className={`focus-priority-dot urgency-${event.urgency}`}
                    aria-hidden="true"
                  />
                  <div className="focus-task">
                    <strong title={event.name}>{event.name}</strong>
                    <span>{event.courseName || 'SCELE'}</span>
                  </div>
                  <span className="focus-task-time">
                    {event.timeLeftText || 'Tanpa tenggat'}
                  </span>
                </li>
              ))}
            </ol>
          ) : (
            <div className="focus-empty">
              <PartyPopper size={22} aria-hidden="true" />
              <span>Tidak ada tenggat aktif. Kerja bagus!</span>
            </div>
          )}
        </div>

        <div className="focus-chart">
          <h3>
            <CalendarDays size={15} aria-hidden="true" />
            Beban 7 hari
          </h3>
          <div
            className="focus-chart-bars"
            role="img"
            aria-label={deskripsiGrafik}
          >
            {ringkasan.bebanHarian.map((item, index) => (
              <div className="focus-chart-day" key={item.tanggal.getTime()}>
                <span className="focus-chart-count">{item.jumlah}</span>
                <div className="focus-chart-track">
                  <span
                    className={`focus-chart-bar ${
                      item.jumlah === 0 ? 'focus-chart-bar--empty' : ''
                    }`}
                    style={{
                      height: `${(item.jumlah / maksimum) * 100}%`,
                    }}
                  />
                </div>
                <span className="focus-chart-label">
                  {index === 0 ? 'Hari ini' : labelHari(item.tanggal)}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
