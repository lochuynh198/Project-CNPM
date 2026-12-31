# HƯỚNG DẪN SỬ DỤNG (USER GUIDE)
**Hệ thống:** Badminton Connect — Quản lý Sân Cầu lông & Kết nối Ghép kèo Trực tuyến (Nhóm 08)  
**Biên soạn:** Bùi Nhật Bảo (`24120167`)

---

## 1. Tổng quan 3 vai trò người dùng
Hệ thống hỗ trợ 3 phân hệ tương ứng 3 vai trò (`vai_tro`):
1. **Người chơi (`NGUOI_CHOI`):** Tìm sân, đặt sân trực tuyến & cọc 50%, hủy sân, tạo/tham gia/rút kèo ghép trận, đánh giá chéo sau trận, theo dõi điểm uy tín và gửi khiếu nại.
2. **Chủ sân (`CHU_SAN`):** Đăng ký cơ sở sân mới, quản lý sơ đồ sân con, cấu hình bảng giá theo khung giờ/loại sân, theo dõi lịch Timeline, đặt sân tại chỗ cho khách vãng lai (VietQR/tiền mặt), thu nốt 50% tại quầy, điểm danh, hủy sự cố và xem báo cáo doanh thu.
3. **Quản trị viên (`ADMIN`):** Kiểm duyệt cơ sở sân mới, quản lý tài khoản & chế tài khóa/mở khóa, giám sát giao dịch/hoàn tiền và xử lý khiếu nại trên bảng Kanban.

---

## 2. Tài khoản & Xác thực (Dùng chung)
1. **Đăng ký (`UC-01`):** Truy cập `/register`, chọn vai trò **Người chơi** hoặc **Chủ sân** (vai trò Admin không tự đăng ký công khai).
   - `ten_hien_thi`: chữ không dấu và số (1–50 ký tự, không khoảng trắng).
   - `email`: định dạng `@gmail.com`.
   - `so_dien_thoai`: 10 chữ số, đầu số `03, 05, 07, 08, 09`.
   - `mat_khau`: 8–32 ký tự, gồm ít nhất 1 chữ hoa, 1 chữ thường và 1 chữ số.
   - Tài khoản mới khởi tạo với **90 điểm uy tín** (`BR-01`).
2. **Đăng nhập (`UC-02`):** Truy cập `/login`, nhập email và mật khẩu. Phiên làm việc JWT có hiệu lực **30 phút**. Nhập sai mật khẩu **5 lần liên tiếp** sẽ tự động tạm khóa đăng nhập **15 phút** (`BR-06`).
3. **Hồ sơ cá nhân & Đổi mật khẩu (`UC-03`):** Truy cập `/profile` (mục **Hồ sơ cá nhân**) để cập nhật tên hiển thị, SĐT, trình độ cầu lông (14 cấp độ chuẩn) hoặc đổi mật khẩu. Sau khi đổi mật khẩu, mọi phiên đăng nhập cũ sẽ hết hiệu lực.

---

## 3. Hướng dẫn dành cho Người chơi (`NGUOI_CHOI`)

### 3.1. Tìm kiếm sân & Đặt sân trực tuyến (`UC-04` → `UC-08`)
1. Vào **Tìm sân**, lọc theo quận/huyện, tiện ích hoặc xem trực tiếp vị trí trên bản đồ **Leaflet**.
2. Chọn cụm sân → xem **Lịch trống 30 phút** (`05:00–22:00`). Giá tự động tính theo khung thấp điểm (`05:00–17:00`), cao điểm (`17:00–22:00`, mặc định ×1.5) và giá cuối tuần/ngày lễ.
3. Chọn các block 30 phút liên tiếp → bấm **Tiến hành đặt sân**. Hệ thống giữ chỗ tạm thời **15 phút** (`CHO_THANH_TOAN_COC`).
4. Bấm **Thanh toán cọc 50%** qua VNPay/VietQR. Hoàn tất cọc, đơn chuyển sang **Đã cọc (`DA_COC`)** và sinh mã đơn `DS-YYYYMMDD-xxxx`. Phần 50% còn lại thanh toán trực tiếp tại sân.

### 3.2. Lịch sử đặt sân & Hủy sân (`UC-09`, `UC-10`)
- Vào **Lịch sử đặt sân** để theo dõi trạng thái các đơn và mã đặt sân.
- **Quy tắc hủy mốc 8 giờ:**
  - Hủy **trước giờ chơi ≥ 8 tiếng:** được hoàn **100% tiền cọc**, không bị trừ điểm uy tín.
  - Hủy **dưới 8 tiếng:** không hoàn tiền cọc và bị trừ điểm uy tín.

