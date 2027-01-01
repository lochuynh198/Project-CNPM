import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { Bell, CheckCheck, LogOut, Menu, UserCircle, X } from 'lucide-react';
import { ROLE_LABELS, ROLES, USE_MOCK_API } from '../constants/domain';
import { useAuth } from '../contexts/AuthContext';
import { useToast } from '../contexts/ToastContext';
import { mockAuthApi } from '../mocks/mockAuthDb';
import Badge from './ui/Badge';
import Modal from './ui/Modal';

/**
 * Khung AppShell dùng chung cho cả 3 Layout vai trò (`PlayerLayout`, `OwnerLayout`, `AdminLayout`).
 * Gồm Sidebar điều hướng responsive, Topbar hiển thị vai trò, chuông thông báo (`thong_bao`), hồ sơ & đăng xuất.
 */
export default function AppShell({ portalTag, portalTitle, navItems = [], accentBadgeVariant = 'primary' }) {
  const { user, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState(() =>
    user ? mockAuthApi.getNotifications(user.vai_tro) : []
  );

  const unreadCount = notifications.filter((n) => !n.da_doc).length;
  const canManageProfile = user?.vai_tro === ROLES.PLAYER || user?.vai_tro === ROLES.OWNER;

  const handleOpenNotif = () => {
    if (user) {
      setNotifications(mockAuthApi.getNotifications(user.vai_tro));
    }
    setNotifOpen(true);
  };

  const handleReadAll = () => {
    if (!user) return;
    const updated = mockAuthApi.markAllNotificationsRead(user.vai_tro);
    setNotifications(updated);
    showToast('Đã đánh dấu đã đọc', 'Tất cả thông báo của bạn đã được cập nhật.', 'success');
  };

  const handleLogout = () => {
    logout();
    showToast('Đã đăng xuất', 'Hẹn gặp lại bạn trên Badminton Connect.', 'success');
    navigate('/login', { replace: true });
  };

  const initials = (user?.ho_ten || 'BC')
    .trim()
    .split(/\s+/)
    .slice(-2)
    .map((p) => p[0]?.toUpperCase() || '')
    .join('');

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      {/* Overlay mobile */}
      {mobileMenuOpen ? (
        <div
          className="fixed inset-0 z-30 bg-slate-900/40 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      ) : null}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 print:hidden flex w-68 flex-col border-r border-slate-200 bg-white transition-transform lg:static lg:w-64 lg:translate-x-0 ${
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-700 text-sm font-extrabold text-white shadow-sm">
              BC
            </div>
            <div>
              <p className="text-sm font-extrabold tracking-tight text-slate-900">Badminton Connect</p>
              <p className="text-[11px] font-medium text-slate-500">Quản lý sân &amp; ghép kèo</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setMobileMenuOpen(false)}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 lg:hidden"
            aria-label="Đóng menu"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          <p className="px-3 pb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-400">
            {portalTag}
          </p>
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `flex items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                    isActive
                      ? 'bg-brand-50 font-semibold text-brand-800'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                  }`
                }
              >
                <span className="flex items-center gap-2.5">
                  {Icon ? <Icon className="h-4 w-4 shrink-0" /> : null}
                  <span>{item.label}</span>
                </span>
                {item.badge ? (
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600">
                    {item.badge}
                  </span>
                ) : null}
              </NavLink>
            );
          })}

          {canManageProfile ? (
            <div className="pt-3">
              <p className="px-3 pb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-400">
                Tài khoản cá nhân
              </p>
              <NavLink
                to="/profile"
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                    isActive
                      ? 'bg-brand-50 font-semibold text-brand-800'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                  }`
                }
              >
                <UserCircle className="h-4 w-4 shrink-0" />
                <span>Hồ sơ &amp; Đổi mật khẩu</span>
              </NavLink>
            </div>
          ) : null}
        </nav>

        <div className="border-t border-slate-200 p-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand-700 text-xs font-bold text-white">
              {initials}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-slate-900">{user?.ho_ten}</p>
              <p className="truncate text-xs text-slate-500">
                {ROLE_LABELS[user?.vai_tro] || user?.vai_tro}
                {user?.vai_tro === ROLES.PLAYER ? ` · Uy tín ${user?.diem_uy_tin ?? 90}đ` : ''}
              </p>
            </div>
          </div>
          <p className="mt-3 text-[11px] text-slate-400">
            Đồ án Nhập môn CNPM · Nhóm 08 · ĐH KHTN TP.HCM
          </p>
        </div>
      </aside>

      {/* Khối nội dung chính */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="print:hidden sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Mở menu điều hướng"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <div className="hidden items-center gap-2 sm:flex">
                <Badge variant={accentBadgeVariant}>{portalTag}</Badge>
                {USE_MOCK_API ? <Badge variant="warning">Chế độ Mock Độc lập</Badge> : null}
              </div>
              <p className="mt-0.5 truncate text-sm font-bold text-slate-900 sm:text-base">{portalTitle}</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleOpenNotif}
              className="relative rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-100"
              aria-label="Thông báo hệ thống"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 ? (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-rose-600 px-1 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              ) : null}
            </button>

            {canManageProfile ? (
              <NavLink
                to="/profile"
                className="hidden items-center gap-2 rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 sm:inline-flex"
              >
                <UserCircle className="h-4 w-4 text-brand-700" />
                <span>{user?.ho_ten}</span>
              </NavLink>
            ) : null}

            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:border-rose-200 hover:bg-rose-50 hover:text-rose-700"
              title="Đăng xuất"
            >
              <LogOut className="h-4 w-4" />
              <span className="hidden sm:inline">Đăng xuất</span>
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>

      {/* Modal Thông báo hệ thống (`thong_bao`) */}
      <Modal
        isOpen={notifOpen}
        onClose={() => setNotifOpen(false)}
        title="Thông báo hệ thống"
        subtitle={
          unreadCount > 0 ? `Bạn có ${unreadCount} thông báo chưa đọc` : 'Bạn đã đọc toàn bộ thông báo'
        }
        footer={
          <>
            {unreadCount > 0 ? (
              <button
                type="button"
                onClick={handleReadAll}
                className="inline-flex items-center gap-1.5 rounded-xl border border-brand-200 bg-brand-50 px-3.5 py-2 text-xs font-semibold text-brand-800 hover:bg-brand-100"
              >
                <CheckCheck className="h-4 w-4" />
                Đánh dấu đã đọc tất cả
              </button>
            ) : null}
            <button
              type="button"
              onClick={() => setNotifOpen(false)}
              className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              Đóng
            </button>
          </>
        }
      >
        <div className="space-y-2.5">
          {notifications.length === 0 ? (
            <p className="py-6 text-center text-sm text-slate-500">Chưa có thông báo mới.</p>
          ) : (
            notifications.map((n) => (
              <div
                key={n.id}
                onClick={() => {
                  setNotifOpen(false);
                  if (n.link) navigate(n.link);
                }}
                className={`cursor-pointer rounded-xl border p-3 transition hover:border-brand-300 ${
                  n.da_doc ? 'border-slate-200 bg-white' : 'border-brand-200 bg-brand-50/40'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-semibold text-slate-900">{n.tieu_de}</p>
                  <span className="text-[11px] text-slate-400">{n.thoi_gian}</span>
                </div>
                <p className="mt-1 text-xs text-slate-600">{n.noi_dung}</p>
              </div>
            ))
          )}
        </div>
      </Modal>
    </div>
  );
}

