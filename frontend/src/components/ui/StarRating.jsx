import React from 'react';
import { Star } from 'lucide-react';

/**
 * Component chấm sao 1..5 dùng chung cho UC-15 (Đánh giá người chơi sau trận) & hiển thị rating cụm sân.
 */
export default function StarRating({ value = 0, onChange, readOnly = false, size = 18 }) {
  return (
    <div className="inline-flex items-center gap-1">
      {[1, 2, 3, 4, 5].map((star) => {
        const filled = star <= value;
        return (
          <button
            key={star}
            type="button"
            disabled={readOnly}
            onClick={() => !readOnly && onChange?.(star)}
            className={`rounded p-0.5 transition ${
              readOnly ? 'cursor-default' : 'cursor-pointer hover:scale-110'
            }`}
            aria-label={`${star} sao`}
          >
            <Star
              style={{ width: size, height: size }}
              className={filled ? 'fill-amber-400 text-amber-400' : 'text-slate-300'}
            />
          </button>
        );
      })}
    </div>
  );
}

