import React, { useCallback, useEffect, useState } from 'react';
import { RefreshCw, Search } from 'lucide-react';
import HourlyBarChart from '../../components/HourlyBarChart';
import Badge from '../../components/ui/Badge';
import FileUploader from '../../components/ui/FileUploader';
import MockDataNotice from '../../components/ui/MockDataNotice';
import Modal from '../../components/ui/Modal';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import { TRANSACTION_IS_MOCK, transactionService } from '../../services/transactionService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { PAYMENT_METHODS, PAYMENT_STATUS, REFUND_REASONS, REFUND_STATUS, vnDate, vnHour, vnpayErrorText } from '../../utils/booking';
import { formatDateTime, formatVnd, normalizeText } from '../../utils/format';

const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';
const buttonClass = 'rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50';
const primaryClass = 'rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-50';
const inputClass = 'rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm';
const REFUND_CHANNELS = { VNPAY: 'VNPay', CHUYEN_KHOAN_THU_CONG: 'Chuyển khoản thủ công' };
const sum = (items) => items.reduce((total, x) => total + x.so_tien, 0);

function DayOverview({ payments, refunds }) {
  const today = vnDate();
  const [day, setDay] = useState(today);
  const ofDay = payments.filter((g) => g.loai === 'COC' && vnDate(g.ngay_tao) === day);
  const paid = ofDay.filter((g) => g.trang_thai === 'THANH_CONG');
  const finished = ofDay.filter((g) => g.trang_thai !== 'CHO');
  const collected = sum(paid);
  const refunded = sum(refunds.filter((r) => r.trang_thai === 'THANH_CONG' && vnDate(r.thoi_diem_hoan) === day));
  const hourly = Array(24).fill(0);
  paid.forEach((g) => {
    hourly[vnHour(g.thoi_diem_thanh_toan)] += g.so_tien;
  });
  const tiles = [
    ['Tiền cọc thu được', formatVnd(collected)],
    ['Đã hoàn trả', formatVnd(refunded)],
    ['Thực thu sau hoàn tiền', formatVnd(collected - refunded)],
    ['Thanh toán thành công', finished.length ? `${Math.round((paid.length / finished.length) * 100)}% (${paid.length}/${finished.length})` : 'Chưa có'],
  ];
  return (
    <section className={cardClass}>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-base font-bold text-slate-900">Tổng quan trong ngày</h2>
        <label className="flex items-center gap-2 text-sm text-slate-700">
          Ngày
          <input type="date" max={today} value={day} onChange={(e) => e.target.value && setDay(e.target.value)} className={inputClass} />
        </label>
      </div>
      <dl className="mb-5 grid grid-cols-2 gap-3 lg:grid-cols-4">
        {tiles.map(([label, value]) => (
          <div key={label} className="rounded-xl bg-slate-50 p-3">
            <dt className="text-xs text-slate-600">{label}</dt>
            <dd className="mt-1 text-lg font-extrabold text-slate-900">{value}</dd>
          </div>
        ))}
      </dl>
      <h3 className="text-sm font-bold text-slate-900">Tiền cọc theo giờ</h3>
      <HourlyBarChart values={hourly} />
    </section>
  );
}

