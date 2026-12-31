import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CalendarDays } from 'lucide-react';
import FacilityLocation from '../../components/facility/FacilityLocation';
import Badge from '../../components/ui/Badge';
import MockDataNotice from '../../components/ui/MockDataNotice';
import PhotoGallery from '../../components/ui/PhotoGallery';
import { AMENITIES, COURT_STATUS, COURT_TYPES } from '../../constants/facility';
import { FACILITY_IS_MOCK, facilityService } from '../../services/facilityService';
import { getApiErrorMessage } from '../../utils/authValidation';
import { formatVnd } from '../../utils/format';
import { currentPriceRows, DAY_TYPES, hourPrice } from '../../utils/pricing';

const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';

/** Trang Chi tiết cụm sân (`UC-04` bước 8, kèm bản đồ `UC-05`). */
export default function CourtDetailPage() {
  const { courtId } = useParams();
  const [facility, setFacility] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let ignore = false;
    setFacility(null);
    setError('');
    facilityService
      .getActive(Number(courtId))
      .then((f) => !ignore && setFacility(f))
      .catch((err) => !ignore && setError(getApiErrorMessage(err, 'Không tải được thông tin sân. Vui lòng thử lại sau.')));
    return () => {
      ignore = true;
    };
  }, [courtId]);

  const backLink = (
    <Link to="/player/courts" className="inline-flex items-center gap-1.5 text-sm font-semibold text-brand-700 hover:underline">
      <ArrowLeft className="h-4 w-4" />
      Về trang tìm sân
    </Link>
  );

  if (error) {
    return (
      <div className="space-y-4">
        {backLink}
        <p role="alert" className={`${cardClass} text-sm text-rose-700`}>
          {error}
        </p>
      </div>
    );
  }
  if (!facility) return <p className="text-sm text-slate-500">Đang tải...</p>;

  const types = Object.keys(COURT_TYPES).filter((t) => facility.san_con.some((c) => c.loai_san === t));
  const rows = currentPriceRows(facility).filter((r) => types.includes(r.loai_san));

  return (
    <div className="space-y-5">
      {backLink}
      {FACILITY_IS_MOCK ? <MockDataNotice /> : null}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="break-words text-2xl font-extrabold text-slate-900">{facility.ten}</h1>
          <p className="mt-1 text-sm text-slate-600">
            Mở cửa {facility.gio_mo}–{facility.gio_dong} · {facility.san_con.length} sân con
            {facility.so_dien_thoai ? (
              <>
                {' · '}
                <a href={`tel:${facility.so_dien_thoai}`} className="font-semibold text-brand-700 hover:underline">
                  {facility.so_dien_thoai}
                </a>
              </>
            ) : null}
          </p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {AMENITIES.filter((a) => facility.tien_ich.includes(a.id)).map((a) => (
              <Badge key={a.id} variant="primary">
                {a.ten}
              </Badge>
            ))}
          </div>
        </div>
        <Link
          to={`/player/courts/${facility.id}/booking`}
          className="inline-flex items-center gap-2 rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800"
        >
          <CalendarDays className="h-4 w-4" />
          Xem lịch trống
        </Link>
      </div>

      <section className={cardClass}>
        <h2 className="mb-3 text-base font-bold text-slate-900">Hình ảnh và giới thiệu</h2>
        <PhotoGallery photos={facility.anh} emptyText="Chủ sân chưa tải ảnh." />
        {facility.mo_ta ? <p className="mt-3 whitespace-pre-line break-words text-sm text-slate-700">{facility.mo_ta}</p> : null}
      </section>

      <div className="grid gap-5 lg:grid-cols-2">
        <section className={cardClass}>
          <h2 className="mb-3 text-base font-bold text-slate-900">Bảng giá theo giờ</h2>
          {!rows.length ? (
            <p className="text-sm text-slate-500">Chủ sân chưa thiết lập bảng giá.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="text-xs text-slate-500">
                  <tr>
                    <th scope="col" className="py-2 pr-3">Loại sân</th>
                    <th scope="col" className="py-2 pr-3">Ngày</th>
                    <th scope="col" className="py-2 pr-3">Khung giờ</th>
                    <th scope="col" className="py-2 text-right">Giá/giờ</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {rows.map((r) => (
                    <tr key={`${r.loai_san}-${r.loai_ngay}-${r.gio_bat_dau}`}>
                      <td className="py-2 pr-3">{COURT_TYPES[r.loai_san]}</td>
                      <td className="py-2 pr-3">{DAY_TYPES[r.loai_ngay]}</td>
                      <td className="whitespace-nowrap py-2 pr-3">
                        {r.gio_bat_dau}–{r.gio_ket_thuc}
                      </td>
                      <td className="py-2 text-right font-semibold">{formatVnd(hourPrice(r))}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className={cardClass}>
          <h2 className="mb-3 text-base font-bold text-slate-900">Các sân con</h2>
          <ul className="divide-y divide-slate-100 text-sm">
            {facility.san_con.map((c) => (
              <li key={c.id} className="flex items-start justify-between gap-3 py-2">
                <span className="min-w-0 break-words text-slate-700">
                  <strong>{c.ten}</strong> · {COURT_TYPES[c.loai_san]}
                  {c.mo_ta ? ` · ${c.mo_ta}` : ''}
                </span>
                <Badge variant={c.trang_thai === 'HOAT_DONG' ? 'success' : 'warning'} className="shrink-0">
                  {COURT_STATUS[c.trang_thai]}
                </Badge>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section className={cardClass}>
        <h2 className="mb-3 text-base font-bold text-slate-900">Vị trí</h2>
        <FacilityLocation facility={facility} />
      </section>
    </div>
  );
}
