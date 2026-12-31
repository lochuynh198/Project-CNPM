import React, { useEffect, useState } from 'react';
import { CheckCircle2, FileText, XCircle } from 'lucide-react';
import FacilityLocation from '../../components/facility/FacilityLocation';
import Badge from '../../components/ui/Badge';
import FormField from '../../components/ui/FormField';
import MockDataNotice from '../../components/ui/MockDataNotice';
import Modal from '../../components/ui/Modal';
import PhotoGallery from '../../components/ui/PhotoGallery';
import { AMENITIES, REVIEW_DAYS } from '../../constants/facility';
import { useToast } from '../../contexts/ToastContext';
import { FACILITY_IS_MOCK, facilityService } from '../../services/facilityService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { formatDateTime } from '../../utils/format';

const REJECT_CATEGORIES = ['Thiếu giấy tờ', 'Ảnh không đạt chuẩn', 'Địa chỉ không xác thực'];
const REASON_MAX = 500; // co_so_san.ly_do_tu_choi
const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';

const deadline = (facility) => new Date(facility.ngay_tao).getTime() + REVIEW_DAYS * 86400000;

function RejectModal({ facility, onClose, onConfirm }) {
  const [category, setCategory] = useState(REJECT_CATEGORIES[0]);
  const [detail, setDetail] = useState('');
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const reason = `${category}: ${detail.trim()}`;
    if (!detail.trim()) {
      setError('Vui lòng nhập giải trình chi tiết.');
      return;
    }
    if (reason.length > REASON_MAX) {
      setError(`Lý do quá dài, tối đa ${REASON_MAX} ký tự tính cả danh mục.`);
      return;
    }
    setSaving(true);
    if (!(await onConfirm(reason))) setSaving(false);
  };

  return (
    <Modal isOpen onClose={onClose} title="Từ chối hồ sơ" subtitle={facility.ten}>
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <FormField id="reject-category" label="Danh mục lý do" required>
          {(props) => (
            <select {...props} value={category} onChange={(e) => setCategory(e.target.value)}>
              {REJECT_CATEGORIES.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          )}
        </FormField>
        <FormField id="reject-detail" label="Giải trình chi tiết" required hint="Chủ sân sẽ đọc được nội dung này." error={error}>
          {(props) => (
            <textarea
              rows={4}
              {...props}
              value={detail}
              onChange={(e) => {
                setDetail(e.target.value);
                setError('');
              }}
            />
          )}
        </FormField>
        <div className="flex justify-end gap-2.5">
          <button type="button" onClick={onClose} className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
            Hủy
          </button>
          <button type="submit" disabled={saving} className="rounded-xl bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-rose-700 disabled:opacity-60">
            Xác nhận từ chối
          </button>
        </div>
      </form>
    </Modal>
  );
}

function ApproveModal({ facility, onClose, onConfirm }) {
  const [saving, setSaving] = useState(false);
  const handleConfirm = async () => {
    setSaving(true);
    if (!(await onConfirm())) setSaving(false);
  };
  return (
    <Modal isOpen onClose={onClose} title="Phê duyệt kích hoạt" subtitle={facility.ten}>
      <p className="text-sm text-slate-700">
        Sau khi phê duyệt, sân sẽ hiện trong trang tìm sân và Chủ sân có thể cấu hình sân con, bảng giá.
      </p>
      <div className="mt-5 flex justify-end gap-2.5">
        <button type="button" onClick={onClose} className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
          Hủy
        </button>
        <button type="button" disabled={saving} onClick={handleConfirm} className="rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-60">
          Xác nhận phê duyệt
        </button>
      </div>
    </Modal>
  );
}

