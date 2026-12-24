import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, Lock, Mail, Sparkles } from 'lucide-react';
import { ROLE_HOME_PATH, USE_MOCK_API } from '../../constants/domain';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import CountdownTimer from '../../components/ui/CountdownTimer';
import { getApiErrorMessage } from '../../utils/authValidation';

const DEMO_ACCOUNTS = [
  { label: 'Người chơi', email: 'player@badminton.vn', password: 'Password123' },
  { label: 'Chủ sân', email: 'owner@badminton.vn', password: 'Password123' },
  { label: 'Admin', email: 'admin@badminton.vn', password: 'Password123' },
];

/**
 * Trang Đăng nhập hệ thống (`UC-02`).
 * Hỗ trợ đầy đủ validation client-side, hiển thị cảnh báo khóa 15 phút khi nhập sai 5 lần liên tiếp,
 * và tự động điều hướng đúng phân hệ của 3 vai trò.
 */
export default function LoginPage() {
  const { login } = useAuth();
  const { showToast } = useToast();
  const location = useLocation();
  const navigate = useNavigate();

  const [email, setEmail] = useState(() => location.state?.registeredEmail || '');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [lockUntil, setLockUntil] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const performLogin = async (targetEmail, targetPassword) => {
    setError('');
    const trimmedEmail = targetEmail.trim();
    if (!trimmedEmail) {
      setError('Vui lòng nhập email đăng nhập.');
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      setError('Email chưa đúng định dạng.');
      return;
    }
    if (!targetPassword) {
      setError('Vui lòng nhập mật khẩu.');
      return;
    }

    setSubmitting(true);
    try {
      const result = await login({ email: trimmedEmail, password: targetPassword });
      setLockUntil(null);
      showToast('Đăng nhập thành công', `Chào mừng ${result.user.ho_ten}!`, 'success');
      navigate(ROLE_HOME_PATH[result.user.vai_tro] || '/player/courts', { replace: true });
    } catch (err) {
      const msg = getApiErrorMessage(err, 'Hệ thống đang gặp sự cố tạm thời. Vui lòng thử lại sau ít phút.');
      setError(msg);
      if (err?.lockUntil) {
        setLockUntil(err.lockUntil);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    performLogin(email, password);
  };

  return (
    <div className="grid min-h-screen bg-slate-50 lg:grid-cols-2">
      {/* Cột giới thiệu bên trái */}
      <div className="hidden flex-col justify-between bg-gradient-to-br from-brand-900 via-brand-800 to-brand-700 p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/15 text-base font-extrabold">
            BC
          </div>
          <div>
            <p className="text-lg font-extrabold">Badminton Connect</p>
            <p className="text-xs text-brand-100">Hệ thống Quản lý Sân Cầu lông &amp; Ghép kèo Trực tuyến</p>
          </div>
        </div>

        <div className="max-w-md space-y-4">
          <span className="inline-block rounded-full bg-white/15 px-3 py-1 text-xs font-semibold text-brand-100">
            Đồ án Nhập môn Công nghệ Phần mềm · Nhóm 08
          </span>
          <h2 className="font-serif text-3xl font-bold leading-snug">
            Đặt sân 30 phút minh bạch, ghép kèo đúng trình độ &amp; uy tín.
          </h2>
          <p className="text-sm leading-relaxed text-brand-100/90">
            Tích hợp giữ chỗ 15 phút chống trùng lịch, đặt cọc 50% qua VNPay/VietQR, bản đồ OpenStreetMap và cơ chế đánh giá uy tín hai chiều.
          </p>
        </div>

        <p className="text-xs text-brand-200">
          Khoa Công nghệ Thông tin · Trường Đại học Khoa học Tự nhiên, ĐHQG-HCM
        </p>
      </div>

      {/* Cột form đăng nhập */}
      <div className="flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-7 shadow-sm sm:p-8">
          <p className="text-xs font-bold uppercase tracking-wider text-brand-700">Chào mừng trở lại</p>
          <h1 className="mt-1 text-2xl font-extrabold text-slate-900">Đăng nhập hệ thống</h1>
          <p className="mt-1 text-xs text-slate-500">
            Hệ thống tự động nhận diện vai trò Người chơi, Chủ sân hoặc Quản trị viên.
          </p>

          {error ? (
            <div
              role="alert"
              className="mt-4 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-medium text-rose-700"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <div className="space-y-1.5">
                <p>{error}</p>
                {lockUntil && lockUntil > Date.now() ? (
                  <CountdownTimer
                    expiresAt={lockUntil}
                    onExpire={() => {
                      setLockUntil(null);
                      setError('');
                    }}
                    label="Mở khóa sau"
                  />
                ) : null}
              </div>
            </div>
          ) : null}

          <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-4">
            <div>
              <label htmlFor="login-email" className="block text-xs font-semibold text-slate-700">
                Email đăng nhập <span className="text-rose-600">*</span>
              </label>
              <div className="relative mt-1.5">
                <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  id="login-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="ban@badminton.vn"
                  className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm outline-none transition focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
                />
              </div>
            </div>

            <div>
              <label htmlFor="login-password" className="block text-xs font-semibold text-slate-700">
                Mật khẩu <span className="text-rose-600">*</span>
              </label>
              <div className="relative mt-1.5">
                <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  id="login-password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Nhập mật khẩu của bạn"
                  className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm outline-none transition focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-800 disabled:opacity-60"
            >
              <span>{submitting ? 'Đang xác thực...' : 'Đăng nhập'}</span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          <p className="mt-4 text-center text-xs text-slate-600">
            Chưa có tài khoản?{' '}
            <Link to="/register" className="font-semibold text-brand-700 hover:underline">
              Đăng ký tài khoản mới
            </Link>
          </p>

          {USE_MOCK_API ? (
            <div className="mt-6 border-t border-slate-200 pt-5">
              <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <Sparkles className="h-3.5 w-3.5 text-brand-600" />
                <span>Đăng nhập nhanh (Chế độ Mock độc lập GĐ1)</span>
              </div>
              <div className="mt-2.5 grid grid-cols-3 gap-2">
                {DEMO_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.email}
                    type="button"
                    onClick={() => {
                      setEmail(acc.email);
                      setPassword(acc.password);
                      performLogin(acc.email, acc.password);
                    }}
                    className="rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-left transition hover:border-brand-300 hover:bg-brand-50"
                  >
                    <p className="text-[10px] font-bold uppercase text-brand-700">{acc.label}</p>
                    <p className="mt-0.5 truncate text-[11px] font-medium text-slate-700">{acc.email}</p>
                  </button>
                ))}
              </div>
              <p className="mt-2 text-[11px] text-slate-400">
                Mật khẩu mẫu: <strong>Password123</strong> · Phiên JWT 30 phút · Khóa 15 phút khi sai 5 lần.
              </p>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}

