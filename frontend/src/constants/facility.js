/** Giá trị khớp enum trong `backend/app/core/domain_enums.py` và danh mục trong `backend/scripts/seed.py`. */
export const FACILITY_STATUS = {
  CHO_DUYET: { label: 'Chờ duyệt', variant: 'warning' },
  DANG_HOAT_DONG: { label: 'Đang hoạt động', variant: 'success' },
  TU_CHOI: { label: 'Bị từ chối', variant: 'danger' },
  TAM_NGUNG: { label: 'Tạm ngưng', variant: 'neutral' },
  BI_DINH_CHI: { label: 'Bị đình chỉ', variant: 'danger' },
};

export const COURT_TYPES = { TIEU_CHUAN: 'Tiêu chuẩn', VIP: 'VIP' };
export const COURT_STATUS = { HOAT_DONG: 'Hoạt động', BAO_TRI: 'Bảo trì' };

export const AMENITIES = [
  { id: 1, ten: 'Bãi đỗ xe' },
  { id: 2, ten: 'Wifi' },
  { id: 3, ten: 'Căng tin' },
  { id: 4, ten: 'Máy lạnh' },
  { id: 5, ten: 'Phòng thay đồ' },
];

/** Các mốc 30 phút trong giới hạn hoạt động 05:00–22:00 (BR-70). */
export const TIME_OPTIONS = Array.from({ length: 35 }, (_, i) => {
  const minutes = 5 * 60 + i * 30;
  return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${minutes % 60 ? '30' : '00'}`;
});

/** Thời gian Quản trị viên duyệt hồ sơ, nhóm chốt ngày 24/12/2026. */
export const REVIEW_DAYS = 2;

export const MAX_UPLOAD_MB = 10;
export const PHOTO_TYPES = ['image/jpeg', 'image/png'];
export const LICENSE_TYPES = [...PHOTO_TYPES, 'application/pdf'];
