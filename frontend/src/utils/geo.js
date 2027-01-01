/** Giới hạn lãnh thổ Việt Nam theo WGS-84 (BR-08 của UC-05). */
export const isInVietnam = (lat, lng) => lat >= 8.5 && lat <= 23.4 && lng >= 102.1 && lng <= 109.5;

export function distanceKm(a, b) {
  const rad = (deg) => (deg * Math.PI) / 180;
  const h =
    Math.sin(rad(b.lat - a.lat) / 2) ** 2 +
    Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(rad(b.lng - a.lng) / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.sqrt(h));
}

export const directionsUrl = (lat, lng) => `https://www.google.com/maps/dir/?api=1&destination=${lat},${lng}`;
