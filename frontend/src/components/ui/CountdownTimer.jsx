import React, { useEffect, useState } from 'react';
import { Clock } from 'lucide-react';

/**
 * Đồng hồ đếm ngược chuẩn (ví dụ giữ chỗ 15:00 cho UC-07, UC-20/21 hoặc đếm ngược khóa đăng nhập 15 phút).
 * Hỗ trợ truyền `expiresAt` (timestamp ms từ server) để F5 trang không bị reset sai thời gian.
 */
export default function CountdownTimer({ expiresAt, onExpire, label = 'Thời gian giữ chỗ' }) {
  const calcSeconds = () => Math.max(0, Math.ceil(((expiresAt || 0) - Date.now()) / 1000));
  const [secondsLeft, setSecondsLeft] = useState(calcSeconds);

  useEffect(() => {
    setSecondsLeft(calcSeconds());
    if (!expiresAt) return undefined;

    const interval = window.setInterval(() => {
      const next = calcSeconds();
      setSecondsLeft(next);
      if (next <= 0) {
        window.clearInterval(interval);
        onExpire?.();
      }
    }, 1000);

    return () => window.clearInterval(interval);
  }, [expiresAt]);

  const mins = String(Math.floor(secondsLeft / 60)).padStart(2, '0');
  const secs = String(secondsLeft % 60).padStart(2, '0');
  const isUrgent = secondsLeft <= 180;

  return (
    <div
      className={`inline-flex items-center gap-2 rounded-xl border px-3 py-1.5 text-xs font-semibold ${
        isUrgent
          ? 'border-rose-200 bg-rose-50 text-rose-700'
          : 'border-amber-200 bg-amber-50 text-amber-800'
      }`}
    >
      <Clock className="h-3.5 w-3.5" />
      <span>{label}:</span>
      <span className="font-mono text-sm font-bold">
        {mins}:{secs}
      </span>
    </div>
  );
}

