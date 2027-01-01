import React, { useCallback, useEffect, useState } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { CheckCircle2, Printer, QrCode, RefreshCw } from 'lucide-react';
import BookingSummary from '../../components/booking/BookingSummary';
import CountdownTimer from '../../components/ui/CountdownTimer';
import MockDataNotice from '../../components/ui/MockDataNotice';
import { useAuth } from '../../contexts/AuthContext';
import { BOOKING_IS_MOCK, bookingService } from '../../services/bookingService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { HOLD_MINUTES } from '../../utils/booking';
import { formatDateTime, formatVnd } from '../../utils/format';

const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';
const secondaryButton =
  'inline-flex items-center justify-center gap-2 rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60';
const POLL_MS = 3000; // GĐ4 thay bằng WebSocket

/** Mã QR cọc của một đơn tại chỗ; tự chuyển sang biên lai khi khách đã trả tiền. */
function DepositPanel({ bookingId, ownerId, onChanged }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const status = data?.booking.trang_thai;

  const run = useCallback(async (action) => {
    setBusy(true);
    setError('');
    try {
      const next = await action();
      if (next) setData(next);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Không thể kết nối cổng thanh toán VNPay. Vui lòng thử lại sau.'));
    } finally {
      setBusy(false);
    }
  }, []);

  const reload = useCallback(() => bookingService.getCounterBooking(ownerId, bookingId), [ownerId, bookingId]);
  const createQr = useCallback(() => bookingService.createDepositQr(ownerId, bookingId), [ownerId, bookingId]);

  useEffect(() => {
    // Mở lại đơn đang có mã thì dùng tiếp mã đó
    run(async () => {
      const current = await reload();
      const waiting = current.booking.trang_thai === 'CHO_THANH_TOAN_COC';
      return waiting && current.payment?.trang_thai !== 'CHO' ? createQr() : current;
    });
  }, [run, reload, createQr]);

  useEffect(() => {
    if (status !== 'CHO_THANH_TOAN_COC') {
      if (status) onChanged();
      return undefined;
    }
    const timer = window.setInterval(() => reload().then(setData).catch(() => {}), POLL_MS); // lỗi mạng thì thử ở lần sau
    return () => window.clearInterval(timer);
  }, [status, reload]);

  if (!data) return <div className={cardClass}>{error ? <p role="alert" className="text-sm text-rose-700">{error}</p> : <p className="text-sm text-slate-500">Đang tạo mã QR...</p>}</div>;

  const { booking, payment } = data;
  return (
    <section className={`${cardClass} space-y-5`} aria-label="Thanh toán cọc tại quầy">
      {status === 'DA_COC' ? (
        <div role="status" className="flex flex-col items-center gap-2 text-center">
          <CheckCircle2 className="h-14 w-14 text-emerald-600" />
          <h2 className="text-xl font-extrabold text-slate-900">Thanh toán cọc thành công!</h2>
          <p className="text-sm text-slate-600">
            Đã nhận {formatVnd(payment.so_tien)} lúc {formatDateTime(payment.thoi_diem_thanh_toan)}. Mã giao dịch: {payment.ma_vnpay}
          </p>
          <button type="button" onClick={() => window.print()} className={`${secondaryButton} print:hidden`}>
            <Printer className="h-4 w-4" />
            In biên lai cọc
          </button>
        </div>
      ) : status === 'DA_HUY' ? (
        <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-700">
          Mã QR đã hết hạn sau {HOLD_MINUTES} phút. Đơn đã hủy và khung giờ được mở lại. Vui lòng tạo đơn mới cho khách.
        </p>
      ) : (
        <div className="flex flex-col items-center gap-3 text-center">
          <h2 className="text-base font-bold text-slate-900">Mời khách quét mã để cọc {formatVnd(booking.tien_coc)}</h2>
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <QRCodeSVG value={payment.qr_text} size={208} level="M" title={`Mã QR cọc đơn ${booking.ma_dat_san}`} />
          </div>
          <CountdownTimer expiresAt={Date.parse(booking.het_han_giu_cho)} onExpire={() => run(reload)} label="Mã còn hiệu lực" />
          <p className="break-words text-xs text-slate-500">Nội dung chuyển khoản: {payment.ma_tham_chieu}</p>
          <div className="flex flex-wrap justify-center gap-2.5">
            <button type="button" disabled={busy} onClick={() => run(createQr)} className={secondaryButton}>
              <RefreshCw className="h-4 w-4" />
              Tạo lại mã QR
            </button>
            {BOOKING_IS_MOCK ? (
              <button type="button" disabled={busy} onClick={() => run(() => bookingService.simulateTransfer(ownerId, bookingId).then(reload))} className={secondaryButton}>
                Giả lập khách đã trả (chỉ bản mẫu)
              </button>
            ) : null}
          </div>
        </div>
      )}
      {error ? (
        <p role="alert" className="text-sm font-medium text-rose-700">
          {error}
        </p>
      ) : null}
      <BookingSummary booking={booking} />
    </section>
  );
}

