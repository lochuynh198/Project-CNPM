import React, { useRef } from 'react';
import { ImagePlus, X } from 'lucide-react';

/**
 * Component chọn ảnh xem trước dùng chung cho:
 * - UC-23: Chủ sân tải lên ảnh Giấy phép kinh doanh & ảnh thực tế cơ sở sân (`anh_co_so`)
 * - UC-16: Người chơi đính kèm ảnh biên lai/bằng chứng khiếu nại (`anh_khieu_nai`)
 */
export default function FileUploader({
  label = 'Tải ảnh đính kèm',
  hint = 'Hỗ trợ PNG, JPG tối đa 5MB/ảnh',
  files = [],
  onChange,
  multiple = true,
}) {
  const inputRef = useRef(null);

  const handleSelect = (event) => {
    const selected = Array.from(event.target.files || []);
    if (!selected.length) return;
    const mapped = selected.map((file) => ({
      id: `${file.name}-${file.size}-${Date.now()}`,
      file,
      name: file.name,
      previewUrl: URL.createObjectURL(file),
    }));
    onChange?.(multiple ? [...files, ...mapped] : mapped.slice(0, 1));
    event.target.value = '';
  };

  const handleRemove = (id) => {
    onChange?.(files.filter((item) => item.id !== id));
  };

  return (
    <div className="space-y-2">
      {label ? <span className="block text-sm font-medium text-slate-700">{label}</span> : null}
      <div
        onClick={() => inputRef.current?.click()}
        className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 px-4 py-5 text-center transition hover:border-brand-500 hover:bg-brand-50/40"
      >
        <ImagePlus className="h-6 w-6 text-brand-700" />
        <p className="mt-1.5 text-sm font-semibold text-slate-700">Nhấn để chọn tệp hình ảnh</p>
        <p className="mt-0.5 text-xs text-slate-500">{hint}</p>
        <input
          ref={inputRef}
          type="file"
          accept="image/*"
          multiple={multiple}
          onChange={handleSelect}
          className="hidden"
        />
      </div>

      {files.length > 0 ? (
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
          {files.map((item) => (
            <div
              key={item.id}
              className="group relative overflow-hidden rounded-xl border border-slate-200 bg-white p-1.5"
            >
              <img
                src={item.previewUrl}
                alt={item.name}
                className="h-20 w-full rounded-lg object-cover"
              />
              <p className="mt-1 truncate text-xs text-slate-600">{item.name}</p>
              <button
                type="button"
                onClick={() => handleRemove(item.id)}
                className="absolute right-2 top-2 rounded-full bg-slate-900/70 p-1 text-white hover:bg-rose-600"
                aria-label="Xóa ảnh"
              >
                <X className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}

