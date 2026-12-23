# BÁO CÁO TEST CHÉO & REVIEW GĐ1 (PR #2 — `feat/backend-auth`)
**Người thực hiện:** Bùi Nhật Bảo (`24120167`) — QA & Backend nghiệp vụ phụ  
**Đối tượng review:** Nhánh `origin/feat/backend-auth` (Commit `a2baca1` của **Khoa** và chuỗi commit `a6dbff7..087d51c` của **Kha**).  
**Ngày thực hiện:** 23/12/2026

---

## 1. Tóm tắt kết quả kiểm tra tổng thể

| Hạng mục | Người làm | Trạng thái | Ghi chú |
|---|---|---|---|
| Kiến trúc Modular Monolith (`router → service → repository`) | Khoa | Đạt | Tách tầng sạch, đúng thiết kế PA03 |
| Xác thực JWT (30 phút), phân quyền 3 vai trò, `ensure_owner` | Khoa | Đạt | Có `require_roles`, đổi mật khẩu vô hiệu token cũ |
| Nghiệp vụ `UC-01..03` & chống brute-force 5 lần / 15 phút (`BR-06`) | Khoa | Đạt | Dùng dummy hash chống timing attack, khóa `FOR UPDATE` |
| Bộ test tự động `test_tai_khoan.py` (264 dòng) | Khoa | Đạt | Phủ đầy đủ happy path, lỗi biên, race condition |
| Schema PostgreSQL 21 bảng + Alembic migration + Seed | Kha | Đạt | Khớp 21 bảng PA03, có `btree_gist` & `test_schema_seed.py` |
| Vệ sinh repository & quản lý nhánh PR #2 | Kha | **Cần sửa nhẹ** | Xem 3 góp ý bên dưới trước khi merge |

---

## 2. Các vấn đề phát hiện khi Test chéo (Đề xuất xử lý trước khi merge PR #2)

### Vấn đề 1 (`P1 - High` — Vệ sinh repo / Bảo mật): File `badminton.backup` bị commit lên Git → **ĐÃ KHẮC PHỤC (`3ed2bcd`)**
- **Vị trí:** `badminton.backup` (72.5 KB, commit `5631677` trên nhánh `feat/backend-auth`).
- **Trạng thái mới nhất:** Kha đã gỡ `badminton.backup` khỏi git ở commit `3ed2bcd` (`fix: align schema with PA03 and remove backup`) và merge sạch vào `main` qua PR #2.

### Vấn đề 2 (`P2 - Medium` — Đồng bộ quy tắc dữ liệu Frontend ↔ Backend): Quy tắc `ten_hien_thi` & thang trình độ → **ĐÃ KHẮC PHỤC (PR #4)**
- **Vị trí:** `backend/app/modules/tai_khoan/validators.py` (`NAME_PATTERN = r"[A-Za-z0-9]{1,50}"`) và `frontend/src/`.
- **Trạng thái mới nhất:** Lộc đã đồng bộ thang trình độ, thông báo `401` và validation ở PR #4 (`7779f40`), và Khoa đang hoàn thiện fix trùng SĐT + thời gian khóa ở `c80a533`.

### Vấn đề 3 (`P2 - Medium` — Quy trình Git / Review): Tách nhánh theo module từ GĐ2 trở đi
- **Chi tiết:** Ở GĐ1, PR #2 có gộp chỉnh sửa cả `backend/` và `frontend/`. Từ GĐ2 trở đi, mỗi thành viên tách nhánh riêng theo đúng module được giao để tránh conflict khi merge.

---

## 3. Kế hoạch kiểm thử tiếp theo của Bảo
- Sau khi PR #2 được merge vào `main`: kéo về chạy toàn bộ `pytest` trên PostgreSQL `badminton_test` để ghi nhận baseline GĐ1 (`TC-AUTH-01..12`, `TC-DB-01..03`).
- Bắt đầu test chéo GĐ2 ngay khi Khoa hoàn thành `UC-17, 23, 04, 05, 25, 26` và Kha hoàn thành `UC-18`.
