export function isValidVietnamesePhone(value) {
  return /^0[35789]\d{8}$/.test(value);
}

export function isValidPassword(value) {
  return (
    typeof value === 'string' &&
    value.length >= 8 &&
    value.length <= 32 &&
    new TextEncoder().encode(value).length <= 72 &&
    /\p{Lu}/u.test(value) &&
    /\p{Ll}/u.test(value) &&
    /\p{Nd}/u.test(value)
  );
}

export function getApiErrorMessage(error, fallback) {
  const data = error?.response?.data;
  if (typeof data?.message === 'string') return data.message;
  if (typeof data?.detail === 'string') return data.detail;

  if (Array.isArray(data?.detail)) {
    const validationMessage = data.detail.find((item) => typeof item?.msg === 'string')?.msg;
    if (validationMessage) return validationMessage;
  }

  const fieldMessage = Object.values(data?.errors || {}).find((message) => typeof message === 'string');
  if (fieldMessage) return fieldMessage;
  if (error?.message && !error?.isAxiosError) return error.message;
  return fallback;
}