function FacilityDossier({ facility, onAction }) {
  const info = [
    ['Người đại diện', facility.ten_chu_san],
    ['Số điện thoại', facility.sdt_chu_san],
    ['Email', facility.email_chu_san],
    ['Hotline sân', facility.so_dien_thoai || 'Không có'],
    ['Số sân con', facility.san_con.length],
    ['Giờ hoạt động', `${facility.gio_mo}–${facility.gio_dong}`],
    [
      'Tiện ích',
      AMENITIES.filter((a) => facility.tien_ich.includes(a.id))
        .map((a) => a.ten)
        .join(', ') || 'Không có',
    ],
    ['Gửi lúc', formatDateTime(facility.ngay_tao)],
  ];
  return (
    <article className={`${cardClass} min-w-0 space-y-6`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <h2 className="min-w-0 break-words text-lg font-extrabold text-slate-900">{facility.ten}</h2>
        <div className="flex flex-wrap gap-2.5">
          <button type="button" onClick={() => onAction('reject')} className="inline-flex items-center gap-2 rounded-xl border border-rose-300 px-4 py-2.5 text-sm font-semibold text-rose-700 hover:bg-rose-50">
            <XCircle className="h-4 w-4" />
            Từ chối hồ sơ
          </button>
          <button type="button" onClick={() => onAction('approve')} className="inline-flex items-center gap-2 rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800">
            <CheckCircle2 className="h-4 w-4" />
            Phê duyệt kích hoạt
          </button>
        </div>
      </div>
      <dl className="grid gap-x-6 gap-y-3 text-sm sm:grid-cols-2">
        {info.map(([label, value]) => (
          <div key={label}>
            <dt className="text-xs text-slate-500">{label}</dt>
            <dd className="break-words font-medium text-slate-900">{value}</dd>
          </div>
        ))}
      </dl>
      {facility.mo_ta ? <p className="whitespace-pre-line break-words text-sm text-slate-700">{facility.mo_ta}</p> : null}
      <section>
        <h3 className="mb-2 text-sm font-bold text-slate-900">Giấy phép kinh doanh</h3>
        {facility.gpkd.previewUrl ? (
          <PhotoGallery photos={[facility.gpkd]} />
        ) : (
          <p className="flex items-center gap-2 text-sm text-slate-700">
            <FileText className="h-5 w-5 shrink-0 text-slate-500" />
            <span className="min-w-0 break-all">{facility.gpkd.name}</span>
            <span className="text-xs text-slate-500">(dữ liệu mẫu không lưu nội dung tệp PDF)</span>
          </p>
        )}
      </section>
      <section>
        <h3 className="mb-2 text-sm font-bold text-slate-900">Ảnh thực tế</h3>
        <PhotoGallery photos={facility.anh} />
      </section>
      <section>
        <h3 className="mb-2 text-sm font-bold text-slate-900">Vị trí</h3>
        <FacilityLocation facility={facility} />
      </section>
    </article>
  );
}

/** Trang Kiểm duyệt sân đăng ký mới (`UC-25`). */
export default function FacilityReviewPage() {
  const { showToast } = useToast();
  const [pending, setPending] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [action, setAction] = useState(null);
  const [loadError, setLoadError] = useState('');

  useEffect(() => {
    let ignore = false;
    facilityService
      .listPending()
      .then((list) => !ignore && setPending(list))
      .catch((err) => !ignore && setLoadError(getApiErrorMessage(err, 'Không tải được danh sách hồ sơ. Vui lòng tải lại trang.')));
    return () => {
      ignore = true;
    };
  }, []);

  const selected = pending?.find((f) => f.id === selectedId) ?? pending?.[0];

  /** Trả về true khi xử lý xong để hộp thoại biết đã đóng. */
  const handleReview = async (reason = '') => {
    try {
      await facilityService.review(selected.id, reason);
      setPending((prev) => prev.filter((f) => f.id !== selected.id));
      setAction(null);
      showToast(reason ? 'Đã từ chối hồ sơ' : 'Phê duyệt cơ sở sân thành công', selected.ten);
      return true;
    } catch (err) {
      showToast(
        'Không thể xử lý hồ sơ',
        getApiErrorMessage(err, 'Không thể phê duyệt cơ sở do sự cố kết nối máy chủ, vui lòng thử lại sau.'),
        'danger'
      );
      return false;
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-extrabold text-slate-900">Kiểm duyệt cơ sở sân</h1>
        <p className="mt-1 text-sm text-slate-600">Hồ sơ gửi trước hiện trước. Thời hạn duyệt là {REVIEW_DAYS} ngày.</p>
      </div>
      {FACILITY_IS_MOCK ? <MockDataNotice /> : null}
      {loadError ? (
        <p role="alert" className={`${cardClass} text-sm text-rose-700`}>
          {loadError}
        </p>
      ) : !pending ? (
        <p className="text-sm text-slate-500">Đang tải...</p>
      ) : !selected ? (
        <p className={`${cardClass} text-sm text-slate-600`}>Không còn hồ sơ nào chờ duyệt.</p>
      ) : (
        <div className="grid items-start gap-5 lg:grid-cols-[18rem_minmax(0,1fr)]">
          <ul className="space-y-2.5" aria-label={`${pending.length} hồ sơ chờ duyệt`}>
            {pending.map((f) => {
              const overdue = deadline(f) < Date.now();
              return (
                <li key={f.id}>
                  <button
                    type="button"
                    aria-pressed={f.id === selected.id}
                    onClick={() => setSelectedId(f.id)}
                    className={`w-full rounded-2xl border-2 bg-white p-4 text-left ${
                      f.id === selected.id ? 'border-brand-600' : 'border-slate-200 hover:border-slate-300'
                    }`}
                  >
                    <span className="block break-words text-sm font-bold text-slate-900">{f.ten}</span>
                    <span className="mb-2 mt-0.5 block text-xs text-slate-500">{f.quan_huyen}</span>
                    <Badge variant={overdue ? 'danger' : 'warning'}>
                      {overdue ? 'Quá hạn duyệt' : `Hạn ${formatDateTime(deadline(f))}`}
                    </Badge>
                  </button>
                </li>
              );
            })}
          </ul>
          <FacilityDossier key={selected.id} facility={selected} onAction={setAction} />
        </div>
      )}
      {action === 'approve' ? <ApproveModal facility={selected} onClose={() => setAction(null)} onConfirm={() => handleReview()} /> : null}
      {action === 'reject' ? <RejectModal facility={selected} onClose={() => setAction(null)} onConfirm={handleReview} /> : null}
    </div>
  );
}
