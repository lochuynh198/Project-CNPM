import React, { useLayoutEffect, useRef } from 'react';
import { COURT_TYPES } from '../../constants/facility';
import { SLOT_STATUS, slotEnd } from '../../utils/booking';
import { formatVnd } from '../../utils/format';

const CELL = {
  TRONG: 'border-emerald-300 bg-emerald-50 text-emerald-900 hover:bg-emerald-100',
  DANG_GIU: 'border-amber-300 bg-amber-100 text-amber-900',
  DA_DAT: 'border-slate-300 bg-slate-200 text-slate-600',
  DA_QUA: 'border-slate-200 bg-white text-slate-400',
  BAO_TRI: 'border-slate-200 bg-white text-slate-400',
};
const SHORT = { DANG_GIU: 'Đang giữ', DA_DAT: 'Đã đặt', DA_QUA: 'Đã qua', BAO_TRI: 'Bảo trì' };
const LEGEND = ['TRONG', 'DANG_GIU', 'DA_DAT'];

/** Lưới lịch: mỗi hàng là một sân con, mỗi cột là một khung 30 phút (UC-06). */
export default function ScheduleGrid({ courts, selectedCourtId, selectedTimes, onToggle }) {
  const scrollRef = useRef(null);
  const firstOpen = courts[0].khung_gio.findIndex((k) => k.trang_thai !== 'DA_QUA');

  // Lịch hôm nay: cuộn sẵn qua các giờ đã qua
  useLayoutEffect(() => {
    const box = scrollRef.current;
    const [nameHead, ...heads] = box.querySelectorAll('thead th');
    if (firstOpen > 0) box.scrollLeft = heads[firstOpen].offsetLeft - nameHead.offsetWidth - 8;
  }, []);

  return (
    <div>
      <ul className="mb-3 flex flex-wrap gap-x-4 gap-y-2 text-xs text-slate-700" aria-label="Chú thích màu">
        {LEGEND.map((status) => (
          <li key={status} className="flex items-center gap-1.5">
            <span className={`h-4 w-4 rounded border ${CELL[status]}`} />
            {SLOT_STATUS[status]}
          </li>
        ))}
        <li className="flex items-center gap-1.5">
          <span className="h-4 w-4 rounded border border-brand-700 bg-brand-700" />
          Bạn đang chọn
        </li>
      </ul>
      <div ref={scrollRef} className="relative overflow-x-auto pb-2" tabIndex={0} role="region" aria-label="Lưới lịch sân, cuộn ngang để xem thêm giờ">
        <table className="border-separate border-spacing-1 text-xs">
          <thead>
            <tr>
              <th scope="col" className="sticky left-0 z-10 min-w-[6rem] bg-white pr-2 text-left font-semibold text-slate-600">
                Sân con
              </th>
              {courts[0].khung_gio.map((k) => (
                <th key={k.gio_bat_dau} scope="col" className="min-w-[4.25rem] pb-1 text-left font-semibold text-slate-600">
                  {k.gio_bat_dau}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {courts.map((court) => (
              <tr key={court.id}>
                <th scope="row" className="sticky left-0 z-10 max-w-[8rem] bg-white pr-2 text-left">
                  <span className="block break-words text-sm font-bold text-slate-900">{court.ten}</span>
                  <span className="font-normal text-slate-500">{COURT_TYPES[court.loai_san]}</span>
                </th>
                {court.khung_gio.map((k) => {
                  const selected = court.id === selectedCourtId && selectedTimes.includes(k.gio_bat_dau);
                  const free = k.trang_thai === 'TRONG' && k.don_gia;
                  return (
                    <td key={k.gio_bat_dau} className="p-0">
                      <button
                        type="button"
                        disabled={!free}
                        aria-pressed={selected}
                        aria-label={`${court.ten}, ${k.gio_bat_dau}–${slotEnd(k.gio_bat_dau)}, ${SLOT_STATUS[k.trang_thai]}${
                          k.don_gia ? `, ${formatVnd(k.don_gia)}` : ''
                        }`}
                        onClick={() => onToggle(court.id, k.gio_bat_dau)}
                        className={`h-12 w-full rounded-lg border px-1 font-semibold ${
                          selected ? 'border-brand-700 bg-brand-700 text-white' : CELL[k.trang_thai]
                        }`}
                      >
                        {SHORT[k.trang_thai] || (k.don_gia ? formatVnd(k.don_gia) : '—')}
                      </button>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
