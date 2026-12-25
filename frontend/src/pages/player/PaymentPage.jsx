import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { CreditCard } from 'lucide-react';
import BookingSummary from '../../components/booking/BookingSummary';
import Badge from '../../components/ui/Badge';
import CountdownTimer from '../../components/ui/CountdownTimer';
import MockDataNotice from '../../components/ui/MockDataNotice';
import { useAuth } from '../../contexts/AuthContext';
import { BOOKING_IS_MOCK, bookingService } from '../../services/bookingService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { BOOKING_STATUS, HOLD_MINUTES } from '../../utils/booking';
import { formatVnd } from '../../utils/format';

const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';

/** Xác nhận đơn và thanh toán cọc 50% trong thời gian giữ chỗ (`UC-07` bước 6, `UC-08`). */
export default function PaymentPage() {
  const { bookingId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [booking, setBooking] = useState(null);
  const [error, setError] = useState('');
  const [paying, setPaying] = useState(false);

  const load = useCallback(
    () =>
      bookingService
        .getBooking(user.id, Number(bookingId))
        .then(setBooking)
        .catch((err) => setError(getApiErrorMessage(err, 'Không tải được đơn đặt sân. Vui lòng thử lại sau.'))),
    [bookingId, user.id]
  );

  useEffect(() => {
    load();
    window.addEventListener('focus', load);
    return () => window.removeEventListener('focus', load);
  }, [load]);

  const handlePay = async () => {
    setPaying(true);
    setError('');
    try {
      const { payment_url: url } = await bookingService.createPayment(user.id, booking.id);
      if (url.startsWith('/')) navigate(url);
      else window.location.assign(url);
    } catch (err) {
      setPaying(false);
      await load();
      setError(getApiErrorMessage(err, 'Không thể kết nối cổng thanh toán VNPay. Vui lòng thử lại sau.'));
    }
  };

  const status = booking && BOOKING_STATUS[booking.trang_thai];
  const waiting = booking?.trang_thai === 'CHO_THANH_TOAN_COC';
  const expired = booking?.trang_thai === 'DA_HUY' && booking.huy_boi === 'HE_THONG';

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <h1 className="text-xl font-extrabold text-slate-900">Thanh toán cọc</h1>
      {BOOKING_IS_MOCK ? <MockDataNotice /> : null}
      {error && !expired ? (
        <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-700">
          {error}
        </p>
      ) : null}
      {!booking ? (
        error ? null : <p className="text-sm text-slate-500">Đang tải...</p>
      ) : (
        <section className={`${cardClass} space-y-4`}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Badge variant={status.variant}>{status.label}</Badge>
            {waiting ? <CountdownTimer expiresAt={Date.parse(booking.het_han_giu_cho)} onExpire={load} /> : null}
          </div>
          {expired ? (
            <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-700">
              Đã hết thời hạn {HOLD_MINUTES} phút giữ chỗ. Đơn đặt sân đã tự động bị hủy. Vui lòng thực hiện đặt lại.
            </p>
          ) : null}
          <BookingSummary booking={booking} />
          {waiting ? (
            <>
              <button
                type="button"
                disabled={paying}
                onClick={handlePay}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-700 px-4 py-3 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-60"
              >
                <CreditCard className="h-4 w-4" />
                {paying ? 'Đang chuyển sang VNPay...' : `Thanh toán cọc ${formatVnd(booking.tien_coc)} qua VNPay`}
              </button>
              <p className="text-xs text-slate-500">Quá thời gian giữ chỗ mà chưa thanh toán, đơn sẽ tự hủy và khung giờ mở lại cho người khác.</p>
            </>
          ) : (
            <Link to={`/player/courts/${booking.id_co_so}/booking`} className="inline-block text-sm font-semibold text-brand-700 hover:underline">
              Xem lịch trống của sân này
            </Link>
          )}
        </section>
      )}
    </div>
  );
}
