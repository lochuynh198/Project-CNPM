# KẾ HOẠCH KIỂM THỬ (TEST PLAN)
**Dự án:** Hệ thống Quản lý Sân Cầu lông & Ghép kèo Trực tuyến (**Badminton Connect** — Nhóm 08)  
**Người lập:** Bùi Nhật Bảo (`24120167`) — Phụ trách Backend nghiệp vụ phụ & Kiểm thử  
**Giai đoạn:** GĐ1 – Nền tảng (áp dụng xuyên suốt GĐ1 → GĐ5)  
**Tài liệu tham chiếu:** `Nhom08_PA01.html`, `Nhom08_PA02.html` (28 Use Cases, 6 State Charts `SC-01..SC-06`), `Nhom08_PA03.html` (21 bảng PostgreSQL, kiến trúc Modular Monolith FastAPI + React).

---

## 1. Mục tiêu kiểm thử
1. Xác minh toàn bộ **28 Use Cases (`UC-01` → `UC-28`)** và **6 vòng đời trạng thái (`SC-01` → `SC-06`)** hoạt động đúng đặc tả nghiệp vụ.
2. Đảm bảo tính toàn vẹn dữ liệu & tài chính trên PostgreSQL (21 bảng):
   - Chống đặt trùng khung giờ đồng thời (Race Condition) bằng partial unique index trên `khung_gio_dat (id_san_con, ngay, gio_bat_dau) WHERE dang_giu = true`.
   - Đảm bảo tính chính xác phép tính giá vắt qua mốc `17:00`, cuối tuần/ngày lễ và làm tròn bội số `1.000 VNĐ` (`BR-72`, `BR-81..84`, `NFR06`).
   - Không phát sinh thu trùng/hoàn trùng trên `giao_dich` và `hoan_tien`; giữ nguyên giá đã chốt ở đơn cũ khi chủ sân đổi bảng giá.
   - Đảm bảo quy tắc điểm uy tín (`0–100`, mặc định `90`, ngưỡng ghép kèo `>= 60`, chống cộng/trừ điểm trùng).
3. Xác minh bảo mật & phân quyền 3 vai trò (`NGUOI_CHOI`, `CHU_SAN`, `ADMIN`): JWT hết hạn 30 phút, khóa đăng nhập 15 phút khi sai 5 lần liên tiếp (`BR-06`), mật khẩu băm `bcrypt`, đổi mật khẩu vô hiệu hóa token cũ.
4. Phát hiện và xử lý sớm lỗi qua **test chéo** code giữa các thành viên và quản lý tập trung trên **GitHub Issues**.

---

## 2. Phạm vi & Chiến lược kiểm thử theo 5 giai đoạn

| Giai đoạn | Trọng tâm kiểm thử | Loại kiểm thử | Công cụ / Môi trường |
|---|---|---|---|
| **GĐ1 – Nền tảng** | Schema 21 bảng + Alembic migration + Seed (`Kha`); JWT, phân quyền 3 vai trò, `UC-01..03` (`Khoa`); Khung UI & Auth (`Lộc`) | Test Plan, Test Case, API Integration Test, Cross-Test Review | `pytest`, FastAPI `TestClient`, PostgreSQL `badminton_test` |
| **GĐ2 – Dữ liệu sân** | `UC-04, 05` (Tìm sân, bản đồ), `UC-17, 23` (Quản lý & đăng ký sân), `UC-18` (Bảng giá & `EXCLUDE USING gist`), `UC-25, 26` (Admin duyệt sân, chế tài) | API Test, Boundary Test, Permission Test | `pytest`, Swagger UI (`/docs`), Postman |
| **GĐ3 – Đặt sân & Thanh toán** | `UC-06` (Lịch trống & tính giá), `UC-07` (Đặt sân, giữ chỗ 15 phút), `UC-08, 11, 21, 27` (VNPay IPN, VietQR, QueryDR, Hoàn tiền) | **Unit Test hàm tính giá**, Race Condition Test (`ThreadPoolExecutor`), Webhook/IPN Idempotency Test | `pytest`, VNPay Sandbox, `badminton_test` |
| **GĐ4 – Chức năng phụ thuộc** | `UC-09, 10` (Lịch sử & Hủy sân mốc 8h), `UC-12..14` (Ghép kèo), `UC-15, 16` (Đánh giá, Uy tín, Khiếu nại), `UC-28` (Admin xử lý khiếu nại), `UC-20, 22`, Background Jobs & WebSocket | **Unit Test hàm cộng/trừ điểm uy tín**, API Test, State Transition Test (`SC-01..SC-06`), WebSocket Realtime Test | `pytest`, FastAPI WebSocket test, Browser DevTools |
| **GĐ5 – Hoàn thiện & Deploy** | `UC-24` (Thống kê doanh thu), kiểm thử End-to-End toàn luồng, kiểm thử Responsive & hiệu năng trên bản deploy thật | System / E2E Test, Cross-browser & Responsive Test, Smoke Test Production | Render/Railway (Backend + DB), Vercel/Netlify (Frontend) |

