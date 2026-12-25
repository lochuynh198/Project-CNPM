import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { CheckCircle2, Clock, XCircle } from 'lucide-react';
import BookingSummary from '../../components/booking/BookingSummary';
import CountdownTimer from '../../components/ui/CountdownTimer';
import MockDataNotice from '../../components/ui/MockDataNotice';
import { useAuth } from '../../contexts/AuthContext';
import { BOOKING_IS_MOCK, bookingService } from '../../services/bookingService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { HOLD_MINUTES, vnpayErrorText } from '../../utils/booking';
import { formatVnd } from '../../utils/format';

const POLL_MS = 2000;
const linkButton = 'inline-block rounded-xl px-4 py-2.5 text-sm font-semibold';

/**
 * Kết quả thanh toán cọc (`UC-08`), trang VNPay chuyển người dùng về (ReturnURL).
 * Chỉ tin trạng thái do máy chủ trả (cập nhật qua IPN), không tin mã kết quả trên thanh địa chỉ.
 */
export default function PaymentResultPage() {
  const [params] = useSearchParams();
  const ref = params.get('vnp_TxnRef') || '';
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let ignore = false;
    let timer;
    const load = async () => {
      try {
        const next = await bookingService.getPayment(user.id, ref);
        if (ignore) return;
        setData(next);
        if (next.payment.trang_thai === 'CHO') timer = window.setTimeout(load, POLL_MS);
      } catch (err) {
        if (!ignore) setError(getApiErrorMessage(err, 'Không tải được kết quả thanh toán. Vui lòng tải lại trang.'));
      }
    };
    load();
    return () => {
      ignore = true;
      window.clearTimeout(timer);
    };
  }, [ref, user.id, version]);

  if (error) {
    return (
      <div className="mx-auto max-w-2xl space-y-3 rounded-2xl border border-slate-200 bg-white p-5 text-sm">
        <p role="alert" className="font-medium text-rose-700">
          {error}
        </p>
        <Link to="/player/courts" className="font-semibold text-brand-700 hover:underline">
          Về trang tìm sân
        </Link>
      </div>
    );
  }
  if (!data) return <p className="text-sm text-slate-500">Đang tải...</p>;

  const { payment, booking } = data;
  const canRetry = payment.trang_thai === 'THAT_BAI' && booking.trang_thai === 'CHO_THANH_TOAN_COC';
  const paidByOther = payment.trang_thai === 'THAT_BAI' && booking.trang_thai === 'DA_COC';
  const view = {
    THANH_CONG: {
      icon: <CheckCircle2 className="h-12 w-12 text-emerald-600" />,
      title: 'Đặt sân thành công',
      text: `Đã nhận tiền cọc. Vui lòng thanh toán ${formatVnd(booking.tong_tien - booking.tien_coc)} còn lại tại quầy khi đến sân.`,
    },
    CHO: {
      icon: <Clock className="h-12 w-12 text-amber-600" />,
      title: 'Đang chờ VNPay xác nhận',
      text: 'Trang sẽ tự cập nhật khi có kết quả. Nếu bạn đã bị trừ tiền, vui lòng không thanh toán lại.',
    },
    THAT_BAI: {
      icon: <XCircle className="h-12 w-12 text-rose-600" />,
      title: 'Thanh toán không thành công',
      text: vnpayErrorText(payment.ma_phan_hoi),
    },
  }[payment.trang_thai];

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      {BOOKING_IS_MOCK ? <MockDataNotice /> : null}
      <section className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div role="status" className="flex flex-col items-center gap-2 text-center">
          {view.icon}
          <h1 className="text-xl font-extrabold text-slate-900">{view.title}</h1>
          <p className="text-sm text-slate-600">{view.text}</p>
          {canRetry ? <CountdownTimer expiresAt={Date.parse(booking.het_han_giu_cho)} onExpire={() => setVersion((v) => v + 1)} /> : null}
          {booking.trang_thai === 'DA_HUY' ? (
            <p className="text-sm font-medium text-rose-700">Đã hết thời hạn {HOLD_MINUTES} phút giữ chỗ nên đơn đã bị hủy. Vui lòng đặt lại.</p>
          ) : null}
          {paidByOther ? <p className="text-sm font-medium text-emerald-700">Đơn này đã được cọc bằng một giao dịch khác.</p> : null}
        </div>
        <BookingSummary booking={booking} />
        {payment.ma_vnpay ? <p className="text-xs text-slate-500">Mã giao dịch VNPay: {payment.ma_vnpay}</p> : null}
        <div className="flex flex-wrap gap-2.5">
          {canRetry ? (
            <Link to={`/player/payment/${booking.id}`} className={`${linkButton} bg-brand-700 text-white hover:bg-brand-800`}>
              Thanh toán lại
            </Link>
          ) : null}
          <Link to={`/player/courts/${booking.id_co_so}/booking`} className={`${linkButton} border border-slate-300 text-slate-700 hover:bg-slate-50`}>
            Xem lịch sân
          </Link>
        </div>
      </section>
    </div>
  );
}
