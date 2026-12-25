import { TIME_OPTIONS } from '../constants/facility';

/** Quy tắc và nhãn dùng chung cho đặt sân, thanh toán (UC-06, 07, 08, 21, 27). */
export const MAX_ADVANCE_DAYS = 30; // BR-11
export const HOLD_MINUTES = 15; // BR-14

export const SLOT_STATUS = {
  TRONG: 'Còn trống',
  DANG_GIU: 'Đang giữ chỗ',
  DA_DAT: 'Đã đặt',
  DA_QUA: 'Đã qua giờ',
  BAO_TRI: 'Bảo trì',
};

export const BOOKING_STATUS = {
  CHO_THANH_TOAN_COC: { label: 'Chờ thanh toán cọc', variant: 'warning' },
  DA_COC: { label: 'Đã xác nhận', variant: 'success' },
  DANG_DIEN_RA: { label: 'Đang diễn ra', variant: 'info' },
  HOAN_THANH: { label: 'Hoàn thành', variant: 'neutral' },
  DA_HUY: { label: 'Đã hủy', variant: 'danger' },
};

export const PAYMENT_STATUS = {
  CHO: { label: 'Chờ thanh toán', variant: 'warning' },
  THANH_CONG: { label: 'Thành công', variant: 'success' },
  THAT_BAI: { label: 'Thất bại', variant: 'danger' },
};

export const PAYMENT_METHODS = { VNPAY: 'VNPay', VIETQR: 'VietQR', TIEN_MAT_TAI_QUAY: 'Tiền mặt tại quầy' };

export const REFUND_STATUS = {
  THAT_BAI: { label: 'Hoàn tiền thất bại', variant: 'danger' },
  CHO_HOAN_TIEN: { label: 'Chờ hoàn tiền', variant: 'warning' },
  THANH_CONG: { label: 'Hoàn tiền thành công', variant: 'success' },
};

export const REFUND_REASONS = {
  HUY_HOP_LE: 'Người chơi hủy trước 8 giờ',
  CHU_SAN_HUY: 'Chủ sân hủy',
  KEO_BI_HUY: 'Kèo bị hủy',
  KHIEU_NAI: 'Khiếu nại được chấp thuận',
};

/** Mã phản hồi VNPay thường gặp khi thanh toán. */
const VNPAY_ERRORS = {
  '07': 'Giao dịch bị nghi ngờ gian lận.',
  '09': 'Thẻ hoặc tài khoản chưa đăng ký Internet Banking.',
  10: 'Xác thực thông tin thẻ hoặc tài khoản sai quá 3 lần.',
  11: 'Đã hết hạn chờ thanh toán.',
  12: 'Thẻ hoặc tài khoản đang bị khóa.',
  13: 'Nhập sai mã xác thực OTP.',
  24: 'Bạn đã hủy giao dịch.',
  51: 'Tài khoản không đủ số dư.',
  65: 'Tài khoản đã vượt hạn mức giao dịch trong ngày.',
  75: 'Ngân hàng thanh toán đang bảo trì.',
  79: 'Nhập sai mật khẩu thanh toán quá số lần quy định.',
};
export const vnpayErrorText = (code) => VNPAY_ERRORS[code] || 'Giao dịch không thành công tại cổng thanh toán.';

/** Ngày dạng YYYY-MM-DD theo giờ Việt Nam, không phụ thuộc múi giờ của máy. */
export const vnDate = (value = Date.now()) =>
  new Date(value).toLocaleDateString('sv-SE', { timeZone: 'Asia/Ho_Chi_Minh' });
export const vnHour = (value) =>
  Number(new Date(value).toLocaleString('en-GB', { timeZone: 'Asia/Ho_Chi_Minh', hour: '2-digit', hourCycle: 'h23' }));

export function addDays(date, days) {
  const d = new Date(`${date}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

export const slotTime = (date, time) => new Date(`${date}T${time}:00+07:00`);
export const slotEnd = (time) => TIME_OPTIONS[TIME_OPTIONS.indexOf(time) + 1];

export const formatDay = (date) =>
  new Date(`${date}T00:00:00Z`).toLocaleDateString('vi-VN', {
    timeZone: 'UTC',
    weekday: 'long',
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  });

/** Kiểm tra ngày xem lịch; trả về ngày hợp lệ gần nhất kèm thông báo (UC-06 luồng 4a, 4b). */
export function checkBookingDate(date, today = vnDate()) {
  const last = addDays(today, MAX_ADVANCE_DAYS);
  if (date < today) return { date: today, message: 'Không thể xem hoặc đặt lịch cho ngày đã qua trong quá khứ.' };
  if (date > last) {
    return { date: last, message: `Hệ thống chỉ hỗ trợ xem và đặt lịch trước tối đa trong vòng ${MAX_ADVANCE_DAYS} ngày.` };
  }
  return { date, message: '' };
}

/** Gộp các khung 30 phút liền nhau: ['17:00','17:30','19:00'] → ['17:00–18:00', '19:00–19:30']. */
export function slotRanges(times) {
  const ranges = [];
  [...times].sort().forEach((time) => {
    const last = ranges[ranges.length - 1];
    if (last?.end === time) last.end = slotEnd(time);
    else ranges.push({ start: time, end: slotEnd(time) });
  });
  return ranges.map((r) => `${r.start}–${r.end}`);
}

export const sumPrice = (slots) => slots.reduce((total, s) => total + s.don_gia, 0);
