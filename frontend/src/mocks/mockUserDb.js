const MOCK_DB_KEY = 'bc_mock_user_db_v2';
const DAY = 86400000;
const at = (days) => new Date(Date.now() + days * DAY).toISOString();

function user(id, ten, vaiTro, diem, extra = {}) {
  return {
    id,
    ten_hien_thi: ten,
    email: `${ten.toLowerCase()}@gmail.com`,
    so_dien_thoai: `09010000${String(id).padStart(2, '0')}`,
    vai_tro: vaiTro,
    diem_uy_tin: diem,
    trang_thai: 'HOAT_DONG',
    khoa_den: null,
    ngay_tao: at(-90 + id),
    lich_su_uy_tin: [],
    lich_su_khoa: [],
    lich_su_dat_san: [],
    lich_su_keo: [],
    so_lan_bi_khieu_nai: 0,
    ...extra,
  };
}

/** Tên trường khớp các bảng `nguoi_dung`, `lich_su_uy_tin` và `lich_su_khoa_tai_khoan`. */
function seed() {
  return [
    user(1, 'MinhAnh', 'NGUOI_CHOI', 92, {
      lich_su_uy_tin: [{ id: 1, ngay_tao: at(-5), ly_do: 'HOAN_THANH_TRAN', thay_doi: 2, diem_sau: 92, nguon: 'Kèo #15' }],
      lich_su_dat_san: [{ id: 201, ngay_tao: at(-6), mo_ta: 'CLB Cầu Lông Bình Thạnh, Sân 1', trang_thai: 'Hoàn thành' }],
      lich_su_keo: [{ id: 15, ngay_tao: at(-5), mo_ta: 'Chủ kèo, CLB Cầu Lông Bình Thạnh', trang_thai: 'Hoàn thành' }],
    }),
    user(2, 'HoangPhuc', 'NGUOI_CHOI', 45, {
      so_lan_bi_khieu_nai: 2,
      lich_su_uy_tin: [
        { id: 4, ngay_tao: at(-2), ly_do: 'DEN_MUON_HOAC_VANG', thay_doi: -20, diem_sau: 45, nguon: 'Kèo #21' },
        { id: 3, ngay_tao: at(-9), ly_do: 'HUY_SAT_GIO', thay_doi: -10, diem_sau: 65, nguon: 'Đơn đặt sân #188' },
        { id: 2, ngay_tao: at(-20), ly_do: 'HUY_SAT_GIO', thay_doi: -15, diem_sau: 75, nguon: 'Đơn đặt sân #171' },
      ],
      lich_su_dat_san: [{ id: 188, ngay_tao: at(-9), mo_ta: 'Sân Cầu Lông Tân Bình, Sân 2', trang_thai: 'Đã hủy' }],
      lich_su_keo: [{ id: 21, ngay_tao: at(-2), mo_ta: 'Người tham gia, Sân Cầu Lông Tân Bình', trang_thai: 'Vắng mặt' }],
    }),
    user(3, 'ThuTrang', 'NGUOI_CHOI', 58, {
      trang_thai: 'TAM_KHOA',
      khoa_den: at(4),
      lich_su_uy_tin: [{ id: 5, ngay_tao: at(-4), ly_do: 'RUT_KEO_SAT_GIO', thay_doi: -5, diem_sau: 58, nguon: 'Kèo #19' }],
      lich_su_keo: [{ id: 19, ngay_tao: at(-4), mo_ta: 'Người tham gia, Nhà Thi Đấu Cầu Lông Thủ Đức', trang_thai: 'Đã rút' }],
      lich_su_khoa: [{ id: 1, ngay_tao: at(-3), loai: 'TAM_KHOA', ly_do: 'Nhiều lần rút kèo sát giờ.', khoa_den: at(4) }],
    }),
    user(4, 'QuocHuy', 'CHU_SAN', null),
    user(5, 'DucManh', 'NGUOI_CHOI', 30, {
      trang_thai: 'KHOA_VINH_VIEN',
      so_lan_bi_khieu_nai: 4,
      lich_su_khoa: [{ id: 2, ngay_tao: at(-12), loai: 'KHOA_VINH_VIEN', ly_do: 'Dùng biên lai thanh toán giả.', khoa_den: null }],
    }),
    user(6, 'LanHuong', 'CHU_SAN', null),
  ];
}

function load() {
  try {
    const saved = JSON.parse(localStorage.getItem(MOCK_DB_KEY));
    if (Array.isArray(saved)) return saved;
  } catch {
    // dữ liệu hỏng thì dùng lại dữ liệu mẫu
  }
  return seed();
}

async function updateUser(userId, change) {
  await new Promise((resolve) => setTimeout(resolve, 250));
  const users = load();
  const target = users.find((u) => u.id === userId);
  if (!target) throw new Error('Không tìm thấy tài khoản.');
  change(target);
  localStorage.setItem(MOCK_DB_KEY, JSON.stringify(users));
  return target;
}

function addHistory(target, loai, lyDo, khoaDen = null) {
  target.lich_su_khoa.unshift({ id: Date.now(), ngay_tao: at(0), loai, ly_do: lyDo, khoa_den: khoaDen });
}

export const mockUserApi = {
  async list() {
    await new Promise((resolve) => setTimeout(resolve, 250));
    return load();
  },

  /** `days` rỗng nghĩa là khóa vĩnh viễn. */
  lock(userId, days, reason) {
    return updateUser(userId, (target) => {
      target.trang_thai = days ? 'TAM_KHOA' : 'KHOA_VINH_VIEN';
      target.khoa_den = days ? at(days) : null;
      addHistory(target, target.trang_thai, reason, target.khoa_den);
    });
  },

  unlock(userId, reason) {
    return updateUser(userId, (target) => {
      target.trang_thai = 'HOAT_DONG';
      target.khoa_den = null;
      addHistory(target, 'MO_KHOA', reason);
    });
  },
};
