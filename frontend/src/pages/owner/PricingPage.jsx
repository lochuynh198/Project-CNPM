import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Tag } from 'lucide-react';
import FormField from '../../components/ui/FormField';
import MockDataNotice from '../../components/ui/MockDataNotice';
import { COURT_TYPES, TIME_OPTIONS } from '../../constants/facility';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import { FACILITY_IS_MOCK, facilityService } from '../../services/facilityService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { formatDateTime, formatVnd } from '../../utils/format';
import {
  buildRows,
  configFromRows,
  DAY_TYPES,
  DEFAULT_PEAK_FACTOR,
  hourPrice,
  PEAK_START,
  PRICE_STEP,
  slotPrice,
  validatePriceConfig,
} from '../../utils/pricing';

const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';
const EMPTY_CONFIG = { gia: '', he_so: String(DEFAULT_PEAK_FACTOR), phu_thu: '0' };

function initialConfigs(version) {
  const rows = version?.rows ?? [];
  const standard = configFromRows(rows, 'TIEU_CHUAN') || EMPTY_CONFIG;
  const vip = configFromRows(rows, 'VIP') || standard;
  return { TIEU_CHUAN: standard, VIP: vip, separateVip: JSON.stringify(vip) !== JSON.stringify(standard) };
}

const describeConfig = ({ gia, he_so: heSo, phu_thu: phuThu }) =>
  `${formatVnd(gia)}/giờ, cao điểm ×${heSo}, cuối tuần +${formatVnd(phuThu)}`;

function PriceFields({ type, config, errors, onChange }) {
  const field = (name, label, hint, step, min) => (
    <FormField id={`${type}-${name}`} label={label} required hint={hint} error={errors[name]}>
      {(props) => (
        <input
          type="number"
          step={step}
          min={min}
          {...props}
          value={config[name]}
          onChange={(e) => onChange({ ...config, [name]: e.target.value })}
        />
      )}
    </FormField>
  );
  return (
    <fieldset>
      <legend className="mb-3 text-sm font-bold text-slate-900">Sân {COURT_TYPES[type]}</legend>
      <div className="grid gap-4 md:grid-cols-3">
        {field('gia', 'Giá thấp điểm (đ/giờ)', `05:00–${PEAK_START}, bội số 2.000đ`, PRICE_STEP, PRICE_STEP)}
        {field('he_so', 'Hệ số cao điểm', `${PEAK_START}–22:00, mặc định 1.5 (150%)`, 0.05, 1)}
        {field('phu_thu', 'Phụ thu cuối tuần/lễ (đ/giờ)', 'Cộng vào giá thấp điểm trước khi nhân hệ số', PRICE_STEP, 0)}
      </div>
    </fieldset>
  );
}

