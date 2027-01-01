import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Pencil, Plus, Save, Wrench } from 'lucide-react';
import FacilityInfoFields from '../../components/facility/FacilityInfoFields';
import FacilityLocationFields from '../../components/facility/FacilityLocationFields';
import Badge from '../../components/ui/Badge';
import FileUploader from '../../components/ui/FileUploader';
import FormField from '../../components/ui/FormField';
import MockDataNotice from '../../components/ui/MockDataNotice';
import Modal from '../../components/ui/Modal';
import { COURT_STATUS, COURT_TYPES, FACILITY_STATUS, MAX_UPLOAD_MB, PHOTO_TYPES, REVIEW_DAYS } from '../../constants/facility';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import { FACILITY_IS_MOCK, facilityService } from '../../services/facilityService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { validateCourt, validateFacilityInfo } from '../../utils/facilityValidation';

const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';
const primaryBtn =
  'inline-flex items-center gap-2 rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-60';
const secondaryBtn =
  'inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60';
const SAVE_FAILED = 'Không thể lưu dữ liệu do sự cố kết nối máy chủ, vui lòng thử lại sau.';

function InfoForm({ facility, onSave }) {
  const { showToast } = useToast();
  const [form, setForm] = useState(facility);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const handleChange = (patch) => setForm((prev) => ({ ...prev, ...patch }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    const nextErrors = validateFacilityInfo(form);
    setErrors(nextErrors);
    const [firstInvalid] = Object.keys(nextErrors);
    if (firstInvalid) {
      document.getElementById(firstInvalid)?.focus();
      return;
    }
    setSaving(true);
    try {
      setForm(await onSave(form));
      showToast('Cập nhật thông tin và sơ đồ sân thành công');
    } catch (err) {
      showToast('Không thể cập nhật', getApiErrorMessage(err, SAVE_FAILED), 'danger');
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} noValidate className={`${cardClass} space-y-4`}>
      <h2 className="text-base font-bold text-slate-900">Thông tin cơ sở</h2>
      <FacilityInfoFields form={form} errors={errors} onChange={handleChange} />
      <div>
        <h3 className="text-sm font-bold text-slate-900">Vị trí trên bản đồ</h3>
        <FacilityLocationFields form={form} errors={errors} onChange={handleChange} />
      </div>
      <FileUploader
        label="Ảnh thực tế cơ sở"
        accept={PHOTO_TYPES}
        maxSizeMb={MAX_UPLOAD_MB}
        files={form.anh}
        onChange={(anh) => handleChange({ anh })}
      />
      <div className="flex justify-end">
        <button type="submit" disabled={saving} className={primaryBtn}>
          <Save className="h-4 w-4" />
          {saving ? 'Đang lưu...' : 'Lưu thay đổi'}
        </button>
      </div>
    </form>
  );
}

function CourtModal({ court, courts, onClose, onSave }) {
  const [form, setForm] = useState(court);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const bind = (name) => ({
    value: form[name],
    onChange: (e) => {
      setForm((prev) => ({ ...prev, [name]: e.target.value }));
      setErrors({});
    },
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    const nextErrors = validateCourt(form, courts, form.id);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length) return;
    setSaving(true);
    try {
      await onSave(form);
    } catch (err) {
      setErrors({ chung: getApiErrorMessage(err, SAVE_FAILED) });
      setSaving(false);
    }
  };

  return (
    <Modal isOpen onClose={onClose} title={court.id ? `Sửa ${court.ten}` : 'Thêm sân con'}>
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <FormField id="court-ten" label="Tên sân con" required error={errors.ten}>
          {(props) => <input type="text" autoFocus placeholder="Sân 5" {...props} {...bind('ten')} />}
        </FormField>
        <FormField id="court-loai" label="Loại sân" required>
          {(props) => (
            <select {...props} {...bind('loai_san')}>
              {Object.entries(COURT_TYPES).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          )}
        </FormField>
        <FormField id="court-mo-ta" label="Mô tả" hint="Ví dụ: loại thảm, ánh sáng" error={errors.mo_ta}>
          {(props) => <input type="text" {...props} {...bind('mo_ta')} />}
        </FormField>
        {errors.chung ? (
          <p role="alert" className="text-sm font-medium text-rose-600">
            {errors.chung}
          </p>
        ) : null}
        <div className="flex justify-end gap-2.5">
          <button type="button" onClick={onClose} className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
            Hủy
          </button>
          <button type="submit" disabled={saving} className={primaryBtn}>
            {saving ? 'Đang lưu...' : 'Lưu sân con'}
          </button>
        </div>
      </form>
    </Modal>
  );
}

function CourtGrid({ facility, ownerId, onUpdated }) {
  const { showToast } = useToast();
  const [editing, setEditing] = useState(null);
  const [busyId, setBusyId] = useState(null);

  const handleToggle = async (court) => {
    setBusyId(court.id);
    try {
      const status = court.trang_thai === 'HOAT_DONG' ? 'BAO_TRI' : 'HOAT_DONG';
      onUpdated(await facilityService.setCourtStatus(ownerId, facility.id, court.id, status));
      showToast('Cập nhật thông tin và sơ đồ sân thành công', `${court.ten}: ${COURT_STATUS[status]}`);
    } catch (err) {
      showToast('Không thể đổi trạng thái', getApiErrorMessage(err, SAVE_FAILED), 'danger');
    } finally {
      setBusyId(null);
    }
  };

  const handleSaveCourt = async (court) => {
    onUpdated(await facilityService.saveCourt(ownerId, facility.id, court));
    setEditing(null);
    showToast('Cập nhật thông tin và sơ đồ sân thành công');
  };

  return (
    <section className={cardClass}>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-base font-bold text-slate-900">Sơ đồ sân con ({facility.san_con.length})</h2>
        <button type="button" onClick={() => setEditing({ ten: '', loai_san: 'TIEU_CHUAN', mo_ta: '' })} className={primaryBtn}>
          <Plus className="h-4 w-4" />
          Thêm sân con
        </button>
      </div>
      <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {facility.san_con.map((court) => {
          const active = court.trang_thai === 'HOAT_DONG';
          return (
            <li
              key={court.id}
              className={`flex flex-col rounded-xl border-2 p-4 ${active ? 'border-emerald-300 bg-emerald-50' : 'border-orange-300 bg-orange-50'}`}
            >
              <div className="flex items-start justify-between gap-2">
                <h3 className="min-w-0 break-words text-sm font-bold text-slate-900">{court.ten}</h3>
                <span className={`shrink-0 text-xs font-bold ${active ? 'text-emerald-700' : 'text-orange-700'}`}>
                  {COURT_STATUS[court.trang_thai]}
                </span>
              </div>
              <p className="mt-1 flex-1 break-words text-xs text-slate-600">
                {COURT_TYPES[court.loai_san]}
                {court.mo_ta ? ` · ${court.mo_ta}` : ''}
              </p>
              <div className="mt-3 flex flex-wrap gap-2">
                <button type="button" onClick={() => setEditing(court)} className={secondaryBtn} aria-label={`Sửa ${court.ten}`}>
                  <Pencil className="h-3.5 w-3.5" />
                  Sửa
                </button>
                <button type="button" disabled={busyId === court.id} onClick={() => handleToggle(court)} className={secondaryBtn}>
                  <Wrench className="h-3.5 w-3.5" />
                  {active ? 'Chuyển bảo trì' : 'Mở lại sân'}
                </button>
              </div>
            </li>
          );
        })}
      </ul>
      {editing ? (
        <CourtModal court={editing} courts={facility.san_con} onClose={() => setEditing(null)} onSave={handleSaveCourt} />
      ) : null}
    </section>
  );
}

/** Trang Quản lý thông tin & sơ đồ sân (`UC-17`). */
export default function FacilitiesPage() {
  const { user } = useAuth();
  const [facilities, setFacilities] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [loadError, setLoadError] = useState('');
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let ignore = false;
    setLoadError('');
    facilityService
      .listMine(user.id)
      .then((list) => {
        if (ignore) return;
        setFacilities(list);
        setSelectedId((prev) => prev ?? list[0]?.id ?? null);
      })
      .catch((err) => {
        if (!ignore) setLoadError(getApiErrorMessage(err, 'Không tải được danh sách cơ sở sân.'));
      });
    return () => {
      ignore = true;
    };
  }, [user.id, reloadKey]);

  const handleUpdated = (updated) => {
    setFacilities((prev) => prev.map((f) => (f.id === updated.id ? updated : f)));
    return updated;
  };

  const selected = facilities?.find((f) => f.id === selectedId);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-extrabold text-slate-900">Cơ sở &amp; Sơ đồ sân</h1>
          <p className="mt-1 text-sm text-slate-600">Chọn một cơ sở để xem trạng thái hoặc chỉnh sửa.</p>
        </div>
        <Link to="/owner/facility-register" className={primaryBtn}>
          <Plus className="h-4 w-4" />
          Đăng ký cơ sở mới
        </Link>
      </div>
      {FACILITY_IS_MOCK ? <MockDataNotice /> : null}

      {loadError ? (
        <div role="alert" className={cardClass}>
          <p className="text-sm text-rose-700">{loadError}</p>
          <button type="button" onClick={() => setReloadKey((k) => k + 1)} className={`${secondaryBtn} mt-3`}>
            Thử lại
          </button>
        </div>
      ) : !facilities ? (
        <p className="text-sm text-slate-500">Đang tải...</p>
      ) : !facilities.length ? (
        <p className={`${cardClass} text-sm text-slate-600`}>Bạn chưa có cơ sở nào. Hãy đăng ký cơ sở đầu tiên.</p>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {facilities.map((f) => {
              const status = FACILITY_STATUS[f.trang_thai];
              return (
                <button
                  key={f.id}
                  type="button"
                  aria-pressed={f.id === selectedId}
                  onClick={() => setSelectedId(f.id)}
                  className={`rounded-2xl border-2 bg-white p-4 text-left transition ${
                    f.id === selectedId ? 'border-brand-600' : 'border-slate-200 hover:border-slate-300'
                  }`}
                >
                  <span className="block break-words text-sm font-bold text-slate-900">{f.ten}</span>
                  <span className="mt-0.5 block break-words text-xs text-slate-500">
                    {f.dia_chi}, {f.quan_huyen}
                  </span>
                  <Badge variant={status.variant} className="mt-2">
                    {status.label}
                  </Badge>
                </button>
              );
            })}
          </div>

          {!selected ? null : selected.trang_thai === 'DANG_HOAT_DONG' ? (
            <>
              <CourtGrid facility={selected} ownerId={user.id} onUpdated={handleUpdated} />
              <InfoForm
                key={selected.id}
                facility={selected}
                onSave={async (form) => handleUpdated(await facilityService.updateInfo(user.id, selected.id, form))}
              />
            </>
          ) : (
            <div className={`${cardClass} text-sm text-slate-700`}>
              <p>
                {selected.trang_thai === 'CHO_DUYET'
                  ? `Hồ sơ đang chờ Quản trị viên duyệt, dự kiến trong ${REVIEW_DAYS} ngày. Bạn chỉnh sửa được thông tin và sân con sau khi hồ sơ được duyệt.`
                  : 'Cơ sở này hiện không hoạt động nên chưa chỉnh sửa được.'}
              </p>
              {selected.ly_do_tu_choi ? (
                <p className="mt-2">
                  <strong>Lý do:</strong> {selected.ly_do_tu_choi}
                </p>
              ) : null}
              {selected.trang_thai === 'TU_CHOI' ? (
                <p className="mt-2">Muốn nộp lại, bạn hãy đăng ký một hồ sơ mới.</p>
              ) : null}
            </div>
          )}
        </>
      )}
    </div>
  );
}
