import React, { useMemo } from 'react';
import FormField from '../ui/FormField';
import LeafletMapBox from '../ui/LeafletMapBox';

const COORDINATES = [
  ['vi_do', 'Vĩ độ', '10.797200'],
  ['kinh_do', 'Kinh độ', '106.712500'],
];

/** Chọn vị trí cơ sở bằng bản đồ hoặc nhập tọa độ, dùng cho đăng ký (UC-23) và chỉnh sửa (UC-17). */
export default function FacilityLocationFields({ form, errors, onChange }) {
  const markers = useMemo(() => {
    if (form.vi_do === '' || form.kinh_do === '') return [];
    const lat = Number(form.vi_do);
    const lng = Number(form.kinh_do);
    return Number.isFinite(lat) && Number.isFinite(lng) ? [{ lat, lng }] : [];
  }, [form.vi_do, form.kinh_do]);

  return (
    <>
      <p className="mb-3 mt-1 text-xs text-slate-500">Nhấn vào bản đồ để ghim vị trí sân, hoặc nhập tọa độ bên dưới.</p>
      <LeafletMapBox
        selectable
        center={markers[0] ? [markers[0].lat, markers[0].lng] : undefined}
        markers={markers}
        onPickLocation={onChange}
        heightClass="h-80"
      />
      <div className="mt-3 grid gap-4 sm:grid-cols-2">
        {COORDINATES.map(([name, label, placeholder]) => (
          <FormField key={name} id={name} label={label} required error={errors[name]}>
            {(props) => (
              <input
                type="number"
                step="any"
                placeholder={placeholder}
                {...props}
                value={form[name]}
                onChange={(e) => onChange({ [name]: e.target.value })}
              />
            )}
          </FormField>
        ))}
      </div>
    </>
  );
}
