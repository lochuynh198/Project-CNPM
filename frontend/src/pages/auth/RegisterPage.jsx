import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, Building2, User } from 'lucide-react';
import { ROLES } from '../../constants/domain';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import { getApiErrorMessage, isValidPassword, isValidVietnamesePhone } from '../../utils/authValidation';

/**
 * Trang Đăng ký tài khoản mới (`UC-01`).
 * Cho phép đăng ký vai trò Người chơi hoặc Chủ sân; sau khi tạo tài khoản, người dùng đăng nhập riêng.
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
    const reject = (message) => {
      setForm((prev) => ({ ...prev, password: '', confirmPassword: '' }));
      setError(message);
    };

    const name = form.ho_ten.trim();
    const email = form.email.trim();
    const phone = form.so_dien_thoai.trim();

    if (!/^[A-Za-z0-9]{1,50}$/.test(name)) {
      reject('Tên hiển thị gồm chữ không dấu và số, không có khoảng trắng (tối đa 50 ký tự).');
      return;
    }
    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      reject('Vui lòng nhập địa chỉ email hợp lệ.');
      return;
    }
    if (!email.toLowerCase().endsWith('@gmail.com')) {
      reject('Email phải có đuôi @gmail.com.');
      return;
    }
    if (!isValidVietnamesePhone(phone)) {
      reject('Số điện thoại phải gồm 10 chữ số và bắt đầu bằng 03, 05, 07, 08 hoặc 09.');
      return;
    }
    if (!isValidPassword(form.password)) {
      reject('Mật khẩu phải từ 8 đến 32 ký tự, gồm chữ hoa, chữ thường và số.');
      return;
    }
    if (form.confirmPassword !== form.password) {
      reject('Mật khẩu xác nhận không khớp.');
      return;
    }

    setSubmitting(true);
    try {
      await register({
        ho_ten: name,
        email: email.toLowerCase(),
        so_dien_thoai: phone,
        password: form.password,
        confirmPassword: form.confirmPassword,
        vai_tro: form.vai_tro,
      });
      showToast(
        'Đăng ký tài khoản thành công',
        'Vui lòng đăng nhập bằng tài khoản vừa tạo.',
        'success'
      );
      navigate('/login', { replace: true, state: { registeredEmail: email.toLowerCase() } });
    } catch (err) {
      reject(getApiErrorMessage(err, 'Hệ thống đang gặp sự cố tạm thời. Vui lòng thử lại sau ít phút.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-10">
      <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-7 shadow-sm sm:p-8">
        <p className="text-xs font-bold uppercase tracking-wider text-brand-700">Tạo tài khoản mới</p>
        <h1 className="mt-1 text-2xl font-extrabold text-slate-900">Bắt đầu cùng Badminton Connect</h1>
        <p className="mt-1 text-xs text-slate-500">Chọn vai trò Người chơi hoặc Chủ sân đối tác.</p>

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
                Tên hiển thị <span className="text-rose-600">*</span>
              </label>
              <input
                id="reg-name"
                type="text"
                required
                maxLength={50}
                value={form.ho_ten}
                onChange={(e) => updateField('ho_ten', e.target.value)}
                placeholder="NguyenMinhAnh"
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
              />
            </div>

            <div>
              <label htmlFor="reg-phone" className="block text-xs font-semibold text-slate-700">
                Số điện thoại <span className="text-rose-600">*</span>
              </label>
              <input
                id="reg-phone"
                type="tel"
                required
                maxLength={10}
                inputMode="numeric"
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
              required
              value={form.email}
              onChange={(e) => updateField('email', e.target.value)}
              placeholder="ban@gmail.com"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="reg-pass" className="block text-xs font-semibold text-slate-700">
                Mật khẩu <span className="text-rose-600">*</span>
              </label>
              <input
                id="reg-pass"
                type="password"
                required
                maxLength={32}
                value={form.password}
                onChange={(e) => updateField('password', e.target.value)}
                placeholder="8–32 ký tự (chữ hoa + chữ thường + số)"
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
                required
                maxLength={32}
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