/** Hồ sơ đối soát một lệnh hoàn tiền: truy vấn, gửi lại hoặc xác nhận hoàn thủ công. */
function RefundModal({ refund, onClose, onUpdated }) {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [queried, setQueried] = useState(false);
  const [message, setMessage] = useState(null);
  const [manual, setManual] = useState(false);
  const [receipt, setReceipt] = useState([]);
  const [receiptError, setReceiptError] = useState('');
  const [busy, setBusy] = useState(false);
  const status = REFUND_STATUS[refund.trang_thai];
  const failed = refund.trang_thai === 'THAT_BAI';

  const run = async (action) => {
    setBusy(true);
    setMessage(null);
    try {
      await action();
    } catch (err) {
      setMessage({ error: true, text: getApiErrorMessage(err, 'Không thể kết nối VNPay. Vui lòng thử lại sau.') });
    } finally {
      setBusy(false);
    }
  };
  const handleQuery = () =>
    run(async () => {
      const result = await transactionService.queryRefund(refund.id, user.ho_ten);
      setQueried(true);
      setMessage({ text: result.message });
      onUpdated(result.refund);
    });
  const handleRetry = () =>
    run(async () => {
      const result = await transactionService.retryRefund(refund.id, user.ho_ten);
      onUpdated(result.refund);
      if (result.ok) showToast('Xử lý hoàn tiền thành công', refund.ma_dat_san);
      else {
        setMessage({
          error: true,
          text: 'Lệnh hoàn tiền qua API thất bại. Đề nghị chuyển sang phương án hoàn tiền thủ công hoặc liên hệ hỗ trợ kỹ thuật VNPay.',
        });
      }
    });
  const handleManual = () => {
    if (!receipt.length) {
      setReceiptError('Vui lòng tải lên ảnh biên lai chuyển khoản.');
      return;
    }
    run(async () => {
      const result = await transactionService.confirmManualRefund(refund.id, user.ho_ten, receipt[0]);
      setManual(false);
      onUpdated(result.refund);
      showToast('Xử lý hoàn tiền thành công', `${refund.ma_dat_san} · Hoàn thủ công`);
    });
  };

  const info = [
    ['Khách', `${refund.ten_khach} · ${refund.sdt_khach}`],
    ['Số tiền cần hoàn', formatVnd(refund.so_tien)],
    ['Lý do', REFUND_REASONS[refund.ly_do]],
    ['Mã giao dịch gốc', refund.ma_vnpay_goc],
    ['Kênh hoàn', REFUND_CHANNELS[refund.kenh]],
    ...(refund.ma_loi ? [['Lỗi từ VNPay', `${refund.ma_loi}: ${refund.mo_ta_loi}`]] : []),
    ...(refund.thoi_diem_hoan ? [['Hoàn lúc', formatDateTime(refund.thoi_diem_hoan)]] : []),
    ...(refund.bien_lai ? [['Biên lai', refund.bien_lai]] : []),
  ];
  return (
    <Modal isOpen onClose={onClose} title={`Đối soát hoàn tiền ${refund.ma_dat_san}`} maxWidth="max-w-2xl">
      <div className="space-y-5">
        <Badge variant={status.variant}>{status.label}</Badge>
        <dl className="grid gap-3 text-sm sm:grid-cols-2">
          {info.map(([label, value]) => (
            <div key={label}>
              <dt className="text-xs text-slate-500">{label}</dt>
              <dd className="break-words font-medium text-slate-900">{value}</dd>
            </div>
          ))}
        </dl>
        {refund.trang_thai !== 'THANH_CONG' ? (
          <div className="space-y-3 rounded-xl bg-slate-50 p-4">
            <div className="flex flex-wrap gap-2.5">
              <button type="button" disabled={busy} onClick={handleQuery} className={queried ? buttonClass : primaryClass}>
                Truy vấn trạng thái VNPay
              </button>
              {failed ? (
                <>
                  <button type="button" disabled={busy || !queried} onClick={handleRetry} className={queried ? primaryClass : buttonClass}>
                    Gửi lại lệnh hoàn
                  </button>
                  <button type="button" disabled={busy || !queried} onClick={() => setManual(true)} className={buttonClass}>
                    Hoàn tiền thủ công
                  </button>
                </>
              ) : null}
            </div>
            {failed && !queried ? <p className="text-xs text-slate-600">Cần truy vấn trước để chắc chắn tiền chưa được hoàn, tránh hoàn hai lần.</p> : null}
          </div>
        ) : null}
        {message ? (
          <p role={message.error ? 'alert' : 'status'} className={`text-sm font-medium ${message.error ? 'text-rose-700' : 'text-slate-800'}`}>
            {message.text}
          </p>
        ) : null}
        {manual && failed ? (
          <div className="space-y-3 rounded-xl border border-slate-200 p-4">
            <p className="text-sm text-slate-700">
              Chuyển khoản {formatVnd(refund.so_tien)} cho khách ngoài hệ thống, sau đó tải ảnh biên lai lên đây.
            </p>
            <FileUploader
              id="refund-receipt"
              label="Biên lai chuyển khoản"
              required
              multiple={false}
              files={receipt}
              error={receiptError}
              onChange={(files) => {
                setReceipt(files);
                setReceiptError('');
              }}
            />
            <button type="button" disabled={busy} onClick={handleManual} className={primaryClass}>
              Xác nhận đã hoàn tiền thủ công
            </button>
          </div>
        ) : null}
        <div>
          <h4 className="text-sm font-bold text-slate-900">Nhật ký xử lý</h4>
          <ol className="mt-2 space-y-2 text-sm">
            {refund.nhat_ky.map((log, i) => (
              <li key={i} className="break-words border-l-2 border-slate-200 pl-3 text-slate-700">
                <span className="block text-xs text-slate-500">{formatDateTime(log.thoi_diem)}</span>
                {log.noi_dung}
              </li>
            ))}
          </ol>
        </div>
      </div>
    </Modal>
  );
}

