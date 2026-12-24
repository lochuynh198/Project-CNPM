import { validateCourt, validateFacilityInfo } from '../utils/facilityValidation';
import { buildRows, validatePriceConfig } from '../utils/pricing';

const MOCK_DB_KEY = 'bc_mock_facility_db_v2';

/** Cơ sở mẫu có `id_chu_san: null` hiện cho mọi tài khoản Chủ sân để dễ dùng thử. */
const DEMO_OWNER = { ten_chu_san: 'Trần Quốc Huy', email_chu_san: 'owner@badminton.vn', sdt_chu_san: '0902345678' };
const daysAgo = (days) => new Date(Date.now() - days * 86400000).toISOString();

function court(id, ten, loaiSan = 'TIEU_CHUAN', extra = {}) {
  return { id, ten, loai_san: loaiSan, mo_ta: '', trang_thai: 'HOAT_DONG', ...extra };
}

function priceVersion(id, standard, vip) {
  return {
    id,
    thoi_diem_hieu_luc: daysAgo(30),
    hieu_luc_den: null,
    rows: [...buildRows('TIEU_CHUAN', standard), ...buildRows('VIP', vip || standard)],
  };
}

function facility(values) {
  return {
    id_chu_san: 0,
    ...DEMO_OWNER,
    so_dien_thoai: '',
    mo_ta: '',
    gio_mo: '05:00',
    gio_dong: '22:00',
    trang_thai: 'DANG_HOAT_DONG',
    ly_do_tu_choi: null,
    tien_ich: [],
    anh: [],
    gpkd: { name: 'giay-phep-kinh-doanh.pdf', previewUrl: null },
    bang_gia: [],
    ngay_tao: daysAgo(40),
    ...values,
  };
}

