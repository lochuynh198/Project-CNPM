import React from 'react';
import { Info } from 'lucide-react';

/** Báo cho người xem biết trang chưa nối API thật. */
export default function MockDataNotice() {
  return (
    <p className="flex items-start gap-2 rounded-xl border border-blue-200 bg-blue-50 px-3 py-2 text-xs text-blue-800">
      <Info className="mt-0.5 h-4 w-4 shrink-0" />
      <span>Trang này đang dùng dữ liệu mẫu. Thay đổi chỉ lưu trên trình duyệt của bạn, chưa gửi lên máy chủ.</span>
    </p>
  );
}