function RefundList({ refunds, onOpen }) {
  if (!refunds.length) return <p className="py-4 text-sm text-slate-600">Không có lệnh hoàn tiền phù hợp.</p>;
  return (
    <ul className="divide-y divide-slate-100">
      {refunds.map((r) => (
        <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
          <div className="min-w-0">
            <p className="break-words font-bold text-slate-900">
              {r.ma_dat_san} · {formatVnd(r.so_tien)}
            </p>
            <p className="text-slate-600">
              {r.ten_khach} · {r.sdt_khach} · {formatDateTime(r.thoi_diem_hoan || r.ngay_tao)}
            </p>
            {r.ma_loi ? (
              <p className="break-words text-rose-700">
                {r.ma_loi}: {r.mo_ta_loi}
              </p>
            ) : null}
          </div>
          <button type="button" onClick={() => onOpen(r.id)} className={buttonClass}>
            Xem đối soát
          </button>
        </li>
      ))}
    </ul>
  );
}

function PaymentTable({ payments }) {
  if (!payments.length) return <p className="py-4 text-sm text-slate-600">Không có giao dịch phù hợp.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[46rem] text-left text-sm">
        <thead className="text-xs text-slate-500">
          <tr>
            {['Thời gian', 'Mã đặt sân', 'Khách', 'Phương thức', 'Mã VNPay', 'Trạng thái'].map((h) => (
              <th key={h} scope="col" className="py-2 pr-3">
                {h}
              </th>
            ))}
            <th scope="col" className="py-2 text-right">
              Số tiền
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 text-slate-700">
          {payments.map((g) => (
            <tr key={g.id}>
              <td className="whitespace-nowrap py-2 pr-3">{formatDateTime(g.ngay_tao)}</td>
              <td className="whitespace-nowrap py-2 pr-3 font-semibold">{g.ma_dat_san}</td>
              <td className="py-2 pr-3">{g.ten_khach}</td>
              <td className="py-2 pr-3">{PAYMENT_METHODS[g.phuong_thuc]}</td>
              <td className="py-2 pr-3">{g.ma_vnpay || '—'}</td>
              <td className="py-2 pr-3">
                <Badge variant={PAYMENT_STATUS[g.trang_thai].variant}>{PAYMENT_STATUS[g.trang_thai].label}</Badge>
                {g.trang_thai === 'THAT_BAI' ? <span className="mt-0.5 block text-xs text-slate-500">{vnpayErrorText(g.ma_phan_hoi)}</span> : null}
              </td>
              <td className="whitespace-nowrap py-2 text-right font-semibold">{formatVnd(g.so_tien)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Giám sát giao dịch và hoàn tiền (`UC-27`, theo dõi kết quả của `UC-11`). */
export default function TransactionsPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [tab, setTab] = useState('THAT_BAI');
  const [keyword, setKeyword] = useState('');
  const [paymentStatus, setPaymentStatus] = useState('');
  const [openId, setOpenId] = useState(null);

  const load = useCallback(() => {
    setError('');
    return transactionService
      .list()
      .then(setData)
      .catch((err) => setError(getApiErrorMessage(err, 'Không tải được giao dịch. Vui lòng thử lại sau.')));
  }, []);
  useEffect(() => {
    load();
  }, [load]);

  const matches = (x) =>
    normalizeText([x.ma_dat_san, x.ten_khach, x.sdt_khach, x.ma_vnpay, x.ma_vnpay_goc].join(' ')).includes(normalizeText(keyword));
  const opened = data?.hoan_tien.find((r) => r.id === openId);
  const tabs = [...Object.entries(REFUND_STATUS).map(([id, s]) => [id, s.label]), ['GIAO_DICH', 'Tất cả giao dịch']];
  const countOf = (id) => (id === 'GIAO_DICH' ? data.giao_dich.length : data.hoan_tien.filter((r) => r.trang_thai === id).length);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-extrabold text-slate-900">Giao dịch và hoàn tiền</h1>
          <p className="mt-1 text-sm text-slate-600">Theo dõi tiền cọc qua VNPay và xử lý các lệnh hoàn tiền bị lỗi.</p>
        </div>
        <button type="button" onClick={load} className={`${buttonClass} inline-flex items-center gap-2`}>
          <RefreshCw className="h-4 w-4" />
          Làm mới
        </button>
      </div>
      {TRANSACTION_IS_MOCK ? <MockDataNotice /> : null}
      {error ? (
        <p role="alert" className={`${cardClass} text-sm text-rose-700`}>
          {error}
        </p>
      ) : null}
      {!data ? (
        error ? null : <p className="text-sm text-slate-500">Đang tải...</p>
      ) : (
        <>
          <DayOverview payments={data.giao_dich} refunds={data.hoan_tien} />
          <section className={cardClass}>
            <div className="flex flex-wrap gap-2" role="group" aria-label="Danh mục">
              {tabs.map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  aria-pressed={tab === id}
                  onClick={() => setTab(id)}
                  className={`rounded-xl border px-3 py-2 text-xs font-semibold ${
                    tab === id ? 'border-brand-700 bg-brand-700 text-white' : 'border-slate-300 text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  {label} ({countOf(id)})
                </button>
              ))}
            </div>
            <div className="my-4 flex flex-wrap gap-2.5">
              <label className="relative min-w-0 flex-1 basis-60">
                <span className="sr-only">Tìm giao dịch</span>
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input value={keyword} onChange={(e) => setKeyword(e.target.value)} placeholder="Mã đặt sân, tên, SĐT hoặc mã VNPay" className={`${inputClass} w-full pl-9`} />
              </label>
              {tab === 'GIAO_DICH' ? (
                <select aria-label="Trạng thái giao dịch" value={paymentStatus} onChange={(e) => setPaymentStatus(e.target.value)} className={inputClass}>
                  <option value="">Mọi trạng thái</option>
                  {Object.entries(PAYMENT_STATUS).map(([id, s]) => (
                    <option key={id} value={id}>
                      {s.label}
                    </option>
                  ))}
                </select>
              ) : null}
            </div>
            {tab === 'GIAO_DICH' ? (
              <PaymentTable payments={data.giao_dich.filter((g) => matches(g) && (!paymentStatus || g.trang_thai === paymentStatus))} />
            ) : (
              <RefundList refunds={data.hoan_tien.filter((r) => r.trang_thai === tab && matches(r))} onOpen={setOpenId} />
            )}
          </section>
        </>
      )}
      {opened ? (
        <RefundModal
          key={opened.id}
          refund={opened}
          onClose={() => setOpenId(null)}
          onUpdated={(updated) => setData((prev) => ({ ...prev, hoan_tien: prev.hoan_tien.map((r) => (r.id === updated.id ? updated : r)) }))}
        />
      ) : null}
    </div>
  );
}
