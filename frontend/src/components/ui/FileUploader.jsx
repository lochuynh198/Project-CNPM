import React, { useId, useRef, useState } from 'react';
import { FileText, ImagePlus, X } from 'lucide-react';

const TYPE_LABELS = { 'image/jpeg': 'JPG', 'image/png': 'PNG', 'application/pdf': 'PDF' };

/**
 * Component chọn tệp xem trước dùng chung cho:
 * - UC-23: Chủ sân tải lên Giấy phép kinh doanh (JPG/PNG/PDF) & ảnh thực tế cơ sở sân (`anh_co_so`)
 * - UC-16: Người chơi đính kèm ảnh biên lai/bằng chứng khiếu nại (`anh_khieu_nai`)
 * Tệp sai định dạng hoặc quá dung lượng bị loại ngay tại trình duyệt.
 */
export default function FileUploader({
  id,
  label = 'Tải ảnh đính kèm',
  required = false,
  files = [],
  onChange,
  multiple = true,
  accept = ['image/jpeg', 'image/png'],
  maxSizeMb = 10,
  error,
}) {
  const inputRef = useRef(null);
  const messageId = useId();
  const [rejected, setRejected] = useState([]);
  const formats = accept.map((type) => TYPE_LABELS[type] || type).join(', ');

  const handleSelect = (event) => {
    const problems = [];
    const accepted = [];
    Array.from(event.target.files || []).forEach((file) => {
      if (!accept.includes(file.type)) problems.push(`${file.name}: chỉ nhận ${formats}.`);
      else if (file.size > maxSizeMb * 1024 * 1024) problems.push(`${file.name}: vượt quá ${maxSizeMb}MB.`);
      else {
        accepted.push({
          id: `${file.name}-${file.size}-${Date.now()}-${accepted.length}`,
          file,
          name: file.name,
          isImage: file.type.startsWith('image/'),
          previewUrl: URL.createObjectURL(file),
        });
      }
    });
    event.target.value = '';
    setRejected(problems);
    if (accepted.length) onChange?.(multiple ? [...files, ...accepted] : accepted.slice(0, 1));
  };

  const handleRemove = (item) => {
    if (item.file) URL.revokeObjectURL(item.previewUrl);
    onChange?.(files.filter((other) => other.id !== item.id));
  };

  return (
    <div className="space-y-2">
      {label ? (
        <span className="block text-xs font-semibold text-slate-700">
          {label} {required ? <span className="text-rose-600">*</span> : null}
        </span>
      ) : null}
      <button
        id={id}
        type="button"
        onClick={() => inputRef.current?.click()}
        aria-describedby={messageId}
        className={`flex w-full flex-col items-center justify-center rounded-xl border-2 border-dashed bg-slate-50 px-4 py-5 text-center transition hover:border-brand-500 hover:bg-brand-50/40 ${
          error ? 'border-rose-400' : 'border-slate-300'
        }`}
      >
        <ImagePlus className="h-6 w-6 text-brand-700" />
        <span className="mt-1.5 text-sm font-semibold text-slate-700">Nhấn để chọn tệp{label ? `: ${label}` : ''}</span>
        <span className="mt-0.5 text-xs text-slate-500">
          {formats}, tối đa {maxSizeMb}MB mỗi tệp
        </span>
      </button>
      <input
        ref={inputRef}
        type="file"
        accept={accept.join(',')}
        multiple={multiple}
        onChange={handleSelect}
        className="hidden"
        tabIndex={-1}
        aria-label={label}
      />
      <div id={messageId} role="status" className="space-y-1 text-xs font-medium text-rose-600">
        {error ? <p>{error}</p> : null}
        {rejected.map((message) => (
          <p key={message}>{message}</p>
        ))}
      </div>

      {files.length > 0 ? (
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
          {files.map((item) => (
            <div
              key={item.id}
              className="group relative overflow-hidden rounded-xl border border-slate-200 bg-white p-1.5"
            >
              {item.isImage === false ? (
                <div className="flex h-20 w-full items-center justify-center rounded-lg bg-slate-100">
                  <FileText className="h-8 w-8 text-slate-500" />
                </div>
              ) : (
                <img src={item.previewUrl} alt={item.name} className="h-20 w-full rounded-lg object-cover" />
              )}
              <p className="mt-1 truncate text-xs text-slate-600">{item.name}</p>
              <button
                type="button"
                onClick={() => handleRemove(item)}
                className="absolute right-2 top-2 rounded-full bg-slate-900/70 p-1 text-white hover:bg-rose-600"
                aria-label={`Xóa tệp ${item.name}`}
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
