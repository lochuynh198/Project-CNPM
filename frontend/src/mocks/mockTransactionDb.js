import { addDays, slotTime, vnDate } from '../utils/booking';
import { fail, loadBookingDb } from './mockBookingDb';

/** Dữ liệu mẫu cho UC-27; tên trường khớp các bảng `giao_dich` và `hoan_tien`. */
const MOCK_DB_KEY = 'bc_mock_transaction_db_v1';
const delay = (ms = 250) => new Promise((resolve) => setTimeout(resolve, ms));

const GUESTS = [
  ['MinhAnh', '0901112233'],
  ['QuocBao', '0912223344'],
  ['ThuHa', '0923334455'],
  ['HoangPhuc', '0934445566'],
];
const COURTS = ['CLB Cầu Lông Bình Thạnh', 'Sân Cầu Lông Tân Bình', 'Nhà Thi Đấu Cầu Lông Thủ Đức'];
/** [vị trí trong ngày 0–1, số tiền, mã phản hồi] */
const DAILY = [
  [0.3, 100000, '00'],
  [0.36, 75000, '00'],
  [0.42, 160000, '24'],
  [0.5, 120000, '00'],
  [0.74, 150000, '00'],
  [0.78, 225000, '00'],
  [0.82, 90000, '51'],
  [0.86, 180000, '00'],
];

function samplePayments(today) {
  return Array.from({ length: 7 }, (_, d) => d).flatMap((d) => {
    const date = addDays(today, -d);
    const start = slotTime(date, '00:00').getTime();
    // Hôm nay chỉ rải trong khoảng thời gian đã trôi qua để không có giao dịch ở tương lai
    const length = d ? 86400000 : Date.now() - start;
    return DAILY.map(([position, amount, code], i) => {
      const id = 9000 + d * 10 + i;
      const at = new Date(start + position * length).toISOString();
      const [ten, sdt] = GUESTS[(d + i) % GUESTS.length];
      return {
        id,
        ma_dat_san: `BC-${date.replaceAll('-', '')}-M${String(id).slice(1)}`,
        ten_khach: ten,
        sdt_khach: sdt,
        ten_co_so: COURTS[(d + i) % COURTS.length],
        loai: 'COC',
        phuong_thuc: i % 3 === 2 ? 'VIETQR' : 'VNPAY',
        so_tien: amount,
        ma_vnpay: code === '00' ? String(14900000 + id) : null,
        ma_phan_hoi: code,
        trang_thai: code === '00' ? 'THANH_CONG' : 'THAT_BAI',
        thoi_diem_thanh_toan: code === '00' ? at : null,
        ngay_tao: at,
      };
    });
  });
}

/** `mo_phong` quyết định VNPay giả lập trả lời thế nào khi truy vấn hoặc hoàn lại. */
function sampleRefunds(payments) {
  const make = (id, paymentId, values) => {
    const p = payments.find((x) => x.id === paymentId);
    const created = new Date(Date.parse(p.ngay_tao) + 1800000).toISOString();
    return {
      id,
      id_giao_dich: p.id,
      ma_dat_san: p.ma_dat_san,
      ten_khach: p.ten_khach,
      sdt_khach: p.sdt_khach,
      ma_vnpay_goc: p.ma_vnpay,
      so_tien: p.so_tien,
      ly_do: 'HUY_HOP_LE',
      kenh: 'VNPAY',
      ma_loi: null,
      mo_ta_loi: null,
      bien_lai: null,
      thoi_diem_hoan: null,
      ngay_tao: created,
      nhat_ky: [{ thoi_diem: created, noi_dung: 'Hệ thống tạo lệnh hoàn 100% tiền cọc và gửi sang VNPay.' }],
      ...values,
    };
  };
  const failed = (code, text, simulate) => ({
    trang_thai: 'THAT_BAI',
    ma_loi: code,
    mo_ta_loi: text,
    mo_phong: simulate,
  });
  const refunds = [
    make(1, 9010, failed('TIMEOUT', 'VNPay không phản hồi trong 30 giây.', 'HOAN_LAI_DUOC')),
    make(2, 9021, failed('95', 'VNPay từ chối hoàn: tài khoản nhận tiền đã bị khóa.', 'LUON_TU_CHOI')),
    make(3, 9023, { ...failed('99', 'Mất kết nối khi nhận kết quả từ VNPay.', 'DA_HOAN_ROI'), ly_do: 'CHU_SAN_HUY' }),
    make(4, 9014, { trang_thai: 'CHO_HOAN_TIEN', mo_phong: 'DANG_XU_LY' }),
    make(5, 9030, { trang_thai: 'THANH_CONG', ly_do: 'KEO_BI_HUY' }),
    make(6, 9041, { trang_thai: 'THANH_CONG' }),
  ];
  refunds.forEach((r) => {
    if (r.trang_thai === 'THAT_BAI') {
      r.nhat_ky.push({ thoi_diem: r.ngay_tao, noi_dung: `Hoàn tiền thất bại. Mã lỗi ${r.ma_loi}: ${r.mo_ta_loi}` });
    }
    if (r.trang_thai === 'THANH_CONG') {
      r.thoi_diem_hoan = r.ngay_tao;
      r.nhat_ky.push({ thoi_diem: r.ngay_tao, noi_dung: 'VNPay xác nhận hoàn tiền thành công.' });
    }
  });
  return refunds;
}

