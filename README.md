# Badminton Connect — Nhóm 08 (Nhập môn Công nghệ Phần mềm)

Hệ thống Quản lý Sân Cầu lông & Kết nối Ghép kèo Trực tuyến (**Badminton Connect**).

## Cấu trúc thư mục dự án

```text
Project CNPM/
├── backend/            # FastAPI (Python 3.10+, uvicorn) + PostgreSQL (21 bảng)
├── frontend/           # React + Vite + Tailwind CSS + React Router + Leaflet
├── render.yaml         # Blueprint cấu hình triển khai Backend & PostgreSQL trên Render
├── .gitignore          # Quy tắc bỏ qua file tạm / biến môi trường chung toàn repo
└── README.md           # Tài liệu tổng quan dự án
```

## Công nghệ sử dụng

- **Frontend (`frontend/`):** React 18, Vite, Tailwind CSS, React Router v6, Axios, Leaflet (OpenStreetMap), Lucide Icons.
- **Backend (`backend/`):** Python 3.10+, FastAPI, Uvicorn, SQLAlchemy / SQLModel, PostgreSQL, JWT + bcrypt, WebSocket.
- **Triển khai (Deploy):**
  - **Frontend:** Vercel hoặc Netlify (Root Directory: `frontend`).
  - **Backend + Database:** Render hoặc Railway (`render.yaml` ở thư mục gốc).

## Hướng dẫn chạy nhanh Frontend (chế độ độc lập / Mock)

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Mở trình duyệt tại `http://localhost:5173`. Khi `VITE_USE_MOCK=true`, giao diện hoạt động độc lập với bộ dữ liệu mẫu để phát triển song song trước khi kết nối API Backend thật.

## Kết nối PostgreSQL dùng chung

Hướng dẫn cấu hình Backend/Frontend và kết nối database cho các thành viên nằm tại [HUONG_DAN_DATABASE_CHUNG.md](HUONG_DAN_DATABASE_CHUNG.md). Không commit connection string hoặc file backup PostgreSQL lên GitHub.
