import React, { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Building2, List, LocateFixed, Map as MapIcon, Search } from 'lucide-react';
import FormField from '../../components/ui/FormField';
import LeafletMapBox from '../../components/ui/LeafletMapBox';
import MockDataNotice from '../../components/ui/MockDataNotice';
import { AMENITIES } from '../../constants/facility';
import { FACILITY_IS_MOCK, facilityService } from '../../services/facilityService';
import { formatVnd, normalizeText } from '../../utils/format';
import { distanceKm, isInVietnam } from '../../utils/geo';
import { priceRange } from '../../utils/pricing';

const EMPTY_FILTERS = { keyword: '', quan_huyen: '', min: '', max: '', tien_ich: [] };
const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';

/** Kết hợp mọi điều kiện (BR-06); cụm sân đạt khoảng giá khi có ít nhất một mức giá nằm trong đó. */
function matches(item, filters) {
  const { facility, range } = item;
  const text = normalizeText(`${facility.ten} ${facility.dia_chi} ${facility.quan_huyen}`);
  if (!text.includes(normalizeText(filters.keyword))) return false;
  if (filters.quan_huyen && facility.quan_huyen !== filters.quan_huyen) return false;
  if (filters.min !== '' || filters.max !== '') {
    const min = Number(filters.min);
    const max = filters.max === '' ? Infinity : Number(filters.max);
    if (!range?.prices.some((price) => price >= min && price <= max)) return false;
  }
  return filters.tien_ich.every((id) => facility.tien_ich.includes(id));
}

/** Gần nhất (khi bật định vị), rồi đến giá thấp nhất (BR-07). */
function compareItems(a, b) {
  return (a.distance ?? 0) - (b.distance ?? 0) || (a.range?.min ?? Infinity) - (b.range?.min ?? Infinity) || 0;
}

