/**
 * Bảng giá (UC-18). Mỗi dòng khớp bảng `bang_gia`: đơn giá cơ bản tính theo giờ và là bội số của 2.000đ,
 * nên giá mỗi khung 30 phút là bội số của 1.000đ.
 */
export const PRICE_STEP = 2000;
export const PEAK_START = '17:00';
export const DEFAULT_PEAK_FACTOR = 1.5;
export const DAY_TYPES = { NGAY_THUONG: 'Ngày thường (Thứ 2 – Thứ 6)', CUOI_TUAN: 'Cuối tuần / Ngày lễ' };

/** Giá một khung 30 phút, làm tròn đến 1.000đ (NFR06). */
export function slotPrice(row) {
  return Math.round((row.don_gia_co_ban * Math.round(row.he_so_gia * 100)) / 200000) * 1000;
}

export const hourPrice = (row) => slotPrice(row) * 2;

/** config: { gia, he_so, phu_thu } → 4 dòng giá của một loại sân. */
export function buildRows(loaiSan, { gia, he_so: heSo, phu_thu: phuThu }) {
  return Object.keys(DAY_TYPES).flatMap((loaiNgay) => {
    const donGia = Number(gia) + (loaiNgay === 'CUOI_TUAN' ? Number(phuThu) : 0);
    return [
      { loai_san: loaiSan, loai_ngay: loaiNgay, gio_bat_dau: '05:00', gio_ket_thuc: PEAK_START, don_gia_co_ban: donGia, he_so_gia: 1 },
      { loai_san: loaiSan, loai_ngay: loaiNgay, gio_bat_dau: PEAK_START, gio_ket_thuc: '22:00', don_gia_co_ban: donGia, he_so_gia: Number(heSo) },
    ];
  });
}

/** Ngược lại với buildRows, dùng để điền form từ bảng giá đang áp dụng. */
export function configFromRows(rows, loaiSan) {
  const find = (day, start) => rows.find((r) => r.loai_san === loaiSan && r.loai_ngay === day && r.gio_bat_dau === start);
  const base = find('NGAY_THUONG', '05:00');
  if (!base) return null;
  return {
    gia: String(base.don_gia_co_ban),
    he_so: String(find('NGAY_THUONG', PEAK_START).he_so_gia),
    phu_thu: String(find('CUOI_TUAN', '05:00').don_gia_co_ban - base.don_gia_co_ban),
  };
}

export function validatePriceConfig({ gia, he_so: heSo, phu_thu: phuThu }) {
  const errors = {};
  const price = Number(gia);
  const factor = Number(heSo);
  const extra = Number(phuThu);
  if (gia === '' || !(price > 0)) errors.gia = 'Giá phải lớn hơn 0.';
  else if (price % PRICE_STEP !== 0) errors.gia = 'Giá mỗi giờ phải là bội số của 2.000đ (mỗi 30 phút là bội số của 1.000đ).';
  if (heSo === '' || !(factor >= 1)) errors.he_so = 'Hệ số phải từ 1 trở lên để giá cao điểm không thấp hơn thấp điểm.';
  else if (factor >= 100) errors.he_so = 'Hệ số phải nhỏ hơn 100.';
  else if (Number(factor.toFixed(2)) !== factor) errors.he_so = 'Hệ số chỉ có tối đa 2 chữ số thập phân.';
  if (phuThu === '' || !(extra >= 0)) errors.phu_thu = 'Phụ thu không được âm.';
  else if (extra % PRICE_STEP !== 0) errors.phu_thu = 'Phụ thu mỗi giờ phải là bội số của 2.000đ.';
  return errors;
}

export const currentPriceRows = (facility) => facility.bang_gia.find((v) => !v.hieu_luc_den)?.rows ?? [];

/** Các mức giá theo giờ của những loại sân mà cơ sở đang có; null khi chưa có bảng giá. */
export function priceRange(facility) {
  const types = new Set(facility.san_con.map((c) => c.loai_san));
  const prices = currentPriceRows(facility)
    .filter((r) => types.has(r.loai_san))
    .map(hourPrice);
  return prices.length ? { prices, min: Math.min(...prices), max: Math.max(...prices) } : null;
}
