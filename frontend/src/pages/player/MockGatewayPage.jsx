import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import { bookingService } from '../../services/bookingService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { formatVnd } from '../../utils/format';

const OUTCOMES = [
  ['00', 'Thanh toán thành công', 'bg-brand-700 text-white hover:bg-brand-800'],
  ['51', 'Thất bại: không đủ số dư', 'border border-slate-300 text-slate-700 hover:bg-slate-50'],
  ['24', 'Khách hủy giao dịch', 'border border-slate-300 text-slate-700 hover:bg-slate-50'],
];

/** Thay cho trang VNPay Sandbox khi chưa có API; xóa trang này khi nối UC-08 thật. */
export default function MockGatewayPage() {
  const { ref } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [payment, setPayment] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    bookingService
      .getPayment(user.id, ref)
      .then((data) => setPayment(data.payment))
      .catch((err) => setError(getApiErrorMessage(err, 'Không tìm thấy giao dịch.')));
  }, [ref, user.id]);

  const finish = async (code) => {
    setBusy(true);
    try {
      const result = await bookingService.simulatePayment(user.id, ref, code);
      navigate(`/player/payment/result?vnp_TxnRef=${encodeURIComponent(ref)}&vnp_ResponseCode=${result}`, { replace: true });
    } catch (err) {
      setBusy(false);
      setError(getApiErrorMessage(err, 'Không xử lý được giao dịch.'));
    }
  };

  return (
    <div className="mx-auto max-w-md space-y-4 rounded-2xl border-2 border-dashed border-slate-300 bg-white p-6">
      <h1 className="text-lg font-extrabold text-slate-900">Cổng thanh toán giả lập</h1>
      <p className="text-sm text-slate-600">
        Trang này chỉ để chạy thử, không phải VNPay và không trừ tiền. Khi có API, bạn sẽ được chuyển sang VNPay Sandbox.
      </p>
      {error ? (
        <p role="alert" className="text-sm font-medium text-rose-700">
          {error}
        </p>
      ) : null}
      {payment ? (
        <>
          <p className="break-words text-sm text-slate-700">
            Giao dịch {payment.ma_tham_chieu}: <strong>{formatVnd(payment.so_tien)}</strong>
          </p>
          <div className="space-y-2.5">
            {OUTCOMES.map(([code, label, style]) => (
              <button key={code} type="button" disabled={busy} onClick={() => finish(code)} className={`w-full rounded-xl px-4 py-2.5 text-sm font-semibold disabled:opacity-60 ${style}`}>
                {label}
              </button>
            ))}
          </div>
        </>
      ) : null}
    </div>
  );
}
