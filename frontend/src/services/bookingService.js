import { mockBookingApi } from '../mocks/mockBookingDb';

/**
 * Lịch trống, giữ chỗ và thanh toán cọc (UC-06, 07, 08, 21).
 * Backend chưa có API nên luôn dùng dữ liệu mẫu, kể cả khi VITE_USE_MOCK=false.
 * Khi Kha chốt API: thay bằng lời gọi httpClient, giữ nguyên tên hàm, bỏ các hàm `simulate...` và `createSample...`.
 */
export const BOOKING_IS_MOCK = true;
export const bookingService = mockBookingApi;
