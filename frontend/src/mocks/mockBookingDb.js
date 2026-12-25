import { TIME_OPTIONS } from '../constants/facility';
import { addDays, checkBookingDate, HOLD_MINUTES, slotEnd, slotTime, sumPrice, vnDate } from '../utils/booking';
import { currentPriceRows, slotPrice } from '../utils/pricing';
import { mockFacilityApi } from './mockFacilityDb';

/** Dữ liệu mẫu cho UC-06, 07, 08, 21; tên trường khớp các bảng `dat_san`, `khung_gio_dat`, `giao_dich`. */
const MOCK_DB_KEY = 'bc_mock_booking_db_v1';
const HOLIDAYS = ['01-01', '04-30', '05-01', '09-02'];

const delay = (ms = 250) => new Promise((resolve) => setTimeout(resolve, ms));

export function fail(message, status) {
  const err = new Error(message);
  err.status = status;
  return err;
}

/** Đọc dữ liệu và tự hủy các đơn quá 15 phút chưa cọc (BR-19). */
export function loadBookingDb() {
  let db = { dat_san: [], giao_dich: [], next_id: 1 };
  try {
    const saved = JSON.parse(localStorage.getItem(MOCK_DB_KEY));
    if (Array.isArray(saved?.dat_san)) db = saved;
  } catch {
    // dữ liệu hỏng thì bắt đầu lại từ trống
  }
  const now = Date.now();
  db.dat_san.forEach((b) => {
    if (b.trang_thai !== 'CHO_THANH_TOAN_COC' || Date.parse(b.het_han_giu_cho) > now) return;
    Object.assign(b, { trang_thai: 'DA_HUY', huy_boi: 'HE_THONG', thoi_diem_huy: b.het_han_giu_cho });
    db.giao_dich
      .filter((g) => g.id_dat_san === b.id && g.trang_thai === 'CHO')
      .forEach((g) => Object.assign(g, { trang_thai: 'THAT_BAI', ma_phan_hoi: '11' }));
  });
  return db;
}

function save(db) {
  try {
    localStorage.setItem(MOCK_DB_KEY, JSON.stringify(db));
  } catch {
    throw new Error('Hệ thống đang bận xử lý giữ chỗ, vui lòng thử lại sau ít giây.');
  }
}

const isHolding = (b) => b.trang_thai !== 'DA_HUY';

/** Lịch bận giả của khách khác: cố định theo sân, ngày và giờ nên tải lại không đổi. */
function sampleStatus(courtId, date, index) {
  let hash = 7;
  for (const ch of `${courtId}|${date}|${Math.floor(index / 2)}`) hash = (hash * 131 + ch.charCodeAt(0)) % 1000003;
  const value = (hash * 7919) % 1000003 % 100;
  if (value < 18) return 'DA_DAT';
  return value < 26 ? 'DANG_GIU' : 'TRONG';
}

function dayType(date) {
  const weekday = new Date(`${date}T00:00:00Z`).getUTCDay();
  return weekday === 0 || weekday === 6 || HOLIDAYS.includes(date.slice(5)) ? 'CUOI_TUAN' : 'NGAY_THUONG';
}

function buildSchedule(facility, date, db) {
  const loaiNgay = dayType(date);
  const rows = currentPriceRows(facility).filter((r) => r.loai_ngay === loaiNgay);
  const times = TIME_OPTIONS.filter((t) => t >= facility.gio_mo && t < facility.gio_dong);
  const taken = new Map();
  db.dat_san
    .filter((b) => b.ngay === date && isHolding(b))
    .forEach((b) =>
      b.khung_gio.forEach((k) =>
        taken.set(`${b.id_san_con}|${k.gio_bat_dau}`, b.trang_thai === 'CHO_THANH_TOAN_COC' ? 'DANG_GIU' : 'DA_DAT')
      )
    );
  const statusOf = (court, time) => {
    if (slotTime(date, time) <= Date.now()) return 'DA_QUA';
    if (court.trang_thai !== 'HOAT_DONG') return 'BAO_TRI';
    return taken.get(`${court.id}|${time}`) || sampleStatus(court.id, date, TIME_OPTIONS.indexOf(time));
  };
  return {
    ngay: date,
    loai_ngay: loaiNgay,
    co_bang_gia: rows.length > 0,
    san_con: facility.san_con.map((court) => ({
      id: court.id,
      ten: court.ten,
      loai_san: court.loai_san,
      trang_thai: court.trang_thai,
      khung_gio: times.map((time) => {
        const row = rows.find((r) => r.loai_san === court.loai_san && time >= r.gio_bat_dau && time < r.gio_ket_thuc);
        return { gio_bat_dau: time, don_gia: row ? slotPrice(row) : null, trang_thai: statusOf(court, time) };
      }),
    })),
  };
}

const newCode = (date) =>
  `BC-${date.replaceAll('-', '')}-${Math.random().toString(36).slice(2, 6).toUpperCase().padEnd(4, '0')}`;

