import React, { useEffect, useState } from 'react';
import { Lock, Unlock } from 'lucide-react';
import Badge from '../../components/ui/Badge';
import FormField from '../../components/ui/FormField';
import MockDataNotice from '../../components/ui/MockDataNotice';
import Modal from '../../components/ui/Modal';
import { ROLE_LABELS, ROLES } from '../../constants/domain';
import { useToast } from '../../contexts/ToastContext';
import { USER_ADMIN_IS_MOCK, userAdminService } from '../../services/userAdminService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { formatDateTime, normalizeText } from '../../utils/format';

const LOW_REPUTATION = 60; // BR-116
const REASON_MAX = 500; // lich_su_khoa_tai_khoan.ly_do
const LOCK_OPTIONS = { 7: 'Khóa tạm thời 7 ngày', 30: 'Khóa tạm thời 30 ngày', forever: 'Khóa vĩnh viễn' };
const REPUTATION_REASONS = {
  HOAN_THANH_TRAN: 'Hoàn thành trận',
  HUY_SAT_GIO: 'Hủy sát giờ',
  RUT_KEO_SAT_GIO: 'Rút kèo sát giờ',
  DEN_MUON_HOAC_VANG: 'Đến muộn hoặc vắng mặt',
  DANH_GIA_TOT: 'Được đánh giá tốt',
  DANH_GIA_THAP: 'Bị đánh giá thấp',
  DIEU_CHINH_KHIEU_NAI: 'Điều chỉnh sau khiếu nại',
};
const LOCK_LABELS = { TAM_KHOA: 'Tạm khóa', KHOA_VINH_VIEN: 'Khóa vĩnh viễn', MO_KHOA: 'Mở khóa' };
const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';

/** Tạm khóa đã hết hạn thì coi như đang hoạt động, giống cách backend xử lý. */
const isLocked = (u) =>
  u.trang_thai === 'KHOA_VINH_VIEN' || (u.trang_thai === 'TAM_KHOA' && new Date(u.khoa_den) > new Date());
const isLowReputation = (u) => u.vai_tro === ROLES.PLAYER && u.diem_uy_tin < LOW_REPUTATION;

function StatusBadge({ user }) {
  if (!isLocked(user)) return <Badge variant="success">Hoạt động</Badge>;
  return (
    <Badge variant="danger">
      {user.trang_thai === 'KHOA_VINH_VIEN' ? 'Khóa vĩnh viễn' : `Khóa đến ${formatDateTime(user.khoa_den)}`}
    </Badge>
  );
}