/** Sang ngày mới thì tạo lại dữ liệu mẫu để trang luôn có giao dịch của hôm nay. */
function load() {
  const today = vnDate();
  try {
    const saved = JSON.parse(localStorage.getItem(MOCK_DB_KEY));
    if (saved?.ngay === today) return saved;
  } catch {
    // dữ liệu hỏng thì tạo lại
  }
  const giaoDich = samplePayments(today);
  const db = { ngay: today, giao_dich: giaoDich, hoan_tien: sampleRefunds(giaoDich) };
  save(db);
  return db;
}

function save(db) {
  try {
    localStorage.setItem(MOCK_DB_KEY, JSON.stringify(db));
  } catch {
    throw new Error('Không thể lưu thay đổi, vui lòng thử lại sau.');
  }
}

/** Giao dịch phát sinh khi dùng thử đặt sân trên cùng trình duyệt. */
function bookingPayments() {
  const db = loadBookingDb();
  return db.giao_dich.map((g) => {
    const b = db.dat_san.find((x) => x.id === g.id_dat_san);
    return {
      ...g,
      ma_dat_san: b.ma_dat_san,
      ten_khach: b.ten_khach || 'Tài khoản dùng thử',
      sdt_khach: b.sdt_khach || '',
      ten_co_so: b.ten_co_so,
    };
  });
}

function markRefunded(refund, note, extra) {
  const now = new Date().toISOString();
  Object.assign(refund, { trang_thai: 'THANH_CONG', thoi_diem_hoan: now, ma_loi: null, mo_ta_loi: null, ...extra });
  refund.nhat_ky.push({ thoi_diem: now, noi_dung: note });
}

function findOpen(db, id) {
  const refund = db.hoan_tien.find((r) => r.id === id);
  if (!refund) throw fail('Không tìm thấy lệnh hoàn tiền.', 404);
  if (refund.trang_thai === 'THANH_CONG') throw fail('Lệnh này đã được hoàn tiền, không thể xử lý lại.', 409);
  return refund;
}

export const mockTransactionApi = {
  async list() {
    await delay();
    const db = load();
    const byTime = (a, b) => b.ngay_tao.localeCompare(a.ngay_tao);
    return {
      giao_dich: [...bookingPayments(), ...db.giao_dich].sort(byTime),
      hoan_tien: [...db.hoan_tien].sort(byTime),
    };
  },

  /** QueryDR: hỏi VNPay trạng thái thật; nếu tiền đã hoàn thì cập nhật luôn để không hoàn hai lần. */
  async queryRefund(id, adminName) {
    await delay();
    const db = load();
    const refund = findOpen(db, id);
    const messages = {
      HOAN_LAI_DUOC: 'VNPay chưa ghi nhận lệnh hoàn này. Có thể gửi lại.',
      LUON_TU_CHOI: 'VNPay đã từ chối lệnh hoàn. Tài khoản nhận tiền bị khóa.',
      DANG_XU_LY: 'VNPay đang xử lý lệnh hoàn. Vui lòng kiểm tra lại sau.',
      DA_HOAN_ROI: 'VNPay xác nhận tiền đã được hoàn. Đã cập nhật trạng thái.',
    };
    const message = messages[refund.mo_phong];
    if (refund.mo_phong === 'DA_HOAN_ROI') markRefunded(refund, `${adminName} truy vấn: ${message}`);
    else refund.nhat_ky.push({ thoi_diem: new Date().toISOString(), noi_dung: `${adminName} truy vấn: ${message}` });
    save(db);
    return { refund, message };
  },

  async retryRefund(id, adminName) {
    await delay();
    const db = load();
    const refund = findOpen(db, id);
    if (refund.trang_thai !== 'THAT_BAI') throw fail('Lệnh đang được VNPay xử lý, chưa thể gửi lại.', 409);
    const ok = refund.mo_phong === 'HOAN_LAI_DUOC';
    if (ok) markRefunded(refund, `${adminName} gửi lại lệnh hoàn. VNPay xác nhận thành công.`);
    else {
      refund.nhat_ky.push({
        thoi_diem: new Date().toISOString(),
        noi_dung: `${adminName} gửi lại lệnh hoàn. VNPay từ chối, mã lỗi ${refund.ma_loi}.`,
      });
    }
    save(db);
    return { refund, ok };
  },

  async confirmManualRefund(id, adminName, receipt) {
    await delay();
    if (!receipt) throw fail('Vui lòng tải lên ảnh biên lai chuyển khoản.', 422);
    const db = load();
    const refund = findOpen(db, id);
    if (refund.trang_thai !== 'THAT_BAI') throw fail('Lệnh đang được VNPay xử lý, chưa thể hoàn thủ công.', 409);
    markRefunded(refund, `${adminName} xác nhận đã chuyển khoản thủ công, biên lai ${receipt.name}.`, {
      kenh: 'CHUYEN_KHOAN_THU_CONG',
      bien_lai: receipt.name,
    });
    save(db);
    return { refund };
  },
};