function createBooking(db, facility, court, date, slots, extra) {
  const now = Date.now();
  const total = sumPrice(slots);
  const last = slots[slots.length - 1].gio_bat_dau;
  const booking = {
    id: db.next_id++,
    ma_dat_san: newCode(date),
    id_nguoi_dat: null,
    ten_khach: null,
    sdt_khach: null,
    id_co_so: facility.id,
    ten_co_so: facility.ten,
    dia_chi: `${facility.dia_chi}, ${facility.quan_huyen}`,
    id_san_con: court.id,
    ten_san_con: court.ten,
    ngay: date,
    khung_gio: slots.map(({ gio_bat_dau, don_gia }) => ({ gio_bat_dau, don_gia })),
    bat_dau: slotTime(date, slots[0].gio_bat_dau).toISOString(),
    ket_thuc: slotTime(date, slotEnd(last)).toISOString(),
    tong_tien: total,
    tien_coc: total / 2,
    trang_thai: 'CHO_THANH_TOAN_COC',
    het_han_giu_cho: new Date(now + HOLD_MINUTES * 60000).toISOString(),
    huy_boi: null,
    ngay_tao: new Date(now).toISOString(),
    ...extra,
  };
  db.dat_san.push(booking);
  return booking;
}

function createDeposit(db, booking, method) {
  const id = db.next_id++;
  const payment = {
    id,
    ma_tham_chieu: `${booking.ma_dat_san}-${id}`,
    id_dat_san: booking.id,
    loai: 'COC',
    phuong_thuc: method,
    so_tien: booking.tien_coc,
    ma_vnpay: null,
    ma_phan_hoi: null,
    trang_thai: 'CHO',
    thoi_diem_thanh_toan: null,
    ngay_tao: new Date().toISOString(),
  };
  db.giao_dich.push(payment);
  return payment;
}

/** Thay cho IPN của VNPay: cập nhật giao dịch và đơn đặt sân. */
function settle(db, payment, code) {
  if (payment.trang_thai !== 'CHO') return; // IPN gửi lại thì bỏ qua
  if (code !== '00') {
    Object.assign(payment, { trang_thai: 'THAT_BAI', ma_phan_hoi: code });
    return;
  }
  Object.assign(payment, {
    trang_thai: 'THANH_CONG',
    ma_phan_hoi: '00',
    ma_vnpay: String(14000000 + payment.id),
    thoi_diem_thanh_toan: new Date().toISOString(),
  });
  db.dat_san.find((b) => b.id === payment.id_dat_san).trang_thai = 'DA_COC';
}

function assertPayable(booking) {
  if (booking.trang_thai === 'DA_HUY') {
    throw fail(
      `Đã hết thời hạn ${HOLD_MINUTES} phút giữ chỗ. Đơn đặt sân đã tự động bị hủy. Vui lòng thực hiện đặt lại.`,
      409
    );
  }
  if (booking.trang_thai !== 'CHO_THANH_TOAN_COC') throw fail('Đơn này đã được thanh toán cọc.', 409);
}

function findMine(db, userId, bookingId) {
  const booking = db.dat_san.find((b) => b.id === bookingId && b.id_nguoi_dat === userId);
  if (!booking) throw fail('Không tìm thấy đơn đặt sân.', 404);
  return booking;
}

function findPayment(db, userId, ref) {
  const payment = db.giao_dich.find((g) => g.ma_tham_chieu === ref);
  const booking = payment && db.dat_san.find((b) => b.id === payment.id_dat_san && b.id_nguoi_dat === userId);
  if (!booking) throw fail('Không tìm thấy giao dịch.', 404);
  return { payment, booking };
}

async function findCounter(ownerId, bookingId) {
  const mine = new Set((await mockFacilityApi.listMine(ownerId)).map((f) => f.id));
  const db = loadBookingDb();
  const booking = db.dat_san.find((b) => b.id === bookingId && b.loai_dat === 'TAI_CHO' && mine.has(b.id_co_so));
  if (!booking) throw fail('Không tìm thấy đơn đặt tại chỗ.', 404);
  return { db, booking };
}

