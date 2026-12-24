import React from 'react';
import { AMENITIES, TIME_OPTIONS } from '../../constants/facility';
import FormField from '../ui/FormField';

/** Các trường thông tin chung của cơ sở sân, dùng cho đăng ký (UC-23) và chỉnh sửa (UC-17). */
export default function FacilityInfoFields({ form, errors, onChange }) {
  const bind = (name) => ({ value: form[name], onChange: (e) => onChange({ [name]: e.target.value }) });
  const toggleAmenity = (id) =>
    onChange({
      tien_ich: form.tien_ich.includes(id) ? form.tien_ich.filter((x) => x !== id) : [...form.tien_ich, id],
    });

  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <FormField id="ten" label="Tên cơ sở" required error={errors.ten}>
          {(props) => <input type="text" placeholder="CLB Cầu Lông Bình Thạnh" {...props} {...bind('ten')} />}
        </FormField>
        <FormField id="so_dien_thoai" label="Hotline" hint="Không bắt buộc" error={errors.so_dien_thoai}>
          {(props) => (
            <input type="tel" inputMode="numeric" maxLength={10} placeholder="0901234567" {...props} {...bind('so_dien_thoai')} />
          )}
        </FormField>
        <FormField id="dia_chi" label="Địa chỉ" required error={errors.dia_chi}>
          {(props) => <input type="text" placeholder="Số nhà, tên đường, phường/xã" {...props} {...bind('dia_chi')} />}
        </FormField>
        <FormField id="quan_huyen" label="Quận/huyện" required error={errors.quan_huyen}>
          {(props) => <input type="text" placeholder="Bình Thạnh" {...props} {...bind('quan_huyen')} />}
        </FormField>
        {[
          ['gio_mo', 'Giờ mở cửa'],
          ['gio_dong', 'Giờ đóng cửa'],
        ].map(([name, label]) => (
          <FormField key={name} id={name} label={label} required error={errors[name]} hint="Trong khoảng 05:00–22:00">
            {(props) => (
              <select {...props} {...bind(name)}>
                {TIME_OPTIONS.map((t) => (
                  <option key={t}>{t}</option>
                ))}
              </select>
            )}
          </FormField>
        ))}
      </div>

      <FormField id="mo_ta" label="Mô tả">
        {(props) => (
          <textarea rows={3} placeholder="Giới thiệu ngắn về cơ sở (không bắt buộc)" {...props} {...bind('mo_ta')} />
        )}
      </FormField>

      <fieldset>
        <legend className="mb-1.5 text-xs font-semibold text-slate-700">Tiện ích</legend>
        <div className="flex flex-wrap gap-2">
          {AMENITIES.map((item) => (
            <label
              key={item.id}
              className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-700 has-[:checked]:border-brand-600 has-[:checked]:bg-brand-50 has-[:checked]:text-brand-800"
            >
              <input
                type="checkbox"
                checked={form.tien_ich.includes(item.id)}
                onChange={() => toggleAmenity(item.id)}
                className="accent-brand-700"
              />
              {item.ten}
            </label>
          ))}
        </div>
      </fieldset>
    </div>
  );
}