function PricePreview({ facility, configs }) {
  const [day, setDay] = useState('NGAY_THUONG');
  const types = Object.keys(COURT_TYPES);
  const valid = types.every((t) => !Object.keys(validatePriceConfig(configs[t])).length);
  const slots = TIME_OPTIONS.filter((t) => t >= facility.gio_mo && t < facility.gio_dong);

  return (
    <section className={cardClass}>
      <h2 className="text-base font-bold text-slate-900">Xem trước giá từng khung 30 phút</h2>
      <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label="Loại ngày">
        {Object.entries(DAY_TYPES).map(([value, label]) => (
          <button
            key={value}
            type="button"
            aria-pressed={day === value}
            onClick={() => setDay(value)}
            className={`rounded-xl border px-3 py-2 text-xs font-semibold ${
              day === value ? 'border-brand-700 bg-brand-700 text-white' : 'border-slate-300 text-slate-700 hover:bg-slate-50'
            }`}
          >
            {label}
          </button>
        ))}
      </div>
      {!valid ? (
        <p className="mt-4 text-sm text-slate-500">Nhập đủ giá hợp lệ để xem trước.</p>
      ) : (
        types.map((type) => {
          const [offPeak, peak] = buildRows(type, configs[type]).filter((r) => r.loai_ngay === day);
          return (
            <div key={type} className="mt-4">
              <h3 className="text-sm font-semibold text-slate-800">
                Sân {COURT_TYPES[type]}: thấp điểm {formatVnd(hourPrice(offPeak))}/giờ, cao điểm {formatVnd(hourPrice(peak))}/giờ
              </h3>
              <ul className="mt-2 grid grid-cols-3 gap-1.5 sm:grid-cols-5 lg:grid-cols-8">
                {slots.map((t) => {
                  const isPeak = t >= PEAK_START;
                  return (
                    <li
                      key={t}
                      className={`rounded-lg border px-2 py-1.5 text-center text-xs ${
                        isPeak ? 'border-amber-300 bg-amber-50 text-amber-900' : 'border-slate-200 bg-slate-50 text-slate-700'
                      }`}
                    >
                      <span className="block font-semibold">{t}</span>
                      {formatVnd(slotPrice(isPeak ? peak : offPeak))}
                    </li>
                  );
                })}
              </ul>
            </div>
          );
        })
      )}
      <p className="mt-3 text-xs text-slate-500">Ô màu vàng là giờ cao điểm. Ngày lễ áp dụng giá cuối tuần.</p>
    </section>
  );
}