---

## 3. Môi trường & Dữ liệu kiểm thử

### 3.1. Môi trường Backend & Database
- **Backend:** Python 3.10+, FastAPI, SQLAlchemy 2.0, Alembic, `pytest`.
- **Database kiểm thử:** PostgreSQL riêng `badminton_test` (bắt buộc dùng PostgreSQL thật, **không thay bằng SQLite** vì hệ thống dùng `enum`, `timestamptz`, partial unique index và `EXCLUDE USING gist` với extension `btree_gist`).
- **Lệnh chạy kiểm thử chuẩn (PowerShell):**
  ```powershell
  Set-Location backend
  $env:TEST_DATABASE_URL="postgresql+psycopg://postgres:<MAT_KHAU>@localhost:5432/badminton_test"
  python -m pytest -v
  ```

### 3.2. Dữ liệu kiểm thử (Seed & Fixture)
- **Danh mục nạp sẵn (`scripts/seed.py`):** 14 bậc trình độ (`trinh_do.ma = 1..14`), 5 tiện ích cơ bản (`tien_ich`), 1 tài khoản `ADMIN` cấu hình qua biến môi trường (`ADMIN_*`, theo `BR-04`).
- **Tài khoản test mẫu:**
  - Người chơi đủ uy tín (`diem_uy_tin = 90`), Người chơi dưới ngưỡng (`diem_uy_tin = 55`), Người chơi bị `TAM_KHOA` và `KHOA_VINH_VIEN`.
  - Chủ sân A (sở hữu Cơ sở A — kiểm tra sở hữu `ensure_owner` theo `BR-67`) và Chủ sân B (kiểm tra chặn truy cập chéo cơ sở).
  - Admin (`vai_tro = ADMIN`).
- **Lịch & Bảng giá mẫu:** Cơ sở có sân `TIEU_CHUAN` và `VIP`, khung thấp điểm `05:00–17:00`, khung cao điểm `17:00–22:00` (`he_so_gia = 1.50`), dữ liệu `ngay_le` để test quy đổi sang giá `CUOI_TUAN`.

---

## 4. Quy trình Test chéo & Quản lý lỗi (GitHub Issues)

### 4.1. Quy trình làm việc
1. Thành viên hoàn thành tính năng và mở Pull Request (PR).
2. **Bảo** pull nhánh về chạy `pytest` + kiểm tra đối chiếu đặc tả PA02/PA03 + test API/UI theo `docs/testing/TEST_CASES.md`.
3. Nếu phát hiện lỗi, tạo **GitHub Issue** theo mẫu `.github/ISSUE_TEMPLATE/bug_report.md`, gán nhãn mức độ và gắn người phụ trách (`Assignee`).
4. Sau khi dev sửa và push commit mới, QA re-test (kiểm thử lại) và chạy regression test toàn bộ suite trước khi đóng Issue & approve PR.

