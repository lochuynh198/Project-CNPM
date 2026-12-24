import {
  AUTH_LOCK_MINUTES,
  AUTH_LOCK_THRESHOLD,
  DEFAULT_JWT_EXPIRE_MINUTES,
  ROLES,
} from '../constants/domain';
import { isValidPassword } from '../utils/authValidation';

// v2: đổi thang trình độ theo PA03 (1 = cao nhất), bỏ dữ liệu mock lưu theo thang cũ.
const MOCK_DB_KEY = 'bc_mock_auth_db_v2';

const SEED_USERS = [
  {
    id: 1,
    ho_ten: 'Nguyễn Minh Anh',
    email: 'player@badminton.vn',
    so_dien_thoai: '0901234567',
    password: 'Password123',
    vai_tro: ROLES.PLAYER,
    diem_uy_tin: 90,
    id_trinh_do: 11,
    trang_thai: 'HOAT_DONG',
  },
  {
    id: 2,
    ho_ten: 'Trần Quốc Huy',
    email: 'owner@badminton.vn',
    so_dien_thoai: '0902345678',
    password: 'Password123',
    vai_tro: ROLES.OWNER,
    diem_uy_tin: 95,
    id_trinh_do: null,
    trang_thai: 'HOAT_DONG',
  },
  {
    id: 3,
    ho_ten: 'Lê Hoàng Nam',
    email: 'admin@badminton.vn',
    so_dien_thoai: '0903456789',
    password: 'Password123',
    vai_tro: ROLES.ADMIN,
    diem_uy_tin: 100,
    id_trinh_do: null,
    trang_thai: 'HOAT_DONG',
  },
];

const SEED_NOTIFICATIONS = {
  [ROLES.PLAYER]: [
    {
      id: 'n-p1',
      tieu_de: 'Chào mừng đến với Badminton Connect',
      noi_dung: 'Điểm uy tín khởi tạo của người chơi mới là 90 điểm theo quy tắc hệ thống.',
      thoi_gian: 'Vừa xong',
      da_doc: false,
      link: '/player/reputation',
    },
    {
      id: 'n-p2',
      tieu_de: 'Kèo giao lưu tối nay còn 1 slot',
      noi_dung: 'CLB Cầu Lông Bình Thạnh · 18:00 – 20:00 · Trình độ Trung bình.',
      thoi_gian: '15 phút trước',
      da_doc: false,
      link: '/player/matchmaking',
    },
  ],
  [ROLES.OWNER]: [
    {
      id: 'n-o1',
      tieu_de: 'Lịch đặt sân hôm nay đã đồng bộ',
      noi_dung: 'Sẵn sàng kết nối WebSocket thời gian thực khi Backend GĐ4 hoàn tất.',
      thoi_gian: '10 phút trước',
      da_doc: false,
      link: '/owner/timeline',
    },
  ],
  [ROLES.ADMIN]: [
    {
      id: 'n-a1',
      tieu_de: '3 hồ sơ cơ sở sân đang chờ kiểm duyệt',
      noi_dung: 'Vui lòng đối chiếu GPKD và định vị GPS trước khi phê duyệt.',
      thoi_gian: '30 phút trước',
      da_doc: false,
      link: '/admin/facilities',
    },
    {
      id: 'n-a2',
      tieu_de: '2 phiếu khiếu nại mới chờ tiếp nhận',
      noi_dung: 'Ưu tiên xử lý các hồ sơ đối soát biên lai VNPay quá 24 giờ.',
      thoi_gian: '1 giờ trước',
      da_doc: false,
      link: '/admin/complaints',
    },
  ],
};

function loadDb() {
  try {
    const raw = localStorage.getItem(MOCK_DB_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed.users) && parsed.users.length > 0) {
        return {
          users: parsed.users,
          loginAttempts: parsed.loginAttempts || {},
          notifications: parsed.notifications || SEED_NOTIFICATIONS,
        };
      }
    }
  } catch {
    // ignore broken storage
  }
  const initial = {
    users: SEED_USERS,
    loginAttempts: {},
    notifications: SEED_NOTIFICATIONS,
  };
  saveDb(initial);
  return initial;
}

