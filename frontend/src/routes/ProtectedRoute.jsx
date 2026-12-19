import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { ROLE_HOME_PATH } from '../constants/domain';
import { useAuth } from '../contexts/AuthContext';

/**
 * Route Guard kiểm tra đăng nhập & phân quyền vai trò (`NGUOI_CHOI`, `CHU_SAN`, `ADMIN`).
 * - Chưa đăng nhập -> đẩy về `/login`.
 * - Truy cập chéo vai trò không được phép -> tự điều hướng về trang chủ đúng vai trò (như TC-05).
 */
export function ProtectedRoute({ allowedRoles }) {
  const { isAuthenticated, user } = useAuth();
  const location = useLocation();

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  if (Array.isArray(allowedRoles) && allowedRoles.length > 0 && !allowedRoles.includes(user.vai_tro)) {
    const fallback = ROLE_HOME_PATH[user.vai_tro] || '/login';
    return <Navigate to={fallback} replace />;
  }

  return <Outlet />;
}

/**
 * Ngăn người dùng đã đăng nhập quay lại `/login` hoặc `/register` (tự chuyển về trang chủ theo vai trò).
 */
export function GuestOnlyRoute() {
  const { isAuthenticated, user } = useAuth();
  if (isAuthenticated && user) {
    return <Navigate to={ROLE_HOME_PATH[user.vai_tro] || '/player/courts'} replace />;
  }
  return <Outlet />;
}

