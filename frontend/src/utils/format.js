export const formatVnd = (amount) => `${Number(amount).toLocaleString('vi-VN')}đ`;

export const formatDateTime = (value) =>
  new Date(value).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' });

/** Bỏ dấu và chữ hoa để tìm kiếm gần đúng tiếng Việt. */
export const normalizeText = (value) =>
  String(value ?? '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[đĐ]/g, 'd')
    .toLowerCase()
    .trim();
