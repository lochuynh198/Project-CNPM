import React, { useState } from 'react';
import { formatVnd } from '../utils/format';

/** Biểu đồ cột tiền cọc theo 24 giờ. `values` là mảng 24 số tiền; rê chuột hoặc dùng phím Tab để xem từng giờ. */
export default function HourlyBarChart({ values }) {
  const [active, setActive] = useState(null);
  const max = Math.max(...values);
  if (!max) return <p className="py-8 text-center text-sm text-slate-500">Không có tiền cọc trong ngày này.</p>;
  const range = (h) => `${String(h).padStart(2, '0')}:00–${String(h + 1).padStart(2, '0')}:00`;

  return (
    <figure>
      <figcaption className="mb-2 h-5 text-sm text-slate-700">
        {active === null ? `Cao nhất trong một giờ: ${formatVnd(max)}` : `${range(active)}: ${formatVnd(values[active])}`}
      </figcaption>
      <div className="flex h-40 items-stretch gap-0.5 border-b border-slate-300" onMouseLeave={() => setActive(null)}>
        {values.map((value, h) => (
          <div
            key={h}
            role="img"
            tabIndex={value ? 0 : undefined}
            aria-hidden={!value}
            aria-label={`${range(h)}: ${formatVnd(value)}`}
            onMouseEnter={() => setActive(h)}
            onFocus={() => setActive(h)}
            onBlur={() => setActive(null)}
            className="flex min-w-0 flex-1 items-end justify-center"
          >
            <div
              className={`w-full max-w-[24px] rounded-t ${active === h ? 'bg-brand-900' : 'bg-brand-600'}`}
              style={{ height: `${(value / max) * 100}%` }}
            />
          </div>
        ))}
      </div>
      <div className="mt-1 flex gap-0.5 text-xs text-slate-500" aria-hidden="true">
        {[0, 6, 12, 18].map((h) => (
          <span key={h} className="flex-1">
            {String(h).padStart(2, '0')}:00
          </span>
        ))}
      </div>
    </figure>
  );
}
