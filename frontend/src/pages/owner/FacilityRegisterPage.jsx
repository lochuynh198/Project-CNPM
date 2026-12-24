import React, { useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Send } from 'lucide-react';
import FacilityInfoFields from '../../components/facility/FacilityInfoFields';
import FileUploader from '../../components/ui/FileUploader';
import FormField from '../../components/ui/FormField';
import LeafletMapBox from '../../components/ui/LeafletMapBox';
import MockDataNotice from '../../components/ui/MockDataNotice';
import { LICENSE_TYPES, MAX_UPLOAD_MB, PHOTO_TYPES, REVIEW_DAYS } from '../../constants/facility';
import { useAuth } from '../../contexts/AuthContext';
import { FACILITY_IS_MOCK, facilityService } from '../../services/facilityService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { validateRegistration } from '../../utils/facilityValidation';

const EMPTY_FORM = {
  ten: '',
  dia_chi: '',
  quan_huyen: '',
  so_dien_thoai: '',
  mo_ta: '',
  gio_mo: '05:00',
  gio_dong: '22:00',
  tien_ich: [],
  vi_do: '',
  kinh_do: '',
  so_san_con: '1',
  gpkd: [],
  anh: [],
};

const FIELD_ORDER = ['ten', 'so_dien_thoai', 'dia_chi', 'quan_huyen', 'gio_mo', 'gio_dong', 'so_san_con', 'vi_do', 'gpkd', 'anh'];

const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';

