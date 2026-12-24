/**
 * Hằng số vai trò, trình độ cầu lông (14 bậc theo PA02/PA03) và cấu hình điều hướng toàn ứng dụng.
 */

export const ROLES = {
  PLAYER: 'NGUOI_CHOI',
  OWNER: 'CHU_SAN',
  ADMIN: 'ADMIN',
};

export const ROLE_LABELS = {
  [ROLES.PLAYER]: 'Người chơi',
  [ROLES.OWNER]: 'Chủ sân',
  [ROLES.ADMIN]: 'Quản trị viên',
};

export const ROLE_HOME_PATH = {
  [ROLES.PLAYER]: '/player/courts',
  [ROLES.OWNER]: '/owner/timeline',
  [ROLES.ADMIN]: '/admin/complaints',
};

/**
 * 14 bậc trình độ theo bảng `trinh_do` trong PA03, khớp `backend/scripts/seed.py`.
 * Số càng nhỏ trình độ càng cao: 1 là cao nhất, 14 là người mới chơi.
 * Xếp từ thấp đến cao, cùng thứ tự với GET /api/trinh-do.
 */
export const SKILL_LEVELS = [
  { id: 14, name: 'Nhập Môn / Newbie' },
  { id: 13, name: 'Yếu' },
  { id: 12, name: 'Trung Bình Yếu' },
  { id: 11, name: 'Trung Bình' },
  { id: 10, name: 'Trung Bình Khá' },
  { id: 9, name: 'Khá' },
  { id: 8, name: 'Khá +' },
  { id: 7, name: 'VĐV Trẻ / Bán chuyên' },
  { id: 6, name: 'VĐV Tỉnh / Thành' },
  { id: 5, name: 'VĐV Quốc Gia' },
  { id: 4, name: 'BWF #151–300' },
  { id: 3, name: 'BWF #51–150' },
  { id: 2, name: 'BWF #11–50' },
  { id: 1, name: 'BWF #1–10' },
];

export const AUTH_LOCK_THRESHOLD = 5;
export const AUTH_LOCK_MINUTES = 15;
export const DEFAULT_JWT_EXPIRE_MINUTES = Number(import.meta.env.VITE_JWT_EXPIRE_MINUTES || 30);
export const USE_MOCK_API = String(import.meta.env.VITE_USE_MOCK ?? 'true').toLowerCase() !== 'false';

