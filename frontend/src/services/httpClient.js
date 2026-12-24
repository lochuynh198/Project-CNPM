import axios from 'axios';

const STORAGE_TOKEN_KEY = 'bc_access_token';

/** 401 từ API này nghĩa là sai email/mật khẩu, không phải hết phiên. */
export const LOGIN_PATH = '/auth/dang-nhap';

export function getStoredToken() {
  try {
    return localStorage.getItem(STORAGE_TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token) {
  try {
    if (token) localStorage.setItem(STORAGE_TOKEN_KEY, token);
    else localStorage.removeItem(STORAGE_TOKEN_KEY);
  } catch {
    // ignore storage quota errors
  }
}

/**
 * Axios Client chuẩn bị sẵn cho toàn bộ 28 Use Case.
 * Tự đính kèm JWT Bearer token và phát sự kiện `bc:unauthorized` khi token hết hạn (30 phút).
 */
const httpClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

httpClient.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

httpClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    if (error?.response?.data) {
      error.response.data.detail = error.response.data.detail || error.response.data.message;
    }
    if (status === 401 && error.config?.url !== LOGIN_PATH) {
      window.dispatchEvent(
        new CustomEvent('bc:unauthorized', {
          detail: error?.response?.data?.detail || 'Phiên đăng nhập 30 phút đã hết hạn. Vui lòng đăng nhập lại.',
        })
      );
    }
    return Promise.reject(error);
  }
);

export default httpClient;

