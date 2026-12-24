import { TIME_OPTIONS } from '../constants/facility';
import { isValidVietnamesePhone } from './authValidation';
import { isInVietnam } from './geo';

/** Trả về {trường: thông báo}; rỗng nghĩa là hợp lệ. Dùng chung cho UC-17 và UC-23. */
export function validateFacilityInfo(form) {
  const errors = {};
  const ten = form.ten.trim();
  const diaChi = form.dia_chi.trim();
  const quanHuyen = form.quan_huyen.trim();
  const phone = form.so_dien_thoai.trim();

  if (!ten) errors.ten = 'Vui lòng nhập tên cơ sở.';
  else if (ten.length > 150) errors.ten = 'Tên cơ sở tối đa 150 ký tự.';
  if (!diaChi) errors.dia_chi = 'Vui lòng nhập địa chỉ.';
  else if (diaChi.length > 300) errors.dia_chi = 'Địa chỉ tối đa 300 ký tự.';
  if (!quanHuyen) errors.quan_huyen = 'Vui lòng nhập quận/huyện.';
  else if (quanHuyen.length > 100) errors.quan_huyen = 'Quận/huyện tối đa 100 ký tự.';
  if (phone && !isValidVietnamesePhone(phone)) {
    errors.so_dien_thoai = 'Hotline phải gồm 10 chữ số và bắt đầu bằng 03, 05, 07, 08 hoặc 09.';
  }
  if (!TIME_OPTIONS.includes(form.gio_mo) || !TIME_OPTIONS.includes(form.gio_dong)) {
    errors.gio_dong = 'Hệ thống chỉ cho phép hoạt động trong khung giờ từ 05:00 đến 22:00.';
  } else if (form.gio_mo >= form.gio_dong) {
    errors.gio_dong = 'Giờ đóng cửa phải sau giờ mở cửa.';
  }
  return errors;
}

export function validateRegistration(form) {
  const errors = validateFacilityInfo(form);
  const lat = Number(form.vi_do);
  const lng = Number(form.kinh_do);
  if (form.vi_do === '' || form.kinh_do === '') {
    errors.vi_do = 'Vui lòng chọn vị trí trên bản đồ hoặc nhập tọa độ.';
  } else if (!isInVietnam(lat, lng)) {
    errors.vi_do = 'Tọa độ phải nằm trong Việt Nam (vĩ độ 8.5 đến 23.4, kinh độ 102.1 đến 109.5).';
  }
  const count = Number(form.so_san_con);
  if (!Number.isInteger(count) || count < 1) errors.so_san_con = 'Số lượng sân con phải là số nguyên từ 1 trở lên.';
  else if (count > 100) errors.so_san_con = 'Số lượng sân con tối đa 100 cho mỗi hồ sơ.';
  if (!form.gpkd.length) errors.gpkd = 'Vui lòng tải lên Giấy phép kinh doanh.';
  if (!form.anh.length) errors.anh = 'Vui lòng tải lên ít nhất 1 ảnh thực tế cơ sở.';
  return errors;
}

export function validateCourt({ ten, mo_ta: moTa }, courts, courtId) {
  const errors = {};
  const name = ten.trim();
  if (!name) errors.ten = 'Vui lòng nhập tên sân con.';
  else if (name.length > 50) errors.ten = 'Tên sân con tối đa 50 ký tự.';
  else if (courts.some((c) => c.id !== courtId && c.ten.toLowerCase() === name.toLowerCase())) {
    errors.ten = 'Tên sân con đã tồn tại, vui lòng đặt tên phân biệt.';
  }
  if (moTa.trim().length > 200) errors.mo_ta = 'Mô tả tối đa 200 ký tự.';
  return errors;
}
