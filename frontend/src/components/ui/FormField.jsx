import React from 'react';

export const inputClass = (error) =>
  `w-full rounded-xl border bg-white px-3 py-2 text-sm outline-none transition focus:ring-2 ${
    error
      ? 'border-rose-400 focus:border-rose-500 focus:ring-rose-100'
      : 'border-slate-300 focus:border-brand-600 focus:ring-brand-100'
  }`;

/** Nhãn + ô nhập + lỗi. `children` là hàm nhận sẵn id, class và thuộc tính aria để gắn vào ô nhập. */
export default function FormField({ id, label, required = false, hint, error, children }) {
  const describedBy = error ? `${id}-error` : hint ? `${id}-hint` : undefined;
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-xs font-semibold text-slate-700">
        {label} {required ? <span className="text-rose-600">*</span> : null}
      </label>
      {children({
        id,
        className: inputClass(error),
        'aria-invalid': Boolean(error),
        'aria-describedby': describedBy,
      })}
      {error ? (
        <p id={`${id}-error`} className="mt-1 text-xs font-medium text-rose-600">
          {error}
        </p>
      ) : hint ? (
        <p id={`${id}-hint`} className="mt-1 text-xs text-slate-500">
          {hint}
        </p>
      ) : null}
    </div>
  );
}
