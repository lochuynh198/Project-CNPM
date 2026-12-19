import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, Building2, User } from 'lucide-react';
import { ROLE_HOME_PATH, ROLES, SKILL_LEVELS } from '../../constants/domain';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';

/**
 * Trang Đăng ký tài khoản mới (`UC-01`).
 * Cho phép chọn vai trò Người chơi (chọn trình độ ban đầu trong 14 bậc, nhận 90 điểm uy tín khởi tạo) hoặc Chủ sân.
 */
export default function RegisterPage() {
  const { register } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    ho_ten: '',
    email: '',
    so_dien_thoai: '',
    password: '',
    confirmPassword: '',
    vai_tro: ROLES.PLAYER,
    id_trinh_do: 4,
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const updateField = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }));
    if (error) setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    const name = form.ho_ten.trim();
    const email = form.email.trim();
    const phone = form.so_dien_thoai.trim();

    if (name.length < 2) {
      setError('Vui lòng nhập họ và tên tối thiểu 2 ký tự.');
      return;
    }
    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setError('Vui lòng nhập địa chỉ email hợp lệ.');
      return;
    }
    if (phone && !/^0\d{9,10}$/.test(phone)) {
      setError('Số điện thoại cần bắt đầu bằng số 0 và gồm 10–11 chữ số.');
      return;
    }
    if (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)) {
      setError('Mật khẩu cần tối thiểu 8 ký tự, bao gồm cả chữ cái và chữ số.');
      return;
    }
    if (form.confirmPassword !== form.password) {
      setError('Mật khẩu xác nhận chưa khớp.');
      return;
    }

    setSubmitting(true);
    try {
      const result = await register({
        ho_ten: name,
        email,
        so_dien_thoai: phone,
        password: form.password,
        vai_tro: form.vai_tro,
        id_trinh_do: Number(form.id_trinh_do),
      });
      showToast(
        'Đăng ký tài khoản thành công',
        `Chào mừng ${result.user.ho_ten}! Hồ sơ của bạn đã sẵn sàng.`,
        'success'
      );
      navigate(ROLE_HOME_PATH[result.user.vai_tro] || '/player/courts', { replace: true });
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || 'Không thể tạo tài khoản.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-10">
      <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-7 shadow-sm sm:p-8">
        <p className="text-xs font-bold uppercase tracking-wider text-brand-700">Tạo tài khoản mới</p>
        <h1 className="mt-1 text-2xl font-extrabold text-slate-900">Bắt đầu cùng Badminton Connect</h1>
        <p className="mt-1 text-xs text-slate-500">
          Chọn vai trò Người chơi (khởi tạo 90 điểm uy tín) hoặc Chủ sân đối tác.
        </p>

        {error ? (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-medium text-rose-700"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        ) : null}

        <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-4">
          {/* Chọn vai trò */}
          <div>
            <span className="block text-xs font-semibold text-slate-700">
              Bạn tham gia với vai trò <span className="text-rose-600">*</span>
            </span>
            <div className="mt-1.5 grid grid-cols-2 gap-3">
              {[
                {
                  value: ROLES.PLAYER,
                  title: 'Người chơi',
                  sub: 'Tìm sân, đặt chỗ, ghép kèo',
                  icon: User,
                },
                {
                  value: ROLES.OWNER,
                  title: 'Chủ sân',
                  sub: 'Quản lý cụm sân & lịch đặt',
                  icon: Building2,
                },
              ].map((opt) => {
                const Icon = opt.icon;
                const active = form.vai_tro === opt.value;
                return (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => updateField('vai_tro', opt.value)}
                    className={`flex items-start gap-2.5 rounded-xl border p-3 text-left transition ${
                      active
                        ? 'border-brand-600 bg-brand-50 ring-2 ring-brand-100'
                        : 'border-slate-200 bg-white hover:border-slate-300'
                    }`}
                  >
                    <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${active ? 'text-brand-700' : 'text-slate-400'}`} />
                    <div>
                      <p className="text-xs font-bold text-slate-900">{opt.title}</p>
                      <p className="mt-0.5 text-[11px] text-slate-500">{opt.sub}</p>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="reg-name" className="block text-xs font-semibold text-slate-700">
                Họ và tên <span className="text-rose-600">*</span>
              </label>
              <input
                id="reg-name"
                type="text"
                value={form.ho_ten}
                onChange={(e) => updateField('ho_ten', e.target.value)}
                placeholder="Nguyễn Minh Anh"
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
              />
            </div>

            <div>
              <label htmlFor="reg-phone" className="block text-xs font-semibold text-slate-700">
                Số điện thoại
              </label>
              <input
                id="reg-phone"
                type="tel"
                value={form.so_dien_thoai}
                onChange={(e) => updateField('so_dien_thoai', e.target.value)}
                placeholder="0901234567"
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
              />
            </div>
          </div>

          <div>
            <label htmlFor="reg-email" className="block text-xs font-semibold text-slate-700">
              Email <span className="text-rose-600">*</span>
            </label>
            <input
              id="reg-email"
              type="email"
              value={form.email}
              onChange={(e) => updateField('email', e.target.value)}
              placeholder="ban@badminton.vn"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          {form.vai_tro === ROLES.PLAYER ? (
            <div>
              <label htmlFor="reg-level" className="block text-xs font-semibold text-slate-700">
                Trình độ cầu lông tự đánh giá (14 bậc)
              </label>
              <select
                id="reg-level"
                value={form.id_trinh_do}
                onChange={(e) => updateField('id_trinh_do', e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
              >
                {SKILL_LEVELS.map((lv) => (
                  <option key={lv.id} value={lv.id}>
                    Bậc {lv.id} — {lv.name}
                  </option>
                ))}
              </select>
            </div>
          ) : null}

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="reg-pass" className="block text-xs font-semibold text-slate-700">
                Mật khẩu <span className="text-rose-600">*</span>
              </label>
              <input
                id="reg-pass"
                type="password"
                value={form.password}
                onChange={(e) => updateField('password', e.target.value)}
                placeholder="≥ 8 ký tự (chữ + số)"
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
              />
            </div>

            <div>
              <label htmlFor="reg-confirm" className="block text-xs font-semibold text-slate-700">
                Xác nhận mật khẩu <span className="text-rose-600">*</span>
              </label>
              <input
                id="reg-confirm"
                type="password"
                value={form.confirmPassword}
                onChange={(e) => updateField('confirmPassword', e.target.value)}
                placeholder="Nhập lại mật khẩu"
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-800 disabled:opacity-60"
          >
            <span>{submitting ? 'Đang tạo tài khoản...' : 'Tạo tài khoản'}</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>

        <p className="mt-4 text-center text-xs text-slate-600">
          Đã có tài khoản?{' '}
          <Link to="/login" className="font-semibold text-brand-700 hover:underline">
            Quay lại đăng nhập
          </Link>
        </p>
      </div>
    </div>
  );
}