function PriceEditor({ facility, ownerId, onSaved }) {
  const { showToast } = useToast();
  const current = facility.bang_gia.find((v) => !v.hieu_luc_den);
  const [form, setForm] = useState(() => initialConfigs(current));
  const [errors, setErrors] = useState({ TIEU_CHUAN: {}, VIP: {} });
  const [submitError, setSubmitError] = useState('');
  const [saving, setSaving] = useState(false);
  const configs = { TIEU_CHUAN: form.TIEU_CHUAN, VIP: form.separateVip ? form.VIP : form.TIEU_CHUAN };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitError('');
    const nextErrors = {
      TIEU_CHUAN: validatePriceConfig(form.TIEU_CHUAN),
      VIP: form.separateVip ? validatePriceConfig(form.VIP) : {},
    };
    setErrors(nextErrors);
    const invalid = Object.entries(nextErrors).find(([, errs]) => Object.keys(errs).length);
    if (invalid) {
      document.getElementById(`${invalid[0]}-${Object.keys(invalid[1])[0]}`)?.focus();
      return;
    }
    setSaving(true);
    try {
      onSaved(await facilityService.savePricing(ownerId, facility.id, current?.id ?? null, configs));
      showToast(
        'Bảng giá mới đã được lưu',
        'Có hiệu lực cho các lượt đặt sân kể từ thời điểm này. Các đơn đặt sân trước đó giữ nguyên mức giá cũ.'
      );
    } catch (err) {
      setSubmitError(getApiErrorMessage(err, 'Không thể lưu bảng giá, vui lòng thử lại sau.'));
    } finally {
      setSaving(false);
    }
  };

  const setConfig = (type) => (config) => {
    setForm((prev) => ({ ...prev, [type]: config }));
    setErrors((prev) => ({ ...prev, [type]: {} }));
  };

  return (
    <>
      <form onSubmit={handleSubmit} noValidate className={`${cardClass} space-y-5`}>
        <PriceFields type="TIEU_CHUAN" config={form.TIEU_CHUAN} errors={errors.TIEU_CHUAN} onChange={setConfig('TIEU_CHUAN')} />
        <label className="flex items-center gap-2 text-sm font-medium text-slate-700">
          <input
            type="checkbox"
            checked={form.separateVip}
            onChange={(e) => setForm((prev) => ({ ...prev, separateVip: e.target.checked }))}
            className="accent-brand-700"
          />
          Áp dụng giá riêng cho sân VIP
        </label>
        {form.separateVip ? (
          <PriceFields type="VIP" config={form.VIP} errors={errors.VIP} onChange={setConfig('VIP')} />
        ) : null}
        {submitError ? (
          <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-700">
            {submitError}
          </p>
        ) : null}
        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-60"
          >
            <Tag className="h-4 w-4" />
            {saving ? 'Đang lưu...' : 'Áp dụng bảng giá mới'}
          </button>
        </div>
      </form>

      <PricePreview facility={facility} configs={configs} />

      <section className={cardClass}>
        <h2 className="text-base font-bold text-slate-900">Lịch sử bảng giá</h2>
        {!facility.bang_gia.length ? (
          <p className="mt-2 text-sm text-slate-500">Cơ sở này chưa có bảng giá.</p>
        ) : (
          <ul className="mt-3 divide-y divide-slate-200 text-sm">
            {facility.bang_gia.map((version) => {
              const { TIEU_CHUAN: standard, VIP: vip, separateVip } = initialConfigs(version);
              return (
                <li key={version.id} className="flex flex-wrap justify-between gap-x-4 gap-y-1 py-2.5">
                  <span className="text-slate-700">
                    {formatDateTime(version.thoi_diem_hieu_luc)} –{' '}
                    {version.hieu_luc_den ? formatDateTime(version.hieu_luc_den) : <strong className="text-emerald-700">đang áp dụng</strong>}
                  </span>
                  <span className="text-slate-600">
                    {separateVip ? 'Tiêu chuẩn' : 'Mọi loại sân'}: {describeConfig(standard)}
                    {separateVip ? <span className="block">VIP: {describeConfig(vip)}</span> : null}
                  </span>
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </>
  );
}

/** Trang Cấu hình bảng giá linh hoạt (`UC-18`). */
export default function PricingPage() {
  const { user } = useAuth();
  const [facilities, setFacilities] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [loadError, setLoadError] = useState('');

  useEffect(() => {
    let ignore = false;
    facilityService
      .listMine(user.id)
      .then((list) => {
        if (ignore) return;
        const active = list.filter((f) => f.trang_thai === 'DANG_HOAT_DONG');
        setFacilities(active);
        setSelectedId(active[0]?.id ?? null);
      })
      .catch((err) => {
        if (!ignore) setLoadError(getApiErrorMessage(err, 'Không tải được bảng giá. Vui lòng tải lại trang.'));
      });
    return () => {
      ignore = true;
    };
  }, [user.id]);

  const selected = facilities?.find((f) => f.id === selectedId);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-extrabold text-slate-900">Cấu hình bảng giá</h1>
        <p className="mt-1 text-sm text-slate-600">Giá mới chỉ áp dụng cho lượt đặt sân tạo sau khi lưu.</p>
      </div>
      {FACILITY_IS_MOCK ? <MockDataNotice /> : null}
      {loadError ? (
        <p role="alert" className={`${cardClass} text-sm text-rose-700`}>
          {loadError}
        </p>
      ) : !facilities ? (
        <p className="text-sm text-slate-500">Đang tải...</p>
      ) : !selected ? (
        <p className={`${cardClass} text-sm text-slate-600`}>
          Bạn chưa có cơ sở nào đang hoạt động.{' '}
          <Link to="/owner/facilities" className="font-semibold text-brand-700 hover:underline">
            Xem trạng thái hồ sơ
          </Link>
        </p>
      ) : (
        <>
          <div className="max-w-md">
            <FormField id="pricing-facility" label="Cơ sở">
              {(props) => (
                <select {...props} value={selectedId} onChange={(e) => setSelectedId(Number(e.target.value))}>
                  {facilities.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.ten}
                    </option>
                  ))}
                </select>
              )}
            </FormField>
          </div>
          <PriceEditor
            key={selected.id}
            facility={selected}
            ownerId={user.id}
            onSaved={(updated) => setFacilities((prev) => prev.map((f) => (f.id === updated.id ? updated : f)))}
          />
        </>
      )}
    </div>
  );
}
