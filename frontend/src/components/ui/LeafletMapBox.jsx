import React, { useEffect, useRef } from 'react';
import L from 'leaflet';

/**
 * Component Bản đồ OpenStreetMap + Leaflet thực tế dùng chung cho:
 * - UC-05: Người chơi xem vị trí các cụm sân cầu lông trên bản đồ (chế độ đọc markers)
 * - UC-23: Chủ sân click chọn tọa độ GPS khi đăng ký cơ sở sân mới (`selectable = true`)
 */
export default function LeafletMapBox({
  center = [10.7972, 106.6875], // Trung tâm TP.HCM mặc định
  zoom = 13,
  markers = [],
  selectable = false,
  onPickLocation,
  heightClass = 'h-72',
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return undefined;

    const map = L.map(containerRef.current).setView(center, zoom);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map);

    const markerLayer = L.layerGroup().addTo(map);
    mapRef.current = map;
    layerRef.current = markerLayer;

    if (selectable) {
      map.on('click', (e) => {
        onPickLocation?.({
          vi_do: Number(e.latlng.lat.toFixed(6)),
          kinh_do: Number(e.latlng.lng.toFixed(6)),
        });
      });
    }

    return () => {
      map.remove();
      mapRef.current = null;
      layerRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!layerRef.current) return;
    layerRef.current.clearLayers();

    markers.forEach((m) => {
      if (typeof m.lat !== 'number' || typeof m.lng !== 'number') return;
      const circle = L.circleMarker([m.lat, m.lng], {
        radius: 9,
        fillColor: '#0f766e',
        color: '#ffffff',
        weight: 2,
        opacity: 1,
        fillOpacity: 0.95,
      });
      if (m.label) {
        circle.bindPopup(`<strong>${m.label}</strong>${m.address ? `<br/>${m.address}` : ''}`);
      }
      circle.addTo(layerRef.current);
    });
  }, [markers]);

  return (
    <div
      ref={containerRef}
      className={`isolate w-full overflow-hidden rounded-xl border border-slate-200 ${heightClass}`}
    />
  );
}