/** Mã QR thanh toán cọc tại quầy (`UC-21`). Form tạo đơn tại chỗ (`UC-20`) làm ở GĐ4. */
export default function CounterDepositPage() {
  const { user } = useAuth();
  const [bookings, setBookings] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [error, setError] = useState('');
  const [creating, setCreating] = useState(false);

  const load = useCallback(
    () =>
      bookingService
        .listCounterHolding(user.id)
        .then(setBookings)
        .catch((err) => setError(getApiErrorMessage(err, 'Không tải được danh sách đơn. Vui lòng tải lại trang.'))),
    [user.id]
  );
  useEffect(() => {
    load();
  }, [load]);

  const createSample = async () => {
    setCreating(true);
    setError('');
    try {
      const booking = await bookingService.createSampleCounterBooking(user.id);
      await load();
      setSelectedId(booking.id);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Không tạo được đơn mẫu.'));
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="print:hidden">
        <h1 className="text-xl font-extrabold text-slate-900">Mã QR cọc tại quầy</h1>
        <p className="mt-1 text-sm text-slate-600">Khách đặt tại chỗ quét mã để cọc 50% trong {HOLD_MINUTES} phút. Form tạo đơn tại chỗ sẽ có ở giai đoạn 4.</p>
      </div>
      <div className="space-y-5 print:hidden">
        {BOOKING_IS_MOCK ? <MockDataNotice /> : null}
        {error ? (
          <p role="alert" className="text-sm font-medium text-rose-700">
            {error}
          </p>
        ) : null}
        <section className={cardClass}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-base font-bold text-slate-900">Đơn đang chờ cọc</h2>
            {BOOKING_IS_MOCK ? (
              <button type="button" disabled={creating} onClick={createSample} className={secondaryButton}>
                Tạo đơn mẫu
              </button>
            ) : null}
          </div>
          {!bookings ? (
            <p className="mt-3 text-sm text-slate-500">Đang tải...</p>
          ) : !bookings.length ? (
            <p className="mt-3 text-sm text-slate-600">Không có đơn nào đang chờ cọc.</p>
          ) : (
            <ul className="mt-3 divide-y divide-slate-100">
              {bookings.map((b) => (
                <li key={b.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                  <span className="min-w-0 break-words">
                    <strong className="block text-slate-900">{b.ten_khach}</strong>
                    <span className="text-slate-600">
                      {b.ma_dat_san} · {b.ten_san_con} · Cọc {formatVnd(b.tien_coc)}
                    </span>
                  </span>
                  <button type="button" aria-pressed={selectedId === b.id} onClick={() => setSelectedId(b.id)} className={secondaryButton}>
                    <QrCode className="h-4 w-4" />
                    Hiện mã QR
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
      {selectedId ? <DepositPanel key={selectedId} bookingId={selectedId} ownerId={user.id} onChanged={load} /> : null}
    </div>
  );
}
