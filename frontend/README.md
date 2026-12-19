# Badminton Connect — Frontend (`frontend/`)

Phân hệ giao diện người dùng (SPA) của hệ thống **Badminton Connect**, phụ trách bởi **Huỳnh Đức Lộc (`24120198`)**.

## Kiến trúc thư mục

```text
frontend/
├── public/
│   └── _redirects              # Quy tắc SPA fallback cho Netlify
├── src/
│   ├── components/
│   │   ├── ui/                 # UI Kit dùng chung (Badge, Modal, CountdownTimer, StarRating, FileUploader, LeafletMapBox)
│   │   └── AppShell.jsx        # Khung Sidebar + Topbar + Chuông thông báo hệ thống
│   ├── constants/
│   │   └── domain.js           # 3 vai trò, 14 bậc trình độ cầu lông, hằng số JWT & khóa đăng nhập
│   ├── contexts/
│   │   ├── AuthContext.jsx     # Quản lý phiên JWT 30 phút, đăng nhập, đăng ký, cập nhật hồ sơ
│   │   └── ToastContext.jsx    # Hệ thống thông báo Toast toàn cục
│   ├── layouts/                # 3 Role Layouts (PlayerLayout, OwnerLayout, AdminLayout)
│   ├── mocks/
│   │   └── mockAuthDb.js       # Bộ dữ liệu & xử lý Mock độc lập (bao gồm khóa 15 phút khi sai 5 lần)
│   ├── pages/
│   │   ├── auth/               # UC-01 Đăng ký, UC-02 Đăng nhập, UC-03 Hồ sơ & Đổi mật khẩu
│   │   └── ModulePlaceholderPage.jsx # Khung định tuyến sẵn cho UC-04 .. UC-28
│   ├── routes/
│   │   └── ProtectedRoute.jsx  # Chặn truy cập chưa đăng nhập & truy cập chéo vai trò
│   └── services/
│       ├── httpClient.js       # Axios instance tự gắn Bearer JWT & bắt mã lỗi 401
│       └── authService.js      # Chuyển đổi linh hoạt giữa Mock độc lập và FastAPI thật
├── .env.example                # Mẫu biến môi trường Frontend
├── vercel.json                 # Quy tắc SPA fallback cho Vercel
└── package.json
```

## Chạy ở môi trường máy cá nhân

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

- Tài khoản mẫu có sẵn ở chế độ `VITE_USE_MOCK=true` (mật khẩu chung: `Password123`):
  - **Người chơi:** `player@badminton.vn`
  - **Chủ sân:** `owner@badminton.vn`
  - **Admin:** `admin@badminton.vn`
- Khi Khoa hoàn tất JWT Middleware & API `UC-01..03`, chỉ cần đổi `VITE_USE_MOCK=false` trong file `.env` và trỏ `VITE_API_BASE_URL` tới địa chỉ `uvicorn` của Backend.