export const mockBookingApi = {
  // ----- UC-06, UC-07 -----
  async getSchedule(facilityId, date) {
    const facility = await mockFacilityApi.getActive(facilityId);
    const { message } = checkBookingDate(date);
    if (message) throw fail(message, 422);
    return buildSchedule(facility, date, loadBookingDb());
  },

  /** Giữ chỗ 15 phút. `times` là các mốc bắt đầu của khung 30 phút trên cùng một sân con. */
  async hold(userId, { facilityId, courtId, date, times }) {
    const facility = await mockFacilityApi.getActive(facilityId);
    const { message } = checkBookingDate(date);
    if (message) throw fail(message, 422);
    const db = loadBookingDb();
    const court = buildSchedule(facility, date, db).san_con.find((c) => c.id === courtId);
    const slots = court?.khung_gio.filter((k) => times.includes(k.gio_bat_dau)) ?? [];
    if (!slots.length || slots.length !== times.length || slots.some((k) => !k.don_gia)) {
      throw fail('Khung giờ không hợp lệ. Vui lòng chọn lại.', 422);
    }
    if (slots.some((k) => k.trang_thai !== 'TRONG')) {
      throw fail('Khung giờ bạn vừa chọn đã có người giữ chỗ hoặc đặt trước. Vui lòng chọn khung giờ khác.', 409);
    }
    const booking = createBooking(db, facility, court, date, slots, { loai_dat: 'TRUC_TUYEN', id_nguoi_dat: userId });
    save(db);
    return booking;
  },

  async getBooking(userId, bookingId) {
    await delay();
    return findMine(loadBookingDb(), userId, bookingId);
  },

  /** Các đơn còn trong thời gian giữ chỗ, để người chơi quay lại thanh toán. */
  async listHolding(userId) {
    await delay(100);
    return loadBookingDb().dat_san.filter((b) => b.id_nguoi_dat === userId && b.trang_thai === 'CHO_THANH_TOAN_COC');
  },

  // ----- UC-08 -----
  /** Trả về địa chỉ trang thanh toán; bản thật là URL của VNPay Sandbox. */
  async createPayment(userId, bookingId) {
    await delay();
    const db = loadBookingDb();
    const booking = findMine(db, userId, bookingId);
    assertPayable(booking);
    const payment = createDeposit(db, booking, 'VNPAY');
    save(db);
    return { payment_url: `/player/payment/gateway/${payment.ma_tham_chieu}` };
  },

  async getPayment(userId, ref) {
    await delay();
    return findPayment(loadBookingDb(), userId, ref);
  },

  /** Chỉ có ở bản mẫu: người dùng bấm kết quả trên cổng thanh toán giả lập. */
  async simulatePayment(userId, ref, code) {
    await delay();
    const db = loadBookingDb();
    const { payment, booking } = findPayment(db, userId, ref);
    settle(db, payment, booking.trang_thai === 'CHO_THANH_TOAN_COC' ? code : '11');
    save(db);
    return payment.ma_phan_hoi;
  },

  // ----- UC-21 -----
  async listCounterHolding(ownerId) {
    const mine = new Set((await mockFacilityApi.listMine(ownerId)).map((f) => f.id));
    return loadBookingDb().dat_san.filter(
      (b) => b.loai_dat === 'TAI_CHO' && mine.has(b.id_co_so) && b.trang_thai === 'CHO_THANH_TOAN_COC'
    );
  },

  async getCounterBooking(ownerId, bookingId) {
    const { db, booking } = await findCounter(ownerId, bookingId);
    const payment = db.giao_dich.filter((g) => g.id_dat_san === booking.id).pop() ?? null;
    return { booking, payment };
  },

  /** Tạo mã QR mới; mã đang chờ trước đó hết hiệu lực. */
  async createDepositQr(ownerId, bookingId) {
    const { db, booking } = await findCounter(ownerId, bookingId);
    assertPayable(booking);
    db.giao_dich.filter((g) => g.id_dat_san === booking.id).forEach((g) => settle(db, g, '24'));
    const payment = createDeposit(db, booking, 'VIETQR');
    payment.qr_text = `MA QR MAU - KHONG CHUYEN TIEN - ${payment.ma_tham_chieu} - ${payment.so_tien} VND`;
    save(db);
    return { booking, payment };
  },

  /** Chỉ có ở bản mẫu: giả lập khách đã quét mã và chuyển khoản. */
  async simulateTransfer(ownerId, bookingId) {
    const { db, booking } = await findCounter(ownerId, bookingId);
    assertPayable(booking);
    settle(db, db.giao_dich.filter((g) => g.id_dat_san === booking.id).pop(), '00');
    save(db);
  },

  /** Chỉ có ở bản mẫu: tạo sẵn một đơn tại chỗ, vì form tạo đơn (UC-20) thuộc GĐ4. */
  async createSampleCounterBooking(ownerId) {
    const facility = (await mockFacilityApi.listMine(ownerId)).find(
      (f) => f.trang_thai === 'DANG_HOAT_DONG' && currentPriceRows(f).length
    );
    if (!facility) throw fail('Bạn cần có một cơ sở đang hoạt động và đã có bảng giá.', 409);
    const db = loadBookingDb();
    const date = addDays(vnDate(), 1);
    for (const court of buildSchedule(facility, date, db).san_con) {
      const start = court.khung_gio.findIndex(
        (k, i, all) => k.trang_thai === 'TRONG' && all[i + 1]?.trang_thai === 'TRONG'
      );
      if (start >= 0) {
        const slots = court.khung_gio.slice(start, start + 2);
        const guest = { loai_dat: 'TAI_CHO', ten_khach: 'Nguyễn Văn Khách', sdt_khach: '0912345678' };
        const booking = createBooking(db, facility, court, date, slots, guest);
        save(db);
        return booking;
      }
    }
    throw fail('Ngày mai không còn khung giờ trống để tạo đơn mẫu.', 409);
  },
};