/** Trang Tìm kiếm & xem sân (`UC-04`, `UC-05`). */
export default function CourtSearchPage() {
  const navigate = useNavigate();
  const [facilities, setFacilities] = useState(null);
  const [loadFailed, setLoadFailed] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [form, setForm] = useState(EMPTY_FILTERS);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [priceError, setPriceError] = useState('');
  const [view, setView] = useState('list');
  const [position, setPosition] = useState(null);
  const [geoMessage, setGeoMessage] = useState('');

  useEffect(() => {
    let ignore = false;
    setLoadFailed(false);
    facilityService
      .listActive()
      .then((list) => !ignore && setFacilities(list))
      .catch(() => !ignore && setLoadFailed(true));
    return () => {
      ignore = true;
    };
  }, [reloadKey]);

  const districts = useMemo(
    () => [...new Set((facilities ?? []).map((f) => f.quan_huyen))].sort((a, b) => a.localeCompare(b, 'vi')),
    [facilities]
  );

  const results = useMemo(
    () =>
      (facilities ?? [])
        .map((facility) => ({
          facility,
          range: priceRange(facility),
          distance: position ? distanceKm(position, { lat: facility.vi_do, lng: facility.kinh_do }) : null,
        }))
        .filter((item) => matches(item, filters))
        .sort(compareItems),
    [facilities, filters, position]
  );

  const markers = useMemo(
    () =>
      results
        .filter(({ facility: f }) => isInVietnam(f.vi_do, f.kinh_do))
        .map(({ facility: f }) => ({ id: f.id, lat: f.vi_do, lng: f.kinh_do, label: f.ten, address: `${f.dia_chi}, ${f.quan_huyen}` })),
    [results]
  );

  const bind = (name) => ({ value: form[name], onChange: (e) => setForm((prev) => ({ ...prev, [name]: e.target.value })) });

  const handleSearch = (e) => {
    e.preventDefault();
    if (Number(form.min) < 0 || Number(form.max) < 0) {
      setPriceError('Giá không được âm.');
      return;
    }
    if (form.min !== '' && form.max !== '' && Number(form.min) > Number(form.max)) {
      setPriceError('Giá từ phải nhỏ hơn hoặc bằng giá đến.');
      return;
    }
    setPriceError('');
    setFilters(form);
  };

  const handleReset = () => {
    setForm(EMPTY_FILTERS);
    setFilters(EMPTY_FILTERS);
    setPriceError('');
  };

  const handleLocate = () => {
    if (!navigator.geolocation) {
      setGeoMessage('Trình duyệt không hỗ trợ định vị.');
      return;
    }
    setGeoMessage('Đang lấy vị trí...');
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        setPosition({ lat: coords.latitude, lng: coords.longitude });
        setGeoMessage('Đang xếp sân gần bạn nhất lên đầu.');
      },
      () => setGeoMessage('Không lấy được vị trí. Hãy cho phép trình duyệt truy cập vị trí rồi thử lại.'),
      { timeout: 10000 }
    );
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-extrabold text-slate-900">Tìm kiếm sân</h1>
        <p className="mt-1 text-sm text-slate-600">Tìm cụm sân theo khu vực, giá và tiện ích.</p>
      </div>
      {FACILITY_IS_MOCK ? <MockDataNotice /> : null}

      <form onSubmit={handleSearch} noValidate className={`${cardClass} space-y-4`}>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <FormField id="keyword" label="Tên sân hoặc địa chỉ">
            {(props) => <input type="search" placeholder="Ví dụ: Bình Thạnh" {...props} {...bind('keyword')} />}
          </FormField>
          <FormField id="quan_huyen" label="Quận/huyện">
            {(props) => (
              <select {...props} {...bind('quan_huyen')}>
                <option value="">Tất cả</option>
                {districts.map((d) => (
                  <option key={d}>{d}</option>
                ))}
              </select>
            )}
          </FormField>
          <FormField id="min" label="Giá từ (đ/giờ)" error={priceError}>
            {(props) => <input type="number" min={0} step={10000} placeholder="0" {...props} {...bind('min')} />}
          </FormField>
          <FormField id="max" label="Giá đến (đ/giờ)">
            {(props) => <input type="number" min={0} step={10000} placeholder="Không giới hạn" {...props} {...bind('max')} />}
          </FormField>
        </div>
        <fieldset>
          <legend className="mb-1.5 text-xs font-semibold text-slate-700">Tiện ích</legend>
          <div className="flex flex-wrap gap-x-5 gap-y-2">
            {AMENITIES.map((a) => (
              <label key={a.id} className="flex items-center gap-2 text-sm text-slate-700">
                <input
                  type="checkbox"
                  className="accent-brand-700"
                  checked={form.tien_ich.includes(a.id)}
                  onChange={() =>
                    setForm((prev) => ({
                      ...prev,
                      tien_ich: prev.tien_ich.includes(a.id) ? prev.tien_ich.filter((x) => x !== a.id) : [...prev.tien_ich, a.id],
                    }))
                  }
                />
                {a.ten}
              </label>
            ))}
          </div>
        </fieldset>
        <div className="flex flex-wrap items-center gap-2.5">
          <button type="submit" className="inline-flex items-center gap-2 rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-800">
            <Search className="h-4 w-4" />
            Tìm kiếm sân
          </button>
          <button type="button" onClick={handleReset} className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
            Xóa bộ lọc
          </button>
          <button type="button" onClick={handleLocate} className="inline-flex items-center gap-2 rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
            <LocateFixed className="h-4 w-4" />
            Sân gần tôi
          </button>
          <span role="status" className="text-xs text-slate-600">
            {geoMessage}
          </span>
        </div>
      </form>

      {loadFailed ? (
        <div role="alert" className={cardClass}>
          <p className="text-sm text-rose-700">Không thể kết nối đến máy chủ. Vui lòng kiểm tra đường truyền và thử lại sau ít phút.</p>
          <button type="button" onClick={() => setReloadKey((k) => k + 1)} className="mt-3 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700">
            Thử lại
          </button>
        </div>
      ) : !facilities ? (
        <p className="text-sm text-slate-500">Đang tải...</p>
      ) : (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p role="status" className="text-sm font-semibold text-slate-700">
              {results.length} cụm sân phù hợp
            </p>
            <div className="flex gap-2" role="group" aria-label="Cách hiển thị">
              {[
                ['list', 'Danh sách', List],
                ['map', 'Bản đồ', MapIcon],
              ].map(([value, label, Icon]) => (
                <button
                  key={value}
                  type="button"
                  aria-pressed={view === value}
                  onClick={() => setView(value)}
                  className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold ${
                    view === value ? 'border-brand-700 bg-brand-700 text-white' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </button>
              ))}
            </div>
          </div>

          {!results.length ? (
            <p className={`${cardClass} text-sm text-slate-600`}>
              Không tìm thấy sân cầu lông phù hợp. Vui lòng thay đổi các tiêu chí lọc.
            </p>
          ) : view === 'map' ? (
            <>
              <LeafletMapBox
                markers={markers}
                fitMarkers
                onSelectMarker={(id) => navigate(`/player/courts/${id}`)}
                heightClass="h-[28rem]"
              />
              <ul className={`${cardClass} divide-y divide-slate-100 text-sm`} aria-label="Địa chỉ các cụm sân">
                {results.map(({ facility: f }) => (
                  <li key={f.id} className="break-words py-2 text-slate-600">
                    <Link to={`/player/courts/${f.id}`} className="font-semibold text-brand-700 hover:underline">
                      {f.ten}
                    </Link>{' '}
                    · {f.dia_chi}, {f.quan_huyen}
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {results.map(({ facility: f, range, distance }) => (
                <li key={f.id}>
                  <Link
                    to={`/player/courts/${f.id}`}
                    className="flex h-full flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:border-brand-600"
                  >
                    {f.anh[0] ? (
                      <img src={f.anh[0].previewUrl} alt="" loading="lazy" className="h-36 w-full object-cover" />
                    ) : (
                      <span className="flex h-36 w-full items-center justify-center bg-brand-50">
                        <Building2 className="h-10 w-10 text-brand-600" />
                      </span>
                    )}
                    <span className="flex flex-1 flex-col p-4">
                      <span className="break-words text-base font-bold text-slate-900">{f.ten}</span>
                      <span className="mt-0.5 break-words text-xs text-slate-500">
                        {f.dia_chi}, {f.quan_huyen}
                        {distance === null ? '' : ` · cách ${distance.toFixed(1)} km`}
                      </span>
                      <span className="mt-2 text-sm font-bold text-brand-700">
                        {range ? `${formatVnd(range.min)} – ${formatVnd(range.max)}/giờ` : 'Chưa có bảng giá'}
                      </span>
                      <span className="mt-2 text-xs text-slate-600">
                        {AMENITIES.filter((a) => f.tien_ich.includes(a.id))
                          .map((a) => a.ten)
                          .join(' · ')}
                      </span>
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}
