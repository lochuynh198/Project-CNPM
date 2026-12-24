import { mockUserApi } from '../mocks/mockUserDb';

/**
 * Quản lý tài khoản người dùng của Admin (UC-26).
 * Backend chưa có API nên luôn dùng dữ liệu mẫu, kể cả khi VITE_USE_MOCK=false.
 * Khi Khoa chốt API: thay bằng lời gọi httpClient, giữ nguyên tên hàm.
 */
export const USER_ADMIN_IS_MOCK = true;
export const userAdminService = mockUserApi;
