import React, { useState } from 'react';
import { KeyRound, Save, ShieldCheck, UserCheck } from 'lucide-react';
import { ROLE_LABELS, ROLES, SKILL_LEVELS } from '../../constants/domain';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import Badge from '../../components/ui/Badge';

/**
 * Trang Quản lý hồ sơ cá nhân & Đổi mật khẩu (`UC-03`).
 * Khắc phục điểm thiếu `TC-06` trên prototype cũ: cho phép cập nhật họ tên, SĐT, trình độ cầu lông (14 bậc)
 * và đổi mật khẩu bảo mật mà vẫn giữ nguyên điểm uy tín & lịch sử tài khoản.
 */
export default function ProfilePage() {
  const { user, updateProfile, changePassword } = useAuth();
  const { showToast } = useToast();

  const [infoForm, setInfoForm] = useState({
    ho_ten: user?.ho_ten || '',
    so_dien_thoai: user?.so_dien_thoai || '',
    id_trinh_do: user?.id_trinh_do || 4,
  });
  const [savingInfo, setSavingInfo] = useState(false);

  const [pwForm, setPwForm] = useState({
    currentPassword: '',
    newPassword: '',
    confirmPassword: '',
  });
  const [pwError, setPwError] = useState('');
  const [savingPw, setSavingPw] = useState(false);

  const handleSaveInfo = async (e) => {
    e.preventDefault();
    if (infoForm.ho_ten.trim().length < 2) {
      showToast('Dữ liệu chưa hợp lệ', 'Họ và tên cần tối thiểu 2 ký tự.', 'warning');
      return;
    }
    if (infoForm.so_dien_thoai.trim() && !/^0\d{9,10}$/.test(infoForm.so_dien_thoai.trim())) {
      showToast('Số điện thoại không hợp lệ', 'Số điện thoại cần bắt đầu bằng 0 và gồm 10–11 chữ số.', 'warning');
      return;
    }

    setSavingInfo(true);
    try {
      await updateProfile(infoForm);
      showToast('Cập nhật thành công', 'Thông tin hồ sơ cá nhân đã được lưu.', 'success');
    } catch (err) {
      showToast('Không thể cập nhật', err?.message || 'Đã xảy ra lỗi.', 'danger');
    } finally {
      setSavingInfo(false);
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setPwError('');

    if (!pwForm.currentPassword) {
      setPwError('Vui lòng nhập mật khẩu hiện tại.');
      return;
    }
    if (pwForm.newPassword.length < 8 || !/[A-Za-z]/.test(pwForm.newPassword) || !/\d/.test(pwForm.newPassword)) {
      setPwError('Mật khẩu mới cần tối thiểu 8 ký tự, bao gồm chữ cái và chữ số.');
      return;
    }
    if (pwForm.newPassword !== pwForm.confirmPassword) {
      setPwError('Mật khẩu xác nhận chưa khớp.');
      return;
    }

    setSavingPw(true);
    try {
      await changePassword({
        currentPassword: pwForm.currentPassword,
        newPassword: pwForm.newPassword,
      });
      setPwForm({ currentPassword: '', newPassword: '', confirmPassword: '' });
      showToast('Đổi mật khẩu thành công', 'Mật khẩu mới đã có hiệu lực.', 'success');
    } catch (err) {
      setPwError(err?.response?.data?.detail || err?.message || 'Đổi mật khẩu thất bại.');
    } finally {
      setSavingPw(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Thẻ tóm tắt tài khoản */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div>
          <div className="flex items-center gap-2">
            <Badge variant="primary">UC-03 · Quản lý hồ sơ cá nhân</Badge>
            <Badge variant="success">{ROLE_LABELS[user?.vai_tro] || user?.vai_tro}</Badge>
          </div>
          <h2 className="mt-2 text-xl font-extrabold text-slate-900">{user?.ho_ten}</h2>
          <p className="text-sm text-slate-500">{user?.email}</p>
        </div>

        <div className="flex items-center gap-3 rounded-2xl border border-brand-200 bg-brand-50 px-4 py-3">
          <ShieldCheck className="h-7 w-7 text-brand-700" />
          <div>
            <p className="text-xs font-semibold text-brand-800">Điểm uy tín hiện tại</p>
            <p className="text-xl font-extrabold text-brand-900">{user?.diem_uy_tin ?? 90} / 100</p>
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Form thông tin cá nhân */}
        <form
          onSubmit={handleSaveInfo}
          className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
            <UserCheck className="h-5 w-5 text-brand-700" />
            <h3 className="text-base font-bold text-slate-900">Thông tin cá nhân</h3>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600">Email đăng nhập (cố định)</label>
            <input
              type="email"
              value={user?.email || ''}
              disabled
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-100 px-3 py-2 text-sm text-slate-500"
            />
          </div>

          <div>
            <label htmlFor="pf-name" className="block text-xs font-semibold text-slate-700">
              Họ và tên <span className="text-rose-600">*</span>
            </label>
            <input
              id="pf-name"
              type="text"
              value={infoForm.ho_ten}
              onChange={(e) => setInfoForm((p) => ({ ...p, ho_ten: e.target.value }))}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          <div>
            <label htmlFor="pf-phone" className="block text-xs font-semibold text-slate-700">
              Số điện thoại liên hệ
            </label>
            <input
              id="pf-phone"
              type="tel"
              value={infoForm.so_dien_thoai}
              onChange={(e) => setInfoForm((p) => ({ ...p, so_dien_thoai: e.target.value }))}
              placeholder="0901234567"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          {user?.vai_tro === ROLES.PLAYER ? (
            <div>
              <label htmlFor="pf-level" className="block text-xs font-semibold text-slate-700">
                Trình độ cầu lông (14 bậc chuẩn hóa)
              </label>
              <select
                id="pf-level"
                value={infoForm.id_trinh_do}
                onChange={(e) => setInfoForm((p) => ({ ...p, id_trinh_do: Number(e.target.value) }))}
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

          <button
            type="submit"
            disabled={savingInfo}
            className="inline-flex items-center gap-2 rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-60"
          >
            <Save className="h-4 w-4" />
            <span>{savingInfo ? 'Đang lưu...' : 'Lưu thông tin hồ sơ'}</span>
          </button>
        </form>

        {/* Form đổi mật khẩu */}
        <form
          onSubmit={handleChangePassword}
          className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
            <KeyRound className="h-5 w-5 text-brand-700" />
            <h3 className="text-base font-bold text-slate-900">Đổi mật khẩu bảo mật</h3>
          </div>

          {pwError ? (
            <p className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-medium text-rose-700">
              {pwError}
            </p>
          ) : null}

          <div>
            <label htmlFor="pw-cur" className="block text-xs font-semibold text-slate-700">
              Mật khẩu hiện tại <span className="text-rose-600">*</span>
            </label>
            <input
              id="pw-cur"
              type="password"
              value={pwForm.currentPassword}
              onChange={(e) => setPwForm((p) => ({ ...p, currentPassword: e.target.value }))}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          <div>
            <label htmlFor="pw-new" className="block text-xs font-semibold text-slate-700">
              Mật khẩu mới <span className="text-rose-600">*</span>
            </label>
            <input
              id="pw-new"
              type="password"
              value={pwForm.newPassword}
              onChange={(e) => setPwForm((p) => ({ ...p, newPassword: e.target.value }))}
              placeholder="Tối thiểu 8 ký tự, gồm chữ và số"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          <div>
            <label htmlFor="pw-cfm" className="block text-xs font-semibold text-slate-700">
              Xác nhận mật khẩu mới <span className="text-rose-600">*</span>
            </label>
            <input
              id="pw-cfm"
              type="password"
              value={pwForm.confirmPassword}
              onChange={(e) => setPwForm((p) => ({ ...p, confirmPassword: e.target.value }))}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          <button
            type="submit"
            disabled={savingPw}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
          >
            <KeyRound className="h-4 w-4" />
            <span>{savingPw ? 'Đang xử lý...' : 'Cập nhật mật khẩu'}</span>
          </button>
        </form>
      </div>
    </div>
  );
}

