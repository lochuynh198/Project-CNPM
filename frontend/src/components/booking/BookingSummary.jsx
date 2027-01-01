import React from 'react';
import { formatDay, slotRanges } from '../../utils/booking';
import { formatVnd } from '../../utils/format';

/** Tóm tắt đơn đặt sân, dùng cho trang thanh toán, kết quả và mã QR tại quầy. */
export default function BookingSummary({ booking }) {
  const rows = [
    ['Mã đặt sân', booking.ma_dat_san],
    ...(booking.ten_khach ? [['Khách', `${booking.ten_khach} · ${booking.sdt_khach}`]] : []),
    ['Sân', `${booking.ten_co_so} · ${booking.ten_san_con}`],
    ['Địa chỉ', booking.dia_chi],
    ['Ngày', formatDay(booking.ngay)],
    ['Khung giờ', slotRanges(booking.khung_gio.map((k) => k.gio_bat_dau)).join(', ')],
    ['Tổng tiền', formatVnd(booking.tong_tien)],
    ['Tiền cọc 50%', formatVnd(booking.tien_coc)],
    ['Còn lại, trả tại sân', formatVnd(booking.tong_tien - booking.tien_coc)],
  ];
  return (
    <dl className="divide-y divide-slate-100 text-sm">
      {rows.map(([label, value]) => (
        <div key={label} className="flex justify-between gap-4 py-2">
          <dt className="shrink-0 text-slate-500">{label}</dt>
          <dd className="min-w-0 break-words text-right font-semibold text-slate-900">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