/** Trang Đăng ký cơ sở sân mới (`UC-23`). */
export default function FacilityRegisterPage() {
  const { user } = useAuth();
  const formRef = useRef(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [created, setCreated] = useState(null);

  const handleChange = (patch) => {
    setForm((prev) => ({ ...prev, ...patch }));
    setErrors((prev) => {
      const next = { ...prev };
      Object.keys(patch).forEach((key) => delete next[key]);
      if ('kinh_do' in patch) delete next.vi_do;
      if ('gio_mo' in patch) delete next.gio_dong;
      return next;
    });
  };

  const markers = useMemo(() => {
    if (form.vi_do === '' || form.kinh_do === '') return [];
    const lat = Number(form.vi_do);
    const lng = Number(form.kinh_do);
    return Number.isFinite(lat) && Number.isFinite(lng) ? [{ lat, lng }] : [];
  }, [form.vi_do, form.kinh_do]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitError('');
    const nextErrors = validateRegistration(form);
    setErrors(nextErrors);
    const firstInvalid = FIELD_ORDER.find((name) => nextErrors[name]);
    if (firstInvalid) {
      formRef.current?.querySelector(`#${firstInvalid}`)?.focus();
      return;
    }
    setSubmitting(true);
    try {
      setCreated(await facilityService.register(user, form));
      window.scrollTo(0, 0);
    } catch (err) {
      setSubmitError(getApiErrorMessage(err, 'Không thể lưu hồ sơ do lỗi hệ thống, vui lòng thử lại sau.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (created) {
    return (
      <div className={`${cardClass} mx-auto max-w-xl text-center`} role="status">
        <CheckCircle2 className="mx-auto h-12 w-12 text-emerald-600" />
        <h1 className="mt-3 text-xl font-extrabold text-slate-900">Gửi hồ sơ đăng ký thành công</h1>
        <p className="mt-2 text-sm text-slate-600">
          Mã hồ sơ của <strong>{created.ten}</strong>
        </p>
        <p className="mt-1 text-2xl font-extrabold text-brand-700">CS-{String(created.id).padStart(6, '0')}</p>
        <p className="mt-3 text-sm text-slate-600">
          Hồ sơ đang chờ Quản trị viên duyệt, dự kiến trong {REVIEW_DAYS} ngày. Bạn theo dõi kết quả ở trang Cụm sân &amp; Sân con. Sau khi được duyệt, bạn có thể
          chỉnh sửa thông tin và sân con.
        </p>
        <div className="mt-5 flex flex-wrap justify-center gap-2.5">
          <Link to="/owner/facilities" className="rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800">
            Xem trạng thái hồ sơ
          </Link>
          <button
            type="button"
            onClick={() => {
              setForm(EMPTY_FORM);
              setCreated(null);
            }}
            className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Đăng ký cơ sở khác
          </button>
        </div>
      </div>
    );
  }

  return (
    <form ref={formRef} onSubmit={handleSubmit} noValidate className="mx-auto max-w-4xl space-y-5">
      <div>
        <h1 className="text-xl font-extrabold text-slate-900">Đăng ký cơ sở sân mới</h1>
        <p className="mt-1 text-sm text-slate-600">Điền thông tin và tải giấy tờ. Quản trị viên sẽ duyệt trước khi sân được hiển thị.</p>
      </div>
      {FACILITY_IS_MOCK ? <MockDataNotice /> : null}

      <section className={cardClass}>
        <h2 className="mb-4 text-base font-bold text-slate-900">Thông tin cơ sở</h2>
        <FacilityInfoFields form={form} errors={errors} onChange={handleChange} />
        <div className="mt-4 sm:w-1/2 sm:pr-2">
          <FormField
            id="so_san_con"
            label="Số lượng sân con"
            required
            error={errors.so_san_con}
            hint="Hệ thống tạo sẵn Sân 1, Sân 2… Bạn sửa tên và loại sân sau khi được duyệt."
          >
            {(props) => (
              <input
                type="number"
                min={1}
                max={100}
                step={1}
                {...props}
                value={form.so_san_con}
                onChange={(e) => handleChange({ so_san_con: e.target.value })}
              />
            )}
          </FormField>
        </div>
      </section>

      <section className={cardClass}>
        <h2 className="text-base font-bold text-slate-900">Vị trí trên bản đồ</h2>
        <p className="mb-3 mt-1 text-xs text-slate-500">Nhấn vào bản đồ để ghim vị trí sân, hoặc nhập tọa độ bên dưới.</p>
        <LeafletMapBox selectable markers={markers} onPickLocation={handleChange} heightClass="h-80" />
        <div className="mt-3 grid gap-4 sm:grid-cols-2">
          {[
            ['vi_do', 'Vĩ độ', '10.797200'],
            ['kinh_do', 'Kinh độ', '106.712500'],
          ].map(([name, label, placeholder]) => (
            <FormField key={name} id={name} label={label} required error={errors[name]}>
              {(props) => (
                <input
                  type="number"
                  step="any"
                  placeholder={placeholder}
                  {...props}
                  value={form[name]}
                  onChange={(e) => handleChange({ [name]: e.target.value })}
                />
              )}
            </FormField>
          ))}
        </div>
      </section>

      <section className={`${cardClass} grid gap-5 md:grid-cols-2`}>
        <h2 className="text-base font-bold text-slate-900 md:col-span-2">Giấy tờ và hình ảnh</h2>
        <FileUploader
          id="gpkd"
          label="Giấy phép kinh doanh"
          required
          multiple={false}
          accept={LICENSE_TYPES}
          maxSizeMb={MAX_UPLOAD_MB}
          files={form.gpkd}
          onChange={(gpkd) => handleChange({ gpkd })}
          error={errors.gpkd}
        />
        <FileUploader
          id="anh"
          label="Ảnh thực tế cơ sở"
          required
          accept={PHOTO_TYPES}
          maxSizeMb={MAX_UPLOAD_MB}
          files={form.anh}
          onChange={(anh) => handleChange({ anh })}
          error={errors.anh}
        />
      </section>

      {submitError ? (
        <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-700">
          {submitError}
        </p>
      ) : null}
      <div className="flex justify-end">
        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center gap-2 rounded-xl bg-brand-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-60"
        >
          <Send className="h-4 w-4" />
          {submitting ? 'Đang gửi...' : 'Gửi hồ sơ đăng ký'}
        </button>
      </div>
    </form>
  );
}
