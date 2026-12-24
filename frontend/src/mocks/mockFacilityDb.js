import { validateCourt, validateFacilityInfo } from '../utils/facilityValidation';

const MOCK_DB_KEY = 'bc_mock_facility_db_v1';

/** Dữ liệu mẫu theo từng Chủ sân, tên trường khớp bảng `co_so_san` và `san_con`. */
function seedFor(ownerId) {
  return [
    {
      id: 101,
      id_chu_san: ownerId,
      ten: 'CLB Cầu Lông Bình Thạnh',
      dia_chi: '120 Xô Viết Nghệ Tĩnh, Phường 21',
      quan_huyen: 'Bình Thạnh',
      vi_do: 10.7972,
      kinh_do: 106.7125,
      so_dien_thoai: '0902345678',
      mo_ta: '',
      gio_mo: '05:00',
      gio_dong: '22:00',
      trang_thai: 'DANG_HOAT_DONG',
      ly_do_tu_choi: null,
      tien_ich: [1, 2, 5],
      anh: [],
      san_con: [
        { id: 1001, ten: 'Sân 1', loai_san: 'TIEU_CHUAN', mo_ta: 'Thảm PVC', trang_thai: 'HOAT_DONG', co_lich_sap_toi: true },
        { id: 1002, ten: 'Sân 2', loai_san: 'TIEU_CHUAN', mo_ta: 'Thảm PVC', trang_thai: 'HOAT_DONG' },
        { id: 1003, ten: 'Sân 3', loai_san: 'TIEU_CHUAN', mo_ta: 'Thảm PVC', trang_thai: 'BAO_TRI' },
        { id: 1004, ten: 'Sân VIP', loai_san: 'VIP', mo_ta: 'Thảm Yonex, máy lạnh', trang_thai: 'HOAT_DONG' },
      ],
    },
    {
      id: 102,
      id_chu_san: ownerId,
      ten: 'Sân Cầu Lông Gò Vấp',
      dia_chi: '45 Quang Trung, Phường 10',
      quan_huyen: 'Gò Vấp',
      vi_do: 10.8265,
      kinh_do: 106.6793,
      so_dien_thoai: '',
      mo_ta: '',
      gio_mo: '06:00',
      gio_dong: '22:00',
      trang_thai: 'TU_CHOI',
      ly_do_tu_choi: 'Ảnh Giấy phép kinh doanh bị mờ, không đọc được mã số.',
      tien_ich: [1],
      anh: [],
      san_con: [{ id: 1005, ten: 'Sân 1', loai_san: 'TIEU_CHUAN', mo_ta: '', trang_thai: 'HOAT_DONG' }],
    },
  ];
}

function loadAll() {
  try {
    return JSON.parse(localStorage.getItem(MOCK_DB_KEY)) || {};
  } catch {
    return {};
  }
}

function loadFor(ownerId) {
  return loadAll()[ownerId] || seedFor(ownerId);
}

function saveFor(ownerId, facilities) {
  try {
    localStorage.setItem(MOCK_DB_KEY, JSON.stringify({ ...loadAll(), [ownerId]: facilities }));
  } catch {
    throw new Error('Không thể lưu dữ liệu do sự cố kết nối máy chủ, vui lòng thử lại sau.');
  }
}

function delay(ms = 250) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function assertValid(errors) {
  const [message] = Object.values(errors);
  if (message) {
    const err = new Error(message);
    err.status = 422;
    throw err;
  }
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

function findEditable(facilities, facilityId) {
  const facility = facilities.find((f) => f.id === facilityId);
  if (!facility) throw new Error('Không tìm thấy cơ sở sân.');
  if (facility.trang_thai !== 'DANG_HOAT_DONG') {
    throw new Error('Chỉ chỉnh sửa được cơ sở đã được duyệt và đang hoạt động.');
  }
  return facility;
}

export const mockFacilityApi = {
  async listMine(ownerId) {
    await delay();
    return loadFor(ownerId);
  },

  async register(ownerId, form) {
    await delay();
    const anh = await toStoredPhotos(form.anh);
    const facilities = loadFor(ownerId);
    const id = Math.max(100, ...facilities.map((f) => f.id)) + 1;
    const created = {
      id,
      id_chu_san: ownerId,
      ...pickInfo(form),
      vi_do: Number(form.vi_do),
      kinh_do: Number(form.kinh_do),
      ten_tep_gpkd: form.gpkd[0].name,
      trang_thai: 'CHO_DUYET',
      ly_do_tu_choi: null,
      anh,
      san_con: Array.from({ length: Number(form.so_san_con) }, (_, i) => ({
        id: id * 1000 + i + 1,
        ten: `Sân ${i + 1}`,
        loai_san: 'TIEU_CHUAN',
        mo_ta: '',
        trang_thai: 'HOAT_DONG',
      })),
    };
    saveFor(ownerId, [...facilities, created]);
    return created;
  },

  async updateInfo(ownerId, facilityId, form) {
    await delay();
    assertValid(validateFacilityInfo(form));
    const anh = await toStoredPhotos(form.anh);
    const facilities = loadFor(ownerId);
    const facility = findEditable(facilities, facilityId);
    Object.assign(facility, pickInfo(form), { anh });
    saveFor(ownerId, facilities);
    return facility;
  },

  /** Thêm sân con khi `court.id` rỗng, ngược lại cập nhật. */
  async saveCourt(ownerId, facilityId, court) {
    await delay();
    const facilities = loadFor(ownerId);
    const facility = findEditable(facilities, facilityId);
    assertValid(validateCourt(court, facility.san_con, court.id));
    const values = { ten: court.ten.trim(), loai_san: court.loai_san, mo_ta: court.mo_ta.trim() };
    if (court.id) {
      Object.assign(facility.san_con.find((c) => c.id === court.id), values);
    } else {
      facility.san_con.push({ id: Date.now(), ...values, trang_thai: 'HOAT_DONG' });
    }
    saveFor(ownerId, facilities);
    return facility;
  },

  async setCourtStatus(ownerId, facilityId, courtId, status) {
    await delay();
    const facilities = loadFor(ownerId);
    const facility = findEditable(facilities, facilityId);
    const court = facility.san_con.find((c) => c.id === courtId);
    if (status === 'BAO_TRI' && court.co_lich_sap_toi) {
      const err = new Error(
        'Không thể khóa sân bảo trì vì đang có lịch đặt sân của khách. Vui lòng hoàn tất hoặc thực hiện Hủy đặt sân trước khi bảo trì.'
      );
      err.status = 409;
      throw err;
    }
    court.trang_thai = status;
    saveFor(ownerId, facilities);
    return facility;
  },
};