function saveDb(db) {
  try {
    localStorage.setItem(MOCK_DB_KEY, JSON.stringify(db));
  } catch {
    // ignore
  }
}

function sanitizeUser(u) {
  const { password, ...safe } = u;
  return safe;
}

function buildMockJwt(user) {
  const expiresAt = Date.now() + DEFAULT_JWT_EXPIRE_MINUTES * 60 * 1000;
  const payload = btoa(
    encodeURIComponent(
      JSON.stringify({
        sub: String(user.id),
        email: user.email,
        vai_tro: user.vai_tro,
        exp: Math.floor(expiresAt / 1000),
      })
    )
  );
  return {
    access_token: `mock.${payload}.sig`,
    token_type: 'bearer',
    expires_at: expiresAt,
  };
}

function delay(ms = 220) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export const mockAuthApi = {
  async login({ email, password }) {
    await delay();
    const db = loadDb();
    const normalizedEmail = String(email || '').trim().toLowerCase();
    const now = Date.now();
    const attempt = db.loginAttempts[normalizedEmail] || { count: 0, lockUntil: 0 };

    if (attempt.lockUntil && attempt.lockUntil > now) {
      const remainSec = Math.ceil((attempt.lockUntil - now) / 1000);
      const err = new Error(
        `Tài khoản đang tạm khóa đăng nhập do nhập sai ${AUTH_LOCK_THRESHOLD} lần. Vui lòng thử lại sau ${Math.ceil(remainSec / 60)} phút.`
      );
      err.status = 423;
      err.lockUntil = attempt.lockUntil;
      throw err;
    }

    const user = db.users.find((u) => u.email.toLowerCase() === normalizedEmail);
    if (!user || user.password !== String(password || '')) {
      const nextCount = (attempt.lockUntil && attempt.lockUntil <= now ? 0 : attempt.count) + 1;
      if (nextCount >= AUTH_LOCK_THRESHOLD) {
        const lockUntil = now + AUTH_LOCK_MINUTES * 60 * 1000;
        db.loginAttempts[normalizedEmail] = { count: nextCount, lockUntil };
        saveDb(db);
        const err = new Error(
          `Bạn đã nhập sai ${AUTH_LOCK_THRESHOLD} lần liên tiếp. Tài khoản bị tạm khóa đăng nhập trong ${AUTH_LOCK_MINUTES} phút.`
        );
        err.status = 423;
        err.lockUntil = lockUntil;
        throw err;
      }

      db.loginAttempts[normalizedEmail] = { count: nextCount, lockUntil: 0 };
      saveDb(db);
      const left = AUTH_LOCK_THRESHOLD - nextCount;
      const err = new Error(
        `Email hoặc mật khẩu không chính xác (còn ${left} lần thử trước khi khóa ${AUTH_LOCK_MINUTES} phút).`
      );
      err.status = 401;
      throw err;
    }

    if (user.trang_thai !== 'HOAT_DONG') {
      const err = new Error('Tài khoản của bạn đang bị khóa bởi Quản trị viên.');
      err.status = 403;
      throw err;
    }

    delete db.loginAttempts[normalizedEmail];
    saveDb(db);

    const tokenBundle = buildMockJwt(user);
    return {
      ...tokenBundle,
      user: sanitizeUser(user),
    };
  },

  async register({ ho_ten, email, so_dien_thoai, password, confirmPassword, vai_tro }) {
    await delay();
    const db = loadDb();
    const normalizedEmail = String(email || '').trim().toLowerCase();
    const name = String(ho_ten || '').trim();
    const phone = String(so_dien_thoai || '').trim();
    if (!isValidPassword(String(password || ''))) {
      throw new Error('Mật khẩu phải từ 8 đến 32 ký tự, gồm chữ hoa, chữ thường và số.');
    }
    if (password !== confirmPassword) {
      throw new Error('Mật khẩu xác nhận không khớp.');
    }
    const duplicates = [
      [db.users.some((user) => user.ho_ten === name), 'Tên đăng nhập đã tồn tại. Vui lòng dùng tên đăng nhập khác.'],
      [db.users.some((user) => user.email.toLowerCase() === normalizedEmail), 'Email này đã được đăng ký tài khoản. Vui lòng dùng email khác hoặc đăng nhập.'],
      [db.users.some((user) => user.so_dien_thoai === phone), 'Số điện thoại này đã được đăng ký tài khoản. Vui lòng dùng số khác hoặc đăng nhập.'],
    ];
    const duplicate = duplicates.find(([exists]) => exists);
    if (duplicate) {
      const err = new Error(duplicate[1]);
      err.status = 409;
      throw err;
    }

    const role = vai_tro === ROLES.OWNER ? ROLES.OWNER : ROLES.PLAYER;
    const newUser = {
      id: Date.now(),
      ho_ten: name,
      email: normalizedEmail,
      so_dien_thoai: phone,
      password: String(password || ''),
      vai_tro: role,
      // Theo BR-01 PA02/PA03: Người chơi mới khởi tạo 90 điểm uy tín
      diem_uy_tin: 90,
      id_trinh_do: null,
      trang_thai: 'HOAT_DONG',
    };

    db.users.push(newUser);
    saveDb(db);
    return { message: 'Đăng ký tài khoản thành công' };
  },

  async updateProfile(userId, { ho_ten, so_dien_thoai, id_trinh_do }) {
    await delay();
    const db = loadDb();
    const idx = db.users.findIndex((u) => u.id === userId);
    if (idx === -1) {
      const err = new Error('Không tìm thấy hồ sơ người dùng.');
      err.status = 404;
      throw err;
    }
    const phone = String(so_dien_thoai ?? db.users[idx].so_dien_thoai).trim();
    if (db.users.some((user) => user.id !== userId && user.so_dien_thoai === phone)) {
      const err = new Error('Số điện thoại này đã được đăng ký tài khoản. Vui lòng dùng số khác hoặc đăng nhập.');
      err.status = 409;
      throw err;
    }
    db.users[idx] = {
      ...db.users[idx],
      ho_ten: String(ho_ten || db.users[idx].ho_ten).trim(),
      so_dien_thoai: phone,
      id_trinh_do:
        id_trinh_do === undefined
          ? db.users[idx].id_trinh_do
          : id_trinh_do === null
            ? null
            : Number(id_trinh_do),
    };
    saveDb(db);
    return sanitizeUser(db.users[idx]);
  },

  async changePassword(userId, { currentPassword, newPassword }) {
    await delay();
    const db = loadDb();
    const idx = db.users.findIndex((u) => u.id === userId);
    if (idx === -1) {
      throw new Error('Không tìm thấy tài khoản.');
    }
    if (db.users[idx].password !== String(currentPassword || '')) {
      const err = new Error('Mật khẩu hiện tại không chính xác.');
      err.status = 400;
      throw err;
    }
    if (db.users[idx].password === String(newPassword || '')) {
      const err = new Error('Mật khẩu mới không được trùng mật khẩu cũ.');
      err.status = 400;
      throw err;
    }
    if (!isValidPassword(String(newPassword || ''))) {
      throw new Error('Mật khẩu phải từ 8 đến 32 ký tự, gồm chữ hoa, chữ thường và số.');
    }
    db.users[idx].password = String(newPassword || '');
    saveDb(db);
    return { ok: true };
  },

  getNotifications(role) {
    const db = loadDb();
    return db.notifications[role] || [];
  },

  markAllNotificationsRead(role) {
    const db = loadDb();
    if (Array.isArray(db.notifications[role])) {
      db.notifications[role] = db.notifications[role].map((n) => ({ ...n, da_doc: true }));
      saveDb(db);
    }
    return db.notifications[role] || [];
  },
};

