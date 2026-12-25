import { mockTransactionApi } from '../mocks/mockTransactionDb';

/**
 * Giám sát giao dịch và hoàn tiền (UC-27, theo dõi trạng thái của UC-11).
 * Backend chưa có API nên luôn dùng dữ liệu mẫu. Khi Kha chốt API: thay bằng httpClient, giữ nguyên tên hàm.
 */
export const TRANSACTION_IS_MOCK = true;
export const transactionService = mockTransactionApi;