### 4.2. Phân loại mức độ nghiêm trọng (Severity)
- **`P0 - Blocker`:** Sập hệ thống, đặt trùng khung giờ thành công, sai tính tiền/hoàn tiền, lộ mật khẩu/token, vượt quyền Admin/Chủ sân. *(Chặn merge ngay lập tức).*
- **`P1 - High`:** Luồng chính của Use Case không chạy được hoặc sai chuyển trạng thái `SC-01..SC-06`. *(Phải sửa trước khi chốt giai đoạn).*
- **`P2 - Medium`:** Lỗi luồng thay thế, thiếu thông báo lỗi chi tiết, lệch nhỏ giữa Backend và Frontend.
- **`P3 - Low`:** Lỗi giao diện nhẹ, chính tả, căn chỉnh UI không ảnh hưởng nghiệp vụ.

---

## 5. Tiêu chí Vào / Ra (Entry & Exit Criteria)
- **Entry Criteria (bắt đầu test một PR/Giai đoạn):** Code chạy được không lỗi cú pháp, migration sạch (`alembic upgrade head`), không commit file nhạy cảm (`.env`, `*.backup`).
- **Exit Criteria (hoàn tất giai đoạn):**
  - 100% test case mức `P0` và `P1` đạt `Passed`.
  - `python -m pytest` pass 100% không có test lỗi.
  - Không còn lỗi `P0` hoặc `P1` đang mở trên GitHub Issues.

---

## 6. Ma trận truy vết 28 Use Cases (Traceability Matrix)

| GĐ | Use Case | Module | Dev chính | Nhóm Test Case |
|---|---|---|---|---|
| GĐ1 | `UC-01`, `UC-02`, `UC-03` | Tài khoản, JWT & Phân quyền | Khoa | `TC-AUTH-01` → `TC-AUTH-12` |
| GĐ1 | Schema 21 bảng, Migration, Seed | Database / Core | Kha | `TC-DB-01` → `TC-DB-03` |
| GĐ2 | `UC-04`, `UC-05` | Tìm kiếm sân & Bản đồ | Khoa | `TC-FAC-01` → `TC-FAC-02` |
| GĐ2 | `UC-17`, `UC-23` | Quản lý & Đăng ký cụm sân | Khoa | `TC-FAC-03` → `TC-FAC-04` |
| GĐ2 | `UC-18` | Cấu hình bảng giá | Kha | `TC-FAC-05` → `TC-FAC-06` |
| GĐ2 | `UC-25`, `UC-26` | Admin duyệt sân & quản lý tài khoản | Khoa | `TC-FAC-07` → `TC-FAC-08` |
| GĐ3 | `UC-06` | Lịch trống & Tính giá khung giờ | Kha | `TC-BOOK-01` → `TC-BOOK-03` |
| GĐ3 | `UC-07` | Đặt sân, giữ chỗ 15p, chống trùng | Kha | `TC-BOOK-04` → `TC-BOOK-06` |
| GĐ3 | `UC-08`, `UC-11`, `UC-21`, `UC-27` | VNPay, IPN, VietQR, Hoàn tiền, QueryDR | Kha | `TC-BOOK-07` → `TC-BOOK-10` |
| GĐ4 | `UC-09`, `UC-10` | Lịch sử & Hủy đặt sân (Người chơi) | Bảo | `TC-MATCH-01` → `TC-MATCH-03` |
| GĐ4 | `UC-12`, `UC-13`, `UC-14` | Tạo, Tham gia, Rút kèo | Bảo | `TC-MATCH-04` → `TC-MATCH-07` |
| GĐ4 | `UC-15`, `UC-16`, `UC-28` | Đánh giá, Điểm uy tín, Khiếu nại | Bảo | `TC-MATCH-08` → `TC-MATCH-10` |
| GĐ4 | `UC-19`, `UC-20`, `UC-22`, Jobs, WS | Quản lý lịch đặt sân (thu 50% tại quầy, điểm danh), đặt tại chỗ, chủ sân hủy, Realtime | Kha | `TC-MATCH-11` → `TC-MATCH-13` |
| GĐ5 | `UC-24`, E2E, Deploy, Responsive | Thống kê doanh thu & Hệ thống | Khoa, Lộc, Bảo | `TC-SYS-01` → `TC-SYS-05` |
