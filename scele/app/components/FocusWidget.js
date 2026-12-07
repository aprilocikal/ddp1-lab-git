'use client';

import { useMemo, useState } from 'react';
import {
  ArrowRight,
  CalendarDays,
  CheckCircle2,
  ChevronDown,
  Circle,
  ExternalLink,
  PartyPopper,
  Target,
  X,
} from 'lucide-react';
import {
  bersihkanNamaMatkul,
  buatUrlScele,
  ringkasFokus,
} from '@/lib/focus.mjs';

function labelHari(tanggal) {
  return tanggal.toLocaleDateString('id-ID', { weekday: 'short' });
}

function formatTenggatLengkap(timestart) {
  const ts = Number(timestart);
  if (!Number.isFinite(ts) || ts <= 0) return 'Tanpa tenggat';
  const d = new Date(ts * 1000);
  return d.toLocaleString('id-ID', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function kunciEvent(event) {
  return String(event?.id ?? `${event?.name || ''}-${event?.timestart || ''}`);
}

export default function FocusWidget({
  events,
  loading = false,
  onLihatSemua,
  onToggleDone,
}) {
  const ringkasan = useMemo(() => ringkasFokus(events), [events]);
  const [activeFilter, setActiveFilter] = useState(null);
  const [expandedKey, setExpandedKey] = useState(null);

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

  // Tentukan daftar tugas & judul bagian sesuai filter aktif
  let daftarTampil = ringkasan.fokus;
  let judulBagian = 'Prioritas terdekat';
  let pesanKosong = 'Tidak ada tenggat aktif. Kerja bagus!';

  if (activeFilter === 'hariIni') {
    daftarTampil = ringkasan.daftarHariIni;
    judulBagian = `Deadline hari ini (${daftarTampil.length})`;
    pesanKosong = 'Tidak ada deadline untuk hari ini.';
  } else if (activeFilter === 'tujuhHari') {
    daftarTampil = ringkasan.daftarTujuhHari;
    judulBagian = `7 hari ke depan (${daftarTampil.length})`;
    pesanKosong = 'Tidak ada tugas dalam 7 hari ke depan.';
  } else if (activeFilter === 'terlambat') {
    daftarTampil = ringkasan.daftarTerlambat;
    judulBagian = `Tugas terlambat (${daftarTampil.length})`;
    pesanKosong = 'Tidak ada tugas terlambat!';
  } else if (activeFilter && typeof activeFilter === 'object' && activeFilter.type === 'day') {
    const hariTerpilih = ringkasan.bebanHarian[activeFilter.index];
    if (hariTerpilih) {
      daftarTampil = hariTerpilih.events;
      const namaHari =
        activeFilter.index === 0
          ? 'hari ini'
          : hariTerpilih.tanggal.toLocaleDateString('id-ID', {
              weekday: 'long',
              day: 'numeric',
              month: 'short',
            });
      judulBagian = `Jadwal ${namaHari} (${daftarTampil.length})`;
      pesanKosong = `Kosong pada ${namaHari}.`;
    }
  }

  function toggleStatFilter(key) {
    setExpandedKey(null);
    setActiveFilter((prev) => (prev === key ? null : key));
  }

  function toggleDayFilter(index) {
    setExpandedKey(null);
    setActiveFilter((prev) =>
      prev && typeof prev === 'object' && prev.type === 'day' && prev.index === index
        ? null
        : { type: 'day', index }
    );
  }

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

      {/* Stat Tiles Interaktif */}
      <div className="focus-stats">
        <button
          type="button"
          className={`focus-stat focus-stat--btn ${
            activeFilter === 'hariIni' ? 'focus-stat--active' : ''
          }`}
          onClick={() => toggleStatFilter('hariIni')}
          aria-pressed={activeFilter === 'hariIni'}
        >
          <strong>{ringkasan.hariIni}</strong>
          <span>Hari ini</span>
        </button>

        <button
          type="button"
          className={`focus-stat focus-stat--btn ${
            activeFilter === 'tujuhHari' ? 'focus-stat--active' : ''
          }`}
          onClick={() => toggleStatFilter('tujuhHari')}
          aria-pressed={activeFilter === 'tujuhHari'}
        >
          <strong>{ringkasan.tujuhHari}</strong>
          <span>7 hari ke depan</span>
        </button>

        <button
          type="button"
          className={`focus-stat focus-stat--btn ${
            ringkasan.terlambat > 0 ? 'focus-stat--danger' : ''
          } ${activeFilter === 'terlambat' ? 'focus-stat--active' : ''}`}
          onClick={() => toggleStatFilter('terlambat')}
          aria-pressed={activeFilter === 'terlambat'}
        >
          <strong>{ringkasan.terlambat}</strong>
          <span>Terlambat</span>
        </button>
      </div>

      <div className="focus-content">
        <div className="focus-priorities">
          <div className="focus-filter-header">
            <h3>{judulBagian}</h3>
            {activeFilter !== null && (
              <button
                type="button"
                className="focus-reset-btn"
                onClick={() => {
                  setActiveFilter(null);
                  setExpandedKey(null);
                }}
              >
                <X size={12} aria-hidden="true" />
                Reset
              </button>
            )}
          </div>

          {daftarTampil.length > 0 ? (
            <ol className="focus-list">
              {daftarTampil.map((event) => {
                const key = kunciEvent(event);
                const isExpanded = expandedKey === key;
                const sceleUrl = buatUrlScele(event);
                const matkulBersih = bersihkanNamaMatkul(event.courseName);

                return (
                  <li key={key} className={isExpanded ? 'focus-item--expanded' : ''}>
                    <div className="focus-item-row">
                      {onToggleDone && (
                        <button
                          type="button"
                          className="focus-check-btn"
                          onClick={(e) => {
                            e.stopPropagation();
                            onToggleDone(event, !event.isDone);
                          }}
                          aria-label={
                            event.isDone
                              ? `Tandai ${event.name} belum selesai`
                              : `Tandai ${event.name} selesai`
                          }
                        >
                          {event.isDone ? (
                            <CheckCircle2 size={18} strokeWidth={2.4} color="#10b981" />
                          ) : (
                            <Circle size={18} strokeWidth={1.8} color="#94a3b8" />
                          )}
                        </button>
                      )}

                      <button
                        type="button"
                        className="focus-item-main"
                        onClick={() =>
                          setExpandedKey((prev) => (prev === key ? null : key))
                        }
                        aria-expanded={isExpanded}
                      >
                        <span
                          className={`focus-priority-dot urgency-${event.urgency}`}
                          aria-hidden="true"
                        />
                        <div className="focus-task">
                          <strong>{event.name}</strong>
                          <span>{matkulBersih}</span>
                        </div>
                        <span
                          className={`focus-task-time urgency-${event.urgency || 'normal'}`}
                        >
                          {event.timeLeftText || 'Tanpa tenggat'}
                        </span>
                        <ChevronDown
                          size={14}
                          className={`focus-chevron ${isExpanded ? 'focus-chevron--open' : ''}`}
                          aria-hidden="true"
                        />
                      </button>
                    </div>

                    {isExpanded && (
                      <div className="focus-item-detail">
                        <div className="focus-detail-title">{event.name}</div>
                        <div className="focus-detail-meta">
                          <span>{event.courseName || matkulBersih}</span>
                          <span>• {formatTenggatLengkap(event.timestart)}</span>
                        </div>
                        {sceleUrl && (
                          <a
                            href={sceleUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="focus-open-link"
                          >
                            Buka di SCELE <ExternalLink size={12} />
                          </a>
                        )}
                      </div>
                    )}
                  </li>
                );
              })}
            </ol>
          ) : (
            <div className="focus-empty">
              <PartyPopper size={20} aria-hidden="true" />
              <span>{pesanKosong}</span>
            </div>
          )}
        </div>

        {/* Grafik Beban 7 Hari Interaktif */}
        <div className="focus-chart">
          <h3>
            <CalendarDays size={15} aria-hidden="true" />
            Beban 7 hari
          </h3>
          <div
            className="focus-chart-bars"
            role="group"
            aria-label={deskripsiGrafik}
          >
            {ringkasan.bebanHarian.map((item, index) => {
              const isDayActive =
                activeFilter &&
                typeof activeFilter === 'object' &&
                activeFilter.type === 'day' &&
                activeFilter.index === index;

              return (
                <button
                  type="button"
                  className={`focus-chart-day ${
                    isDayActive ? 'focus-chart-day--active' : ''
                  }`}
                  key={item.tanggal.getTime()}
                  onClick={() => toggleDayFilter(index)}
                  aria-pressed={isDayActive}
                  aria-label={`${
                    index === 0 ? 'Hari ini' : labelHari(item.tanggal)
                  }: ${item.jumlah} tugas`}
                >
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
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}
