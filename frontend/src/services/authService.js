import { USE_MOCK_API } from '../constants/domain';
import { mockAuthApi } from '../mocks/mockAuthDb';
import httpClient, { LOGIN_PATH, setStoredToken } from './httpClient';

function mapBackendUser(user) {
  return {
    id: user.id,
    ho_ten: user.ten_hien_thi,
    email: user.email,
    so_dien_thoai: user.so_dien_thoai,
    vai_tro: user.vai_tro,
    diem_uy_tin: user.diem_uy_tin,
    id_trinh_do: user.trinh_do?.ma ?? null,
  };
}

async function loginWithBackend({ email, password }) {
  const { data } = await httpClient
    .post(LOGIN_PATH, { email, mat_khau: password })
    .catch((err) => {
      // Backend trả thời điểm mở khóa (ISO) khi nhập sai 5 lần; trang đăng nhập dùng để đếm ngược
      const lockUntil = Date.parse(err?.response?.data?.errors?.khoa_dang_nhap_den);
      if (lockUntil) err.lockUntil = lockUntil;
      throw err;
    });
  setStoredToken(data.access_token);
  const profile = await httpClient.get('/ho-so');
  return {
    ...data,
    expires_at: Date.now() + data.expires_in * 1000,
    user: mapBackendUser(profile.data),
  };
}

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
    return loginWithBackend(credentials);
  },

  async register(payload) {
    if (USE_MOCK_API) {
      return mockAuthApi.register(payload);
    }
    const { data } = await httpClient.post('/auth/dang-ky', {
      ten_hien_thi: payload.ho_ten,
      email: payload.email,
      so_dien_thoai: payload.so_dien_thoai,
      vai_tro: payload.vai_tro,
      mat_khau: payload.password,
      xac_nhan_mat_khau: payload.confirmPassword,
    });
    return data;
  },

  async updateProfile(_userId, payload) {
    if (USE_MOCK_API) {
      return mockAuthApi.updateProfile(_userId, payload);
    }
    const body = {};
    if (payload.so_dien_thoai !== undefined) body.so_dien_thoai = payload.so_dien_thoai;
    if (payload.id_trinh_do !== undefined) body.ma_trinh_do = payload.id_trinh_do;
    const { data } = await httpClient.patch('/ho-so', body);
    return mapBackendUser(data.ho_so);
  },

  async changePassword(_userId, payload) {
    if (USE_MOCK_API) {
      return mockAuthApi.changePassword(_userId, payload);
    }
    const { data } = await httpClient.post('/ho-so/doi-mat-khau', {
      mat_khau_hien_tai: payload.currentPassword,
      mat_khau_moi: payload.newPassword,
      xac_nhan_mat_khau_moi: payload.confirmPassword || payload.newPassword,
    });
    setStoredToken(data.access_token);
    return data;
  },
};

