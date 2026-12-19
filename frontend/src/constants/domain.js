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
 * 14 bậc trình độ cầu lông chuẩn hóa theo bảng `trinh_do` trong PA03
 */
export const SKILL_LEVELS = [
  { id: 1, code: 'YEU_TB_YEU', name: 'Mới tập chơi (Newbie)' },
  { id: 2, code: 'TB_YEU', name: 'Trung bình yếu (TB-)' },
  { id: 3, code: 'TB_YEU_CONG', name: 'Trung bình yếu cứng (TB- +)' },
  { id: 4, code: 'TB', name: 'Trung bình (TB)' },
  { id: 5, code: 'TB_CONG', name: 'Trung bình cứng (TB+)' },
  { id: 6, code: 'TB_KHA', name: 'Trung bình khá (TB-Khá)' },
  { id: 7, code: 'TB_KHA_CONG', name: 'Trung bình khá cứng (TB-Khá+)' },
  { id: 8, code: 'KHA_YEU', name: 'Khá mềm (Khá-)' },
  { id: 9, code: 'KHA', name: 'Khá' },
  { id: 10, code: 'KHA_CONG', name: 'Khá cứng (Khá+)' },
  { id: 11, code: 'KHA_GIOI', name: 'Khá giỏi' },
  { id: 12, code: 'BAN_CHUYEN', name: 'Bán chuyên' },
  { id: 13, code: 'CHUYEN_NGHIEP', name: 'Chuyên nghiệp' },
  { id: 14, code: 'KIEN_TUONG', name: 'Vận động viên / Kiện tướng' },
];

export const AUTH_LOCK_THRESHOLD = 5;
export const AUTH_LOCK_MINUTES = 15;
export const DEFAULT_JWT_EXPIRE_MINUTES = Number(import.meta.env.VITE_JWT_EXPIRE_MINUTES || 30);
export const USE_MOCK_API = String(import.meta.env.VITE_USE_MOCK ?? 'true').toLowerCase() !== 'false';