/** Dữ liệu mẫu, tên trường khớp các bảng `co_so_san`, `san_con` và `bang_gia`. */
function seed() {
  return [
    facility({
      id: 101,
      id_chu_san: null,
      ten: 'CLB Cầu Lông Bình Thạnh',
      dia_chi: '120 Xô Viết Nghệ Tĩnh, Phường 21',
      quan_huyen: 'Bình Thạnh',
      vi_do: 10.7972,
      kinh_do: 106.7125,
      so_dien_thoai: '0902345678',
      mo_ta: 'Sân trong nhà, thảm PVC, đèn chống chói. Vui lòng mang giày đế không để lại vết.',
      tien_ich: [1, 2, 5],
      bang_gia: [priceVersion(1, { gia: 100000, he_so: 1.5, phu_thu: 20000 }, { gia: 140000, he_so: 1.5, phu_thu: 20000 })],
      san_con: [
        court(1001, 'Sân 1', 'TIEU_CHUAN', { mo_ta: 'Thảm PVC', co_lich_sap_toi: true }),
        court(1002, 'Sân 2', 'TIEU_CHUAN', { mo_ta: 'Thảm PVC' }),
        court(1003, 'Sân 3', 'TIEU_CHUAN', { mo_ta: 'Thảm PVC', trang_thai: 'BAO_TRI' }),
        court(1004, 'Sân VIP', 'VIP', { mo_ta: 'Thảm Yonex, máy lạnh' }),
      ],
    }),
    facility({
      id: 102,
      id_chu_san: null,
      ten: 'Sân Cầu Lông Gò Vấp',
      dia_chi: '45 Quang Trung, Phường 10',
      quan_huyen: 'Gò Vấp',
      vi_do: 10.8265,
      kinh_do: 106.6793,
      gio_mo: '06:00',
      trang_thai: 'TU_CHOI',
      ly_do_tu_choi: 'Ảnh không đạt chuẩn: Ảnh Giấy phép kinh doanh bị mờ, không đọc được mã số.',
      tien_ich: [1],
      san_con: [court(1005, 'Sân 1')],
    }),
    facility({
      id: 103,
      ten: 'Sân Cầu Lông Tân Bình',
      dia_chi: '18 Hoàng Hoa Thám, Phường 13',
      quan_huyen: 'Tân Bình',
      vi_do: 10.7995,
      kinh_do: 106.6478,
      so_dien_thoai: '0903111222',
      mo_ta: 'Có chỗ đậu ô tô, căng tin phục vụ đến 22:00.',
      tien_ich: [1, 2, 3],
      bang_gia: [priceVersion(2, { gia: 80000, he_so: 1.5, phu_thu: 10000 })],
      san_con: [court(1006, 'Sân 1'), court(1007, 'Sân 2'), court(1008, 'Sân 3')],
    }),
    facility({
      id: 104,
      ten: 'Nhà Thi Đấu Cầu Lông Thủ Đức',
      dia_chi: '200 Võ Văn Ngân, Phường Bình Thọ',
      quan_huyen: 'Thủ Đức',
      vi_do: 10.8506,
      kinh_do: 106.7654,
      so_dien_thoai: '0905333444',
      tien_ich: [1, 2, 3, 4, 5],
      bang_gia: [priceVersion(3, { gia: 120000, he_so: 1.6, phu_thu: 30000 })],
      san_con: [court(1009, 'Sân A', 'VIP'), court(1010, 'Sân B', 'VIP')],
    }),
    facility({
      id: 105,
      ten: 'Sân Cầu Lông Quận 7',
      dia_chi: '9 Nguyễn Thị Thập, Phường Tân Phú',
      quan_huyen: 'Quận 7',
      vi_do: 10.7381,
      kinh_do: 106.7218,
      trang_thai: 'CHO_DUYET',
      ngay_tao: daysAgo(3),
      tien_ich: [1, 4],
      san_con: [court(1011, 'Sân 1'), court(1012, 'Sân 2')],
    }),
    facility({
      id: 106,
      ten: 'CLB Cầu Lông Phú Nhuận',
      dia_chi: '77 Phan Xích Long, Phường 2',
      quan_huyen: 'Phú Nhuận',
      vi_do: 10.7985,
      kinh_do: 106.6912,
      trang_thai: 'CHO_DUYET',
      ngay_tao: daysAgo(1),
      tien_ich: [2, 4],
      san_con: [court(1013, 'Sân 1')],
    }),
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

function save(facilities) {
  try {
    localStorage.setItem(MOCK_DB_KEY, JSON.stringify(facilities));
  } catch {
    throw new Error('Không thể lưu dữ liệu do sự cố kết nối máy chủ, vui lòng thử lại sau.');
  }
}

function fail(message, status) {
  const err = new Error(message);
  err.status = status;
  return err;
}

const isOwnedBy = (ownerId) => (f) => f.id_chu_san === null || f.id_chu_san === ownerId;
const nextId = (items, floor = 0) => Math.max(floor, ...items.map((x) => x.id)) + 1;

function delay(ms = 250) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function assertValid(errors) {
  const [message] = Object.values(errors);
  if (message) throw fail(message, 422);
}

/** Thu nhỏ ảnh để lưu được trong localStorage; bản thật backend sẽ lưu tệp gốc. */
async function toThumbnail({ file, name }) {
  const bitmap = await createImageBitmap(file);
  const scale = Math.min(1, 480 / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.round(bitmap.width * scale));
  canvas.height = Math.max(1, Math.round(bitmap.height * scale));
  canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  return { id: `${name}-${Date.now()}-${Math.random()}`, name, previewUrl: canvas.toDataURL('image/jpeg', 0.7) };
}

function toStoredPhotos(items) {
  return Promise.all(items.map((item) => (item.file ? toThumbnail(item) : item)));
}

function pickInfo(form) {
  return {
    ten: form.ten.trim(),
    dia_chi: form.dia_chi.trim(),
    quan_huyen: form.quan_huyen.trim(),
    so_dien_thoai: form.so_dien_thoai.trim(),
    mo_ta: form.mo_ta.trim(),
    gio_mo: form.gio_mo,
    gio_dong: form.gio_dong,
    tien_ich: form.tien_ich,
  };
}

function findEditable(facilities, ownerId, facilityId) {
  const found = facilities.filter(isOwnedBy(ownerId)).find((f) => f.id === facilityId);
  if (!found) throw fail('Không tìm thấy cơ sở sân.', 404);
  if (found.trang_thai !== 'DANG_HOAT_DONG') {
    throw fail('Chỉ chỉnh sửa được cơ sở đã được duyệt và đang hoạt động.', 409);
  }
  return found;
}

export const mockFacilityApi = {
  // ----- Chủ sân: UC-17, UC-18, UC-23 -----
  async listMine(ownerId) {
    await delay();
    return load().filter(isOwnedBy(ownerId));
  },

  async register(owner, form) {
    await delay();
    const anh = await toStoredPhotos(form.anh);
    const [license] = form.gpkd;
    const gpkd = license.isImage ? await toThumbnail(license) : { name: license.name, previewUrl: null };
    const facilities = load();
    const id = nextId(facilities);
    const created = facility({
      id,
      id_chu_san: owner.id,
      ten_chu_san: owner.ho_ten,
      email_chu_san: owner.email,
      sdt_chu_san: owner.so_dien_thoai,
      ...pickInfo(form),
      vi_do: Number(form.vi_do),
      kinh_do: Number(form.kinh_do),
      gpkd,
      anh,
      trang_thai: 'CHO_DUYET',
      ngay_tao: new Date().toISOString(),
      san_con: Array.from({ length: Number(form.so_san_con) }, (_, i) => court(id * 1000 + i + 1, `Sân ${i + 1}`)),
    });
    save([...facilities, created]);
    return created;
  },

  async updateInfo(ownerId, facilityId, form) {
    await delay();
    assertValid(validateFacilityInfo(form));
    const anh = await toStoredPhotos(form.anh);
    const facilities = load();
    const target = findEditable(facilities, ownerId, facilityId);
    Object.assign(target, pickInfo(form), { anh });
    save(facilities);
    return target;
  },

  /** Thêm sân con khi `values.id` rỗng, ngược lại cập nhật. */
  async saveCourt(ownerId, facilityId, values) {
    await delay();
    const facilities = load();
    const target = findEditable(facilities, ownerId, facilityId);
    assertValid(validateCourt(values, target.san_con, values.id));
    const fields = { ten: values.ten.trim(), loai_san: values.loai_san, mo_ta: values.mo_ta.trim() };
    if (values.id) Object.assign(target.san_con.find((c) => c.id === values.id), fields);
    else target.san_con.push(court(Date.now(), fields.ten, fields.loai_san, { mo_ta: fields.mo_ta }));
    save(facilities);
    return target;
  },

  async setCourtStatus(ownerId, facilityId, courtId, status) {
    await delay();
    const facilities = load();
    const target = findEditable(facilities, ownerId, facilityId);
    const found = target.san_con.find((c) => c.id === courtId);
    if (status === 'BAO_TRI' && found.co_lich_sap_toi) {
      throw fail(
        'Không thể khóa sân bảo trì vì đang có lịch đặt sân của khách. Vui lòng hoàn tất hoặc thực hiện Hủy đặt sân trước khi bảo trì.',
        409
      );
    }
    found.trang_thai = status;
    save(facilities);
    return target;
  },

  /** Lưu phiên bản giá mới; `baseVersionId` là phiên bản người dùng đang xem (khóa lạc quan). */
  async savePricing(ownerId, facilityId, baseVersionId, configs) {
    await delay();
    Object.values(configs).forEach((config) => assertValid(validatePriceConfig(config)));
    const facilities = load();
    const target = findEditable(facilities, ownerId, facilityId);
    const current = target.bang_gia.find((v) => !v.hieu_luc_den);
    if ((current?.id ?? null) !== baseVersionId) {
      throw fail(
        'Dữ liệu bảng giá vừa được cập nhật bởi quản trị viên khác, vui lòng tải lại trang để xem mức giá mới nhất.',
        409
      );
    }
    const now = new Date().toISOString();
    if (current) current.hieu_luc_den = now;
    target.bang_gia.unshift({
      id: nextId(facilities.flatMap((f) => f.bang_gia)),
      thoi_diem_hieu_luc: now,
      hieu_luc_den: null,
      rows: Object.entries(configs).flatMap(([type, config]) => buildRows(type, config)),
    });
    save(facilities);
    return target;
  },

  // ----- Người chơi: UC-04, UC-05 -----
  async listActive() {
    await delay();
    return load().filter((f) => f.trang_thai === 'DANG_HOAT_DONG');
  },

  async getActive(facilityId) {
    await delay();
    const found = load().find((f) => f.id === facilityId && f.trang_thai === 'DANG_HOAT_DONG');
    if (!found) throw fail('Không tìm thấy cụm sân hoặc sân đã ngừng hoạt động.', 404);
    return found;
  },

  // ----- Quản trị viên: UC-25 -----
  async listPending() {
    await delay();
    return load()
      .filter((f) => f.trang_thai === 'CHO_DUYET')
      .sort((a, b) => a.ngay_tao.localeCompare(b.ngay_tao));
  },

  /** `reason` rỗng nghĩa là phê duyệt, ngược lại là từ chối kèm lý do. */
  async review(facilityId, reason = '') {
    await delay();
    const facilities = load();
    const target = facilities.find((f) => f.id === facilityId);
    if (target?.trang_thai !== 'CHO_DUYET') throw fail('Hồ sơ này đã được xử lý trước đó.', 409);
    target.trang_thai = reason ? 'TU_CHOI' : 'DANG_HOAT_DONG';
    target.ly_do_tu_choi = reason || null;
    target.ngay_duyet = new Date().toISOString();
    save(facilities);
  },
};
