import React, { useState } from 'react';
import { KeyRound, Save, ShieldCheck, UserCheck } from 'lucide-react';
import { ROLE_LABELS, ROLES, SKILL_LEVELS } from '../../constants/domain';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import Badge from '../../components/ui/Badge';
import { getApiErrorMessage, isValidPassword, isValidVietnamesePhone } from '../../utils/authValidation';

/**
 * Trang Quản lý hồ sơ cá nhân & Đổi mật khẩu (`UC-03`).
 * Khắc phục điểm thiếu `TC-06` trên prototype cũ: cho phép cập nhật SĐT, trình độ cầu lông (14 bậc)
 * và đổi mật khẩu bảo mật mà vẫn giữ nguyên điểm uy tín & lịch sử tài khoản.
 */
export default function ProfilePage() {
  const { user, updateProfile, changePassword } = useAuth();
  const { showToast } = useToast();

  const [infoForm, setInfoForm] = useState({
    so_dien_thoai: user?.so_dien_thoai || '',
    id_trinh_do: user?.id_trinh_do ?? '',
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
    const phone = infoForm.so_dien_thoai.trim();
    if (!isValidVietnamesePhone(phone)) {
      showToast('Số điện thoại không hợp lệ', 'Số điện thoại phải gồm 10 chữ số và bắt đầu bằng 03, 05, 07, 08 hoặc 09.', 'warning');
      return;
    }

    setSavingInfo(true);
    try {
      const payload = { so_dien_thoai: phone };
      if (user?.vai_tro === ROLES.PLAYER) {
        payload.id_trinh_do = infoForm.id_trinh_do === '' ? null : Number(infoForm.id_trinh_do);
      }
      await updateProfile(payload);
      showToast('Cập nhật thành công', 'Thông tin hồ sơ cá nhân đã được lưu.', 'success');
    } catch (err) {
      showToast('Không thể cập nhật', getApiErrorMessage(err, 'Đã xảy ra lỗi. Vui lòng thử lại.'), 'danger');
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
    if (!isValidPassword(pwForm.newPassword)) {
      setPwError('Mật khẩu mới phải từ 8 đến 32 ký tự, gồm chữ hoa, chữ thường và số.');
      return;
    }
    if (pwForm.newPassword === pwForm.currentPassword) {
      setPwError('Mật khẩu mới không được trùng mật khẩu hiện tại.');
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
        confirmPassword: pwForm.confirmPassword,
      });
      setPwForm({ currentPassword: '', newPassword: '', confirmPassword: '' });
      showToast('Đổi mật khẩu thành công', 'Mật khẩu mới đã có hiệu lực.', 'success');
    } catch (err) {
      const message = getApiErrorMessage(err, 'Đổi mật khẩu thất bại.');
      setPwError(message);
      if (err?.response?.data?.errors?.mat_khau_hien_tai || message.includes('Mật khẩu hiện tại không chính xác')) {
        setPwForm((prev) => ({ ...prev, currentPassword: '' }));
      } else if (err?.response?.data?.errors?.mat_khau_moi || message.includes('không được trùng mật khẩu cũ')) {
        setPwForm((prev) => ({ ...prev, newPassword: '', confirmPassword: '' }));
      }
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

        {user?.vai_tro === ROLES.PLAYER ? (
          <div className="flex items-center gap-3 rounded-2xl border border-brand-200 bg-brand-50 px-4 py-3">
            <ShieldCheck className="h-7 w-7 text-brand-700" />
            <div>
              <p className="text-xs font-semibold text-brand-800">Điểm uy tín hiện tại</p>
              <p className="text-xl font-extrabold text-brand-900">{user?.diem_uy_tin ?? 90} / 100</p>
            </div>
          </div>
        ) : null}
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
            <label htmlFor="pf-phone" className="block text-xs font-semibold text-slate-700">
              Số điện thoại liên hệ <span className="text-rose-600">*</span>
            </label>
            <input
              id="pf-phone"
              type="tel"
              required
              maxLength={10}
              inputMode="numeric"
              value={infoForm.so_dien_thoai}
              onChange={(e) => setInfoForm((p) => ({ ...p, so_dien_thoai: e.target.value }))}
              placeholder="0901234567"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          {user?.vai_tro === ROLES.PLAYER ? (
            <div>
              <label htmlFor="pf-level" className="block text-xs font-semibold text-slate-700">
                Trình độ cầu lông (bậc 1 cao nhất, bậc 14 mới chơi)
              </label>
              <select
                id="pf-level"
                value={infoForm.id_trinh_do}
                onChange={(e) => setInfoForm((p) => ({ ...p, id_trinh_do: e.target.value }))}
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
              >
                <option value="">Chưa chọn trình độ</option>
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
              maxLength={32}
              value={pwForm.newPassword}
              onChange={(e) => setPwForm((p) => ({ ...p, newPassword: e.target.value }))}
              placeholder="8–32 ký tự (chữ hoa + chữ thường + số)"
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
              maxLength={32}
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

