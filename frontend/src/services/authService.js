import { USE_MOCK_API } from '../constants/domain';
import { mockAuthApi } from '../mocks/mockAuthDb';
import httpClient from './httpClient';

/**
 * Tầng dịch vụ Tài khoản & Phân quyền (UC-01, UC-02, UC-03).
 * - Khi VITE_USE_MOCK=true: chạy độc lập hoàn toàn bằng mockAuthApi (phục vụ GĐ1 trước khi Khoa xong API).
 * - Khi VITE_USE_MOCK=false: gọi thẳng sang FastAPI của Khoa qua httpClient.
 */
export const authService = {
  async login(credentials) {
    if (USE_MOCK_API) {
      return mockAuthApi.login(credentials);
    }
    const { data } = await httpClient.post('/auth/login', credentials);
    return data;
  },

  async register(payload) {
    if (USE_MOCK_API) {
      return mockAuthApi.register(payload);
    }
    const { data } = await httpClient.post('/auth/register', payload);
    return data;
  },

  async updateProfile(userId, payload) {
    if (USE_MOCK_API) {
      return mockAuthApi.updateProfile(userId, payload);
    }
    const { data } = await httpClient.put('/users/me', payload);
    return data;
  },

  async changePassword(userId, payload) {
    if (USE_MOCK_API) {
      return mockAuthApi.changePassword(userId, payload);
    }
    const { data } = await httpClient.put('/users/me/password', payload);
    return data;
  },
};

