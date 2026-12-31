import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { directionsUrl } from '../../utils/geo';

const TILE_TIMEOUT_MS = 5000;

/** Dựng popup bằng DOM (không ghép chuỗi HTML) vì tên và địa chỉ sân do người dùng nhập. */
function buildPopup(marker, onSelect) {
  const root = document.createElement('div');
  const title = document.createElement('strong');
  title.textContent = marker.label;
  root.append(title);
  if (marker.address) {
    const address = document.createElement('div');
    address.textContent = marker.address;
    root.append(address);
  }
  const directions = document.createElement('a');
  directions.href = directionsUrl(marker.lat, marker.lng);
  directions.target = '_blank';
  directions.rel = 'noreferrer';
  directions.textContent = 'Chỉ đường';
  root.append(directions);
  if (onSelect) {
    const detail = document.createElement('button');
    detail.type = 'button';
    detail.textContent = 'Xem chi tiết';
    detail.style.cssText = 'margin-left:12px;font-weight:600;color:#0f766e';
    detail.addEventListener('click', () => onSelect(marker.id));
    root.append(detail);
  }
  return root;
}

/**
 * Component Bản đồ OpenStreetMap + Leaflet thực tế dùng chung cho:
 * - UC-05: Người chơi xem vị trí các cụm sân cầu lông trên bản đồ (chế độ đọc markers)
 * - UC-23: Chủ sân click chọn tọa độ GPS khi đăng ký cơ sở sân mới (`selectable = true`)
 * Không tải được ảnh bản đồ sau 5 giây thì hiện thông báo kèm nút thử lại.
 */
export default function LeafletMapBox({
  center = [10.7972, 106.6875], // Trung tâm TP.HCM mặc định
  zoom = 13,
  markers = [],
  selectable = false,
  onPickLocation,
  onSelectMarker,
  fitMarkers = false,
  heightClass = 'h-72',
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerRef = useRef(null);
  const onSelectRef = useRef(onSelectMarker);
  onSelectRef.current = onSelectMarker;
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (failed || !containerRef.current) return undefined;

    const map = L.map(containerRef.current).setView(center, zoom);
    const timer = window.setTimeout(() => setFailed(true), TILE_TIMEOUT_MS);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    })
      .once('tileload', () => window.clearTimeout(timer))
      .addTo(map);

    mapRef.current = map;
    layerRef.current = L.layerGroup().addTo(map);

    if (selectable) {
      map.on('click', (e) => {
        onPickLocation?.({
          vi_do: Number(e.latlng.lat.toFixed(6)),
          kinh_do: Number(e.latlng.lng.toFixed(6)),
        });
      });
    }

    return () => {
      window.clearTimeout(timer);
      map.remove();
      mapRef.current = null;
      layerRef.current = null;
    };
  }, [failed]);

  useEffect(() => {
    if (!layerRef.current) return;
    layerRef.current.clearLayers();

    const points = markers.filter((m) => Number.isFinite(m.lat) && Number.isFinite(m.lng));
    points.forEach((m) => {
      const circle = L.circleMarker([m.lat, m.lng], {
        radius: 9,
        fillColor: '#0f766e',
        color: '#ffffff',
        weight: 2,
        opacity: 1,
        fillOpacity: 0.95,
      });
      if (m.label) {
        circle.bindPopup(buildPopup(m, onSelectRef.current && ((id) => onSelectRef.current(id))));
      }
      circle.addTo(layerRef.current);
    });
    if (fitMarkers && points.length) {
      mapRef.current.fitBounds(
        points.map((m) => [m.lat, m.lng]),
        { padding: [40, 40], maxZoom: 15 }
      );
    }
  }, [markers, fitMarkers, failed]);

  if (failed) {
    return (
      <div
        role="alert"
        className={`flex w-full flex-col items-center justify-center gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-center ${heightClass}`}
      >
        <p className="text-sm text-slate-700">Không thể tải bản đồ số vào lúc này. Vui lòng kiểm tra kết nối mạng.</p>
        <button
          type="button"
          onClick={() => setFailed(false)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          Thử tải lại
        </button>
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      className={`isolate w-full overflow-hidden rounded-xl border border-slate-200 ${heightClass}`}
    />
  );
}