### 3.3. Sàn ghép kèo (`UC-12`, `UC-13`, `UC-14`)
- **Điều kiện bắt buộc:** Tài khoản phải đạt tối thiểu **60 điểm uy tín** (`BR-29`).
- **Tạo kèo (`UC-12`):** Chọn đơn đặt sân đã cọc (`DA_COC`) của chính mình → nhập trình độ yêu cầu, tổng số người (≥ 2), chi phí dự kiến mỗi người, tóm tắt & lưu ý → bấm **Tạo kèo**. Chủ kèo được tự động đưa vào danh sách thành viên.
- **Tham gia kèo (`UC-13`):** Trên **Sàn ghép kèo**, lọc theo trình độ và bấm **Tham gia kèo**. Khi đủ số người, kèo tự động chuyển sang **Đã đủ người (`DA_DU_NGUOI`)**.
- **Rút kèo (`UC-14`):** Thành viên (không phải chủ kèo) có thể rút khỏi kèo. Rút **dưới 8 tiếng** trước giờ đấu sẽ bị trừ **5 điểm uy tín**. Ở mốc 2–3 giờ trước trận, nếu kèo chưa đủ người, hệ thống gửi yêu cầu xác nhận tiếp tục.

### 3.4. Đánh giá chéo, Điểm uy tín & Gửi khiếu nại (`UC-15`, `UC-16`)
- **Đánh giá chéo (`UC-15`):** Trong vòng **48 giờ** sau khi kèo hoàn thành (`HOAN_THANH`), đánh giá ẩn danh từng bạn chơi theo 3 tiêu chí (Đúng giờ, Thái độ, Trình độ — thang 1–5 sao).
- **Điểm uy tín & Khiếu nại (`UC-16`):** Xem điểm uy tín hiện tại (thang `0–100`) và lịch sử biến động. Nếu gặp lỗi trừ tiền VNPay chưa có đơn (`BR-97`), sai hoàn cọc hoặc bị trừ điểm uy tín nhầm, bấm **Gửi khiếu nại mới**, chọn loại khiếu nại, nhập số tiền liên quan, mã giao dịch VNPay (nếu có), mô tả tối thiểu **20 ký tự** và đính kèm ảnh bằng chứng (≤ 5 MB).

---

## 4. Hướng dẫn dành cho Chủ sân (`CHU_SAN`)
1. **Đăng ký cơ sở sân (`UC-23`):** Điền tên, địa chỉ, quận/huyện, tọa độ GPS, tải Giấy phép kinh doanh & ảnh thảm sân. Hồ sơ ở trạng thái **Chờ duyệt (`CHO_DUYET`)** cho đến khi Admin phê duyệt.
2. **Quản lý sân con & Bảng giá (`UC-17`, `UC-18`):** Thêm các sân con (`TIEU_CHUAN` / `VIP`), thiết lập đơn giá cơ sở (bội số 2.000đ/giờ) và hệ số giờ cao điểm. Mỗi lần cập nhật giá tạo phiên bản hiệu lực mới, không ảnh hưởng các đơn đã đặt trước đó (`BR-84`).
3. **Lịch Timeline, Thu tiền & Điểm danh (`UC-19`):** Xem ma trận lịch theo giờ, bấm vào đơn để xác nhận **thu nốt 50% còn lại tại quầy** và ghi nhận điểm danh (`CO_MAT`, `DEN_MUON`, `DEN_MUON_QUA_45_PHUT`, `VANG_MAT`).
4. **Đặt sân tại chỗ cho khách vãng lai (`UC-20`, `UC-21`):** Nhập họ tên & SĐT khách vãng lai (10 chữ số), sinh mã **Dynamic VietQR** cọc 50% (giữ chỗ 15 phút) hoặc chọn **Thu đủ 100% tiền mặt tại quầy**.
5. **Hủy do sự cố (`UC-22`) & Doanh thu (`UC-24`):** Khi có sự cố bất khả kháng, nhập lý do hủy để giải phóng lịch và hoàn 100% cọc cho khách (không trừ uy tín khách). Xem báo cáo doanh thu tách bạch giữa lượt chơi hoàn thành và cọc phạt.

---

## 5. Hướng dẫn dành cho Quản trị viên (`ADMIN`)
1. **Kiểm duyệt cơ sở sân (`UC-25`):** Đối chiếu GPKD, ảnh thảm sân, tọa độ GPS → bấm **Phê duyệt (`DANG_HOAT_DONG`)** hoặc **Từ chối (`TU_CHOI`)** kèm lý do bắt buộc.
2. **Quản lý tài khoản & Chế tài (`UC-26`):** Lọc tài khoản có điểm uy tín `< 60`, thực hiện **Tạm khóa** (7/30 ngày), **Khóa vĩnh viễn** hoặc **Mở khóa** kèm lý do kiểm toán.
3. **Giám sát hoàn tiền & Xử lý khiếu nại (`UC-27`, `UC-28`):** Theo dõi bảng Kanban (`CHO_TIEP_NHAN` → `DANG_XU_LY` → `DA_GIAI_QUYET` / `DA_TU_CHOI`), đối chiếu biên lai VNPay và nhật ký hệ thống, ra phán quyết hoàn tiền hoặc phục hồi điểm uy tín kèm biên bản phân xử.