function History({ title, items, emptyText, render }) {
  return (
    <section>
      <h4 className="mb-1.5 text-sm font-bold text-slate-900">{title}</h4>
      {!items.length ? (
        <p className="text-sm text-slate-500">{emptyText}</p>
      ) : (
        <ul className="divide-y divide-slate-100 text-sm text-slate-700">
          {items.map((item) => (
            <li key={item.id} className="py-2">
              <span className="block text-xs text-slate-500">{formatDateTime(item.ngay_tao)}</span>
              <span className="break-words">{render(item)}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function SanctionForm({ user, onSubmit, onCancel }) {
  const locked = isLocked(user);
  const [duration, setDuration] = useState('7');
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const text = reason.trim();
    if (!text) {
      setError(
        locked
          ? 'Vui lòng nhập lý do mở khóa.'
          : 'Bắt buộc nhập lý do xử phạt vi phạm để bảo đảm tính minh bạch và lưu hồ sơ kiểm toán.'
      );
      return;
    }
    setSaving(true);
    const message = await onSubmit(locked, duration === 'forever' ? null : Number(duration), text);
    if (message) {
      setError(message);
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-4">
      {locked ? null : (
        <FormField id="lock-duration" label="Hình thức khóa" required>
          {(props) => (
            <select {...props} value={duration} onChange={(e) => setDuration(e.target.value)}>
              {Object.entries(LOCK_OPTIONS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          )}
        </FormField>
      )}
      <FormField id="lock-reason" label={locked ? 'Lý do mở khóa' : 'Lý do xử phạt'} required error={error}>
        {(props) => (
          <textarea
            rows={3}
            maxLength={REASON_MAX}
            {...props}
            value={reason}
            onChange={(e) => {
              setReason(e.target.value);
              setError('');
            }}
          />
        )}
      </FormField>
      <div className="flex justify-end gap-2.5">
        <button type="button" onClick={onCancel} className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
          Quay lại
        </button>
        <button
          type="submit"
          disabled={saving}
          className={`rounded-xl px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60 ${
            locked ? 'bg-brand-700 hover:bg-brand-800' : 'bg-rose-600 hover:bg-rose-700'
          }`}
        >
          {locked ? 'Xác nhận mở khóa' : 'Xác nhận áp dụng chế tài'}
        </button>
      </div>
    </form>
  );
}

function UserModal({ user, onClose, onSanction }) {
  const [sanctioning, setSanctioning] = useState(false);
  const locked = isLocked(user);
  const count = (reason) => user.lich_su_uy_tin.filter((x) => x.ly_do === reason).length;
  const facts = [
    ['Email', user.email],
    ['Số điện thoại', user.so_dien_thoai],
    ['Vai trò', ROLE_LABELS[user.vai_tro]],
    ['Ngày tham gia', formatDateTime(user.ngay_tao)],
  ];
  if (user.vai_tro === ROLES.PLAYER) {
    facts.push(
      ['Điểm uy tín', `${user.diem_uy_tin}/100`],
      [
        'Vi phạm',
        `${count('HUY_SAT_GIO') + count('RUT_KEO_SAT_GIO')} lần hủy/rút sát giờ, ${count('DEN_MUON_HOAC_VANG')} lần muộn/vắng, ${user.so_lan_bi_khieu_nai} lần bị khiếu nại`,
      ]
    );
  }

  return (
    <Modal isOpen onClose={onClose} title={user.ten_hien_thi} maxWidth="max-w-2xl">
      {sanctioning ? (
        <SanctionForm
          user={user}
          onCancel={() => setSanctioning(false)}
          onSubmit={async (...args) => {
            const message = await onSanction(user, ...args);
            if (!message) setSanctioning(false);
            return message;
          }}
        />
      ) : (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <StatusBadge user={user} />
            <button
              type="button"
              onClick={() => setSanctioning(true)}
              className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold text-white ${
                locked ? 'bg-brand-700 hover:bg-brand-800' : 'bg-rose-600 hover:bg-rose-700'
              }`}
            >
              {locked ? <Unlock className="h-4 w-4" /> : <Lock className="h-4 w-4" />}
              {locked ? 'Mở khóa tài khoản' : 'Khóa tài khoản'}
            </button>
          </div>
          <dl className="grid gap-3 text-sm sm:grid-cols-2">
            {facts.map(([label, value]) => (
              <div key={label}>
                <dt className="text-xs text-slate-500">{label}</dt>
                <dd className="break-words font-medium text-slate-900">{value}</dd>
              </div>
            ))}
          </dl>
          {user.vai_tro === ROLES.PLAYER ? (
            <>
              <History
                title="Biến động điểm uy tín"
                items={user.lich_su_uy_tin}
                emptyText="Chưa có biến động."
                render={(x) => (
                  <>
                    <strong className={x.thay_doi > 0 ? 'text-emerald-700' : 'text-rose-700'}>
                      {x.thay_doi > 0 ? '+' : ''}
                      {x.thay_doi}
                    </strong>{' '}
                    (còn {x.diem_sau}) · {REPUTATION_REASONS[x.ly_do]} · {x.nguon}
                  </>
                )}
              />
              <History
                title="Đơn đặt sân gần đây"
                items={user.lich_su_dat_san}
                emptyText="Chưa có đơn đặt sân."
                render={(x) => `#${x.id} · ${x.mo_ta} · ${x.trang_thai}`}
              />
              <History
                title="Kèo ghép gần đây"
                items={user.lich_su_keo}
                emptyText="Chưa tham gia kèo nào."
                render={(x) => `#${x.id} · ${x.mo_ta} · ${x.trang_thai}`}
              />
            </>
          ) : null}
          <History
            title="Lịch sử chế tài"
            items={user.lich_su_khoa}
            emptyText="Chưa từng bị khóa."
            render={(x) => `${LOCK_LABELS[x.loai]}${x.khoa_den ? ` đến ${formatDateTime(x.khoa_den)}` : ''}: ${x.ly_do}`}
          />
        </div>
      )}
    </Modal>
  );
}

/** Trang Quản lý tài khoản người dùng & chế tài (`UC-26`). */
export default function UsersPage() {
  const { showToast } = useToast();
  const [users, setUsers] = useState(null);
  const [loadError, setLoadError] = useState('');
  const [filters, setFilters] = useState({ keyword: '', role: '', status: '', low: false });
  const [selectedId, setSelectedId] = useState(null);

  useEffect(() => {
    let ignore = false;
    userAdminService
      .list()
      .then((list) => !ignore && setUsers(list))
      .catch((err) => !ignore && setLoadError(getApiErrorMessage(err, 'Không tải được danh sách người dùng. Vui lòng tải lại trang.')));
    return () => {
      ignore = true;
    };
  }, []);

  const visible = (users ?? []).filter(
    (u) =>
      normalizeText(`${u.ten_hien_thi} ${u.email} ${u.so_dien_thoai}`).includes(normalizeText(filters.keyword)) &&
      (!filters.role || u.vai_tro === filters.role) &&
      (!filters.status || (filters.status === 'locked') === isLocked(u)) &&
      (!filters.low || isLowReputation(u))
  );
  const selected = users?.find((u) => u.id === selectedId);

  /** Trả về thông báo lỗi, hoặc undefined khi thành công. */
  const handleSanction = async (user, locked, days, reason) => {
    try {
      const updated = locked
        ? await userAdminService.unlock(user.id, reason)
        : await userAdminService.lock(user.id, days, reason);
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
      showToast(locked ? 'Mở khóa tài khoản thành công' : 'Áp dụng chế tài tài khoản thành công', user.ten_hien_thi);
      return undefined;
    } catch (err) {
      return getApiErrorMessage(err, 'Không thể cập nhật tài khoản, vui lòng thử lại sau.');
    }
  };

  const setFilter = (patch) => setFilters((prev) => ({ ...prev, ...patch }));

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-extrabold text-slate-900">Quản lý người dùng</h1>
        <p className="mt-1 text-sm text-slate-600">Chọn một tài khoản để xem chi tiết, khóa hoặc mở khóa.</p>
      </div>
      {USER_ADMIN_IS_MOCK ? <MockDataNotice /> : null}

      <div className={`${cardClass} grid gap-4 sm:grid-cols-3`}>
        <FormField id="user-keyword" label="Tên, số điện thoại hoặc email">
          {(props) => <input type="search" {...props} value={filters.keyword} onChange={(e) => setFilter({ keyword: e.target.value })} />}
        </FormField>
        <FormField id="user-role" label="Vai trò">
          {(props) => (
            <select {...props} value={filters.role} onChange={(e) => setFilter({ role: e.target.value })}>
              <option value="">Tất cả</option>
              {[ROLES.PLAYER, ROLES.OWNER].map((r) => (
                <option key={r} value={r}>
                  {ROLE_LABELS[r]}
                </option>
              ))}
            </select>
          )}
        </FormField>
        <FormField id="user-status" label="Trạng thái">
          {(props) => (
            <select {...props} value={filters.status} onChange={(e) => setFilter({ status: e.target.value })}>
              <option value="">Tất cả</option>
              <option value="active">Hoạt động</option>
              <option value="locked">Đang bị khóa</option>
            </select>
          )}
        </FormField>
        <label className="flex items-center gap-2 text-sm font-medium text-slate-700 sm:col-span-3">
          <input type="checkbox" className="accent-brand-700" checked={filters.low} onChange={(e) => setFilter({ low: e.target.checked })} />
          Chỉ hiện người chơi có điểm uy tín dưới {LOW_REPUTATION}
        </label>
      </div>

      {loadError ? (
        <p role="alert" className={`${cardClass} text-sm text-rose-700`}>
          {loadError}
        </p>
      ) : !users ? (
        <p className="text-sm text-slate-500">Đang tải...</p>
      ) : (
        <>
          <p role="status" className="text-sm font-semibold text-slate-700">
            {visible.length} tài khoản
          </p>
          <ul className="space-y-2.5">
            {visible.map((u) => (
              <li key={u.id}>
                <button
                  type="button"
                  onClick={() => setSelectedId(u.id)}
                  className="grid w-full gap-2 rounded-2xl border border-slate-200 bg-white p-4 text-left text-sm shadow-sm hover:border-brand-600 sm:grid-cols-[minmax(0,2fr)_1fr_1fr_minmax(0,1.5fr)] sm:items-center"
                >
                  <span className="min-w-0">
                    <span className="block break-words font-bold text-slate-900">{u.ten_hien_thi}</span>
                    <span className="block break-all text-xs text-slate-500">
                      {u.email} · {u.so_dien_thoai}
                    </span>
                  </span>
                  <span className="text-slate-700">{ROLE_LABELS[u.vai_tro]}</span>
                  <span className={isLowReputation(u) ? 'font-bold text-rose-700' : 'text-slate-700'}>
                    {u.vai_tro === ROLES.PLAYER ? `${u.diem_uy_tin} điểm` : ''}
                  </span>
                  <span>
                    <StatusBadge user={u} />
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
      {selected ? <UserModal key={selected.id} user={selected} onClose={() => setSelectedId(null)} onSanction={handleSanction} /> : null}
    </div>
  );
}
