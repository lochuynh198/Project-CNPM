import { mockFacilityApi } from '../mocks/mockFacilityDb';

/**
 * Cơ sở sân, sân con và bảng giá (UC-04, 05, 17, 18, 23, 25).
 * Backend chưa có API nên luôn dùng dữ liệu mẫu, kể cả khi VITE_USE_MOCK=false.
 * Khi Khoa, Kha chốt API: thay bằng lời gọi httpClient, giữ nguyên tên hàm và đặt FACILITY_IS_MOCK = USE_MOCK_API.
 */
export const FACILITY_IS_MOCK = true;
export const facilityService = mockFacilityApi;
