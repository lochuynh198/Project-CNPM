import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, ChevronLeft, ChevronRight } from 'lucide-react';
import ScheduleGrid from '../../components/booking/ScheduleGrid';
import MockDataNotice from '../../components/ui/MockDataNotice';
import { useAuth } from '../../contexts/AuthContext';
import { BOOKING_IS_MOCK, bookingService } from '../../services/bookingService';
import { facilityService } from '../../services/facilityService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { addDays, checkBookingDate, formatDay, HOLD_MINUTES, MAX_ADVANCE_DAYS, slotRanges, sumPrice, vnDate } from '../../utils/booking';
import { formatVnd } from '../../utils/format';
import { DAY_TYPES } from '../../utils/pricing';

const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';
const dayButton = 'rounded-xl border border-slate-300 p-2.5 text-slate-700 hover:bg-slate-50 disabled:opacity-40';
const REFRESH_MS = 15000; // GĐ4 thay bằng WebSocket
const EMPTY = { courtId: null, times: [] };

/** Xem lịch trống, chọn khung giờ và giữ chỗ (`UC-06`, `UC-07`). */
export default function BookingPage() {
  const { courtId } = useParams();
  const facilityId = Number(courtId);
  const { user } = useAuth();
  const navigate = useNavigate();
  const today = vnDate();

  const [facility, setFacility] = useState(null);
  const [date, setDate] = useState(today);
  const [dateDraft, setDateDraft] = useState(today);
  const [schedule, setSchedule] = useState(null);
  const [selection, setSelection] = useState(EMPTY);
  const [holding, setHolding] = useState([]);
  const [pageError, setPageError] = useState('');
  const [loadError, setLoadError] = useState('');
  const [notice, setNotice] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const requestRef = useRef(0);

  useEffect(() => {
    let ignore = false;
    facilityService
      .getActive(facilityId)
      .then((f) => !ignore && setFacility(f))
      .catch((err) => !ignore && setPageError(getApiErrorMessage(err, 'Không tải được thông tin sân. Vui lòng thử lại sau.')));
    bookingService
      .listHolding(user.id)
      .then((list) => !ignore && setHolding(list))
      .catch(() => {}); // chỉ là lời nhắc, lỗi thì bỏ qua
    return () => {
      ignore = true;
    };
  }, [facilityId, user.id]);

  /** Tải lịch của ngày đang chọn; bỏ kết quả cũ nếu người dùng đã đổi ngày. */
  const refresh = useCallback(async () => {
    const request = ++requestRef.current;
    try {
      const next = await bookingService.getSchedule(facilityId, date);
      if (request !== requestRef.current) return;
      setSchedule(next);
      setLoadError('');
    } catch (err) {
      if (request !== requestRef.current) return;
      setSchedule(null);
      setLoadError(getApiErrorMessage(err, 'Không thể tải dữ liệu lịch sân vào lúc này. Vui lòng thử lại sau ít phút.'));
    }
  }, [facilityId, date]);

  useEffect(() => {
    setSchedule(null);
    refresh();
    const timer = window.setInterval(refresh, REFRESH_MS);
    window.addEventListener('focus', refresh);
    return () => {
      requestRef.current += 1;
      window.clearInterval(timer);
      window.removeEventListener('focus', refresh);
    };
  }, [refresh]);

  // Khung đang chọn mà vừa bị người khác lấy thì bỏ khỏi lựa chọn
  useEffect(() => {
    if (!schedule || !selection.times.length) return;
    const slots = schedule.san_con.find((c) => c.id === selection.courtId)?.khung_gio ?? [];
    const free = selection.times.filter((t) => slots.some((k) => k.gio_bat_dau === t && k.trang_thai === 'TRONG'));
    if (free.length === selection.times.length) return;
    setSelection({ courtId: selection.courtId, times: free });
    setNotice('Một số khung giờ bạn chọn không còn trống nên đã được bỏ ra.');
  }, [schedule]);

  const changeDate = (value) => {
    setDateDraft(value);
    if (!value || Number(value.slice(0, 4)) < 1000) return; // đang gõ dở năm
    const checked = checkBookingDate(value);
    setNotice(checked.message);
    setDateDraft(checked.date);
    if (checked.date !== date) {
      setDate(checked.date);
      setSelection(EMPTY);
    }
  };

  const toggle = (id, time) => {
    if (selection.times.length && selection.courtId !== id) {
      setNotice('Mỗi đơn chỉ đặt trên một sân con nên lựa chọn trước đã được thay thế.');
      setSelection({ courtId: id, times: [time] });
      return;
    }
    setNotice('');
    const times = selection.times.includes(time) ? selection.times.filter((t) => t !== time) : [...selection.times, time];
    setSelection({ courtId: id, times });
  };

  const handleHold = async () => {
    setSubmitting(true);
    try {
      const booking = await bookingService.hold(user.id, { facilityId, courtId: selection.courtId, date, times: selection.times });
      navigate(`/player/payment/${booking.id}`);
    } catch (err) {
      setSubmitting(false);
      if ((err?.response?.status ?? err?.status) === 409) setSelection(EMPTY); // đã có người lấy chỗ, chọn lại từ đầu
      await refresh();
      setNotice(getApiErrorMessage(err, 'Hệ thống đang bận xử lý giữ chỗ, vui lòng thử lại sau ít giây.'));
    }
  };

  const backLink = (
    <Link to={pageError ? '/player/courts' : `/player/courts/${facilityId}`} className="inline-flex items-center gap-1.5 text-sm font-semibold text-brand-700 hover:underline">
      <ArrowLeft className="h-4 w-4" />
      {pageError ? 'Về trang tìm sân' : 'Về trang chi tiết sân'}
    </Link>
  );
  if (pageError) {
    return (
      <div className="space-y-4">
        {backLink}
        <p role="alert" className={`${cardClass} text-sm text-rose-700`}>
          {pageError}
        </p>
      </div>
    );
  }
  if (!facility) return <p className="text-sm text-slate-500">Đang tải...</p>;

  const court = schedule?.san_con.find((c) => c.id === selection.courtId);
  const picked = court?.khung_gio.filter((k) => selection.times.includes(k.gio_bat_dau)) ?? [];
  const total = sumPrice(picked);
  const lastDate = addDays(today, MAX_ADVANCE_DAYS);

  let body;
  if (loadError) {
    body = (
      <div role="alert" className="space-y-3 text-sm text-rose-700">
        <p>{loadError}</p>
        <button type="button" onClick={refresh} className="rounded-xl border border-slate-300 px-3 py-2 font-semibold text-slate-700 hover:bg-slate-50">
          Thử lại
        </button>
      </div>
    );
  } else if (!schedule) {
    body = <p className="text-sm text-slate-500">Đang tải lịch sân...</p>;
  } else if (!schedule.co_bang_gia) {
    body = <p className="text-sm text-slate-600">Chủ sân chưa thiết lập bảng giá nên chưa thể đặt sân trực tuyến.</p>;
  } else if (!schedule.san_con.some((c) => c.trang_thai === 'HOAT_DONG')) {
    body = <p className="text-sm text-slate-600">Tất cả sân con đang bảo trì. Vui lòng chọn cụm sân khác.</p>;
  } else {
    body = <ScheduleGrid courts={schedule.san_con} selectedCourtId={selection.courtId} selectedTimes={selection.times} onToggle={toggle} />;
  }

  return (
    <div className="space-y-5">
      {backLink}
      {BOOKING_IS_MOCK ? <MockDataNotice /> : null}
      <div>
        <h1 className="break-words text-xl font-extrabold text-slate-900">Lịch trống: {facility.ten}</h1>
        <p className="mt-1 text-sm text-slate-600">Giá ghi trong ô là giá cho 30 phút.</p>
      </div>

      {holding.map((b) => (
        <p key={b.id} className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2.5 text-sm text-amber-900">
          Bạn đang giữ chỗ đơn {b.ma_dat_san}.{' '}
          <Link to={`/player/payment/${b.id}`} className="font-bold underline">
            Tiếp tục thanh toán cọc
          </Link>
        </p>
      ))}

      <section className={cardClass}>
        <div className="mb-4 flex flex-wrap items-end gap-2">
          <button type="button" aria-label="Ngày trước" disabled={date <= today} onClick={() => changeDate(addDays(date, -1))} className={dayButton}>
            <ChevronLeft className="h-4 w-4" />
          </button>
          <div>
            <label htmlFor="booking-date" className="mb-1.5 block text-xs font-semibold text-slate-700">
              Ngày chơi
            </label>
            <input
              id="booking-date"
              type="date"
              min={today}
              max={lastDate}
              value={dateDraft}
              onChange={(e) => changeDate(e.target.value)}
              onBlur={() => setDateDraft(date)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <button type="button" aria-label="Ngày sau" disabled={date >= lastDate} onClick={() => changeDate(addDays(date, 1))} className={dayButton}>
            <ChevronRight className="h-4 w-4" />
          </button>
          <p className="w-full text-sm text-slate-600 sm:w-auto sm:pb-2">
            <span className="first-letter:uppercase">{formatDay(date)}</span>
            {schedule ? ` · Giá ${DAY_TYPES[schedule.loai_ngay].toLowerCase()}` : ''}
          </p>
        </div>
        <div role="status">
          {notice ? <p className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2.5 text-sm text-amber-900">{notice}</p> : null}
        </div>
        {body}
      </section>

      <section className="sticky bottom-3 z-20 flex items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-3 shadow-lg sm:p-5" aria-label="Lựa chọn của bạn">
        {picked.length ? (
          <div className="min-w-0 text-sm">
            <p className="break-words font-bold text-slate-900">
              {court.ten} · {slotRanges(selection.times).join(', ')}
            </p>
            <p className="mt-0.5 text-slate-600">
              Tổng {formatVnd(total)} · Cọc 50% <strong className="text-brand-800">{formatVnd(total / 2)}</strong>
            </p>
          </div>
        ) : (
          <p className="text-sm text-slate-600">Chọn các ô còn trống trên cùng một sân con.</p>
        )}
        <div className="shrink-0">
          <button
            type="button"
            disabled={!picked.length || submitting}
            onClick={handleHold}
            className="rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-50"
          >
            {submitting ? 'Đang giữ chỗ...' : 'Tiến hành đặt sân'}
          </button>
          <p className="mt-1 text-center text-xs text-slate-500">Giữ chỗ trong {HOLD_MINUTES} phút</p>
        </div>
      </section>
    </div>
  );
}
