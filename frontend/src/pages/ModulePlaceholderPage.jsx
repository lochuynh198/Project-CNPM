import React from 'react';
import { Layers, PlugZap } from 'lucide-react';
import Badge from '../components/ui/Badge';
import LeafletMapBox from '../components/ui/LeafletMapBox';

const SAMPLE_MARKERS = [
  { lat: 10.7995, lng: 106.6802, label: 'Sân Cầu Lông Phú Nhuận', address: 'Hoàng Văn Thụ, Phú Nhuận' },
  { lat: 10.7745, lng: 106.6679, label: 'CLB Cầu Lông Kỳ Hòa', address: 'Quận 10, TP.HCM' },
  { lat: 10.8089, lng: 106.7094, label: 'CLB Cầu Lông Bình Thạnh', address: 'Đinh Bộ Lĩnh, Bình Thạnh' },
];

/**
 * Khung màn hình giữ chỗ chuẩn bị sẵn cho các route GĐ2 -> GĐ5 (UC-04 .. UC-28)
 * trong khi chờ Kha chốt OpenAPI (Swagger) & các thành viên Backend hoàn thiện API.
 */
export default function ModulePlaceholderPage({
  ucCode,
  stage,
  title,
  description,
  backendOwner,
  highlights = [],
  showMapPreview = false,
}) {
  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="primary">{ucCode}</Badge>
          <Badge variant="info">{stage}</Badge>
          <Badge variant="neutral">Phối hợp API: {backendOwner}</Badge>
        </div>

        <h2 className="mt-3 text-xl font-extrabold text-slate-900">{title}</h2>
        <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{description}</p>

        {highlights.length > 0 ? (
          <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-600">
              <Layers className="h-4 w-4 text-brand-700" />
              <span>Hạng mục giao diện &amp; ràng buộc nghiệp vụ đã lên khung</span>
            </div>
            <ul className="mt-2.5 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
              {highlights.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        ) : null}

        <div className="mt-4 flex items-center gap-2 text-xs font-medium text-brand-800">
          <PlugZap className="h-4 w-4" />
          <span>
            Route, Role Guard và bộ UI Kit (Modal, Toast, CountdownTimer, FileUploader, LeafletMapBox) đã sẵn sàng để nối OpenAPI ở {stage}.
          </span>
        </div>
      </div>

      {showMapPreview ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="mb-3 text-sm font-bold text-slate-900">
            Bản đồ thực tế OpenStreetMap + Leaflet (Component dùng chung cho UC-05 &amp; UC-23)
          </h3>
          <LeafletMapBox markers={SAMPLE_MARKERS} />
        </div>
      ) : null}
    </div>
  );
}

