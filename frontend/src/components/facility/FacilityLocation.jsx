import React, { useMemo } from 'react';
import { MapPin, Navigation } from 'lucide-react';
import { directionsUrl, isInVietnam } from '../../utils/geo';
import LeafletMapBox from '../ui/LeafletMapBox';

/** Vị trí một cơ sở trên bản đồ (`UC-05`); luôn giữ địa chỉ dạng chữ để dự phòng (BR-10). */
export default function FacilityLocation({ facility }) {
  const { ten, dia_chi: diaChi, quan_huyen: quanHuyen, vi_do: lat, kinh_do: lng } = facility;
  const address = `${diaChi}, ${quanHuyen}`;
  const valid = isInVietnam(lat, lng);
  const markers = useMemo(() => [{ lat, lng, label: ten, address }], [lat, lng, ten, address]);

  return (
    <div className="space-y-3">
      <p className="flex items-start gap-2 text-sm text-slate-700">
        <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" />
        {address}
      </p>
      {valid ? (
        <>
          <LeafletMapBox key={`${lat},${lng}`} center={[lat, lng]} zoom={15} markers={markers} />
          <a
            href={directionsUrl(lat, lng)}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-brand-700 hover:underline"
          >
            <Navigation className="h-4 w-4" />
            Chỉ đường bằng Google Maps
          </a>
        </>
      ) : (
        <p className="rounded-xl bg-slate-100 p-3 text-sm text-slate-600">Vị trí bản đồ cho sân này đang được cập nhật.</p>
      )}
    </div>
  );
}
