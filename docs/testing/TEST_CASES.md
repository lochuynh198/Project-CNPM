# BỘ TEST CASE HỆ THỐNG BADMINTON CONNECT
**Phụ trách:** Bùi Nhật Bảo (`24120167`)  
**Phạm vi:** Bao phủ 28 Use Cases (`UC-01` → `UC-28`), 21 bảng PostgreSQL và các quy tắc nghiệp vụ trọng yếu (`PA02`, `PA03`).

---

## NHÓM A — GĐ1: TÀI KHOẢN, JWT, PHÂN QUYỀN & SCHEMA (Sẵn sàng test chéo)

| Mã TC | UC / BR | Tên kịch bản kiểm thử | Dữ liệu đầu vào chính | Kết quả mong đợi | Mức độ |
|---|---|---|---|---|---|
| `TC-AUTH-01` | UC-01, BR-01 | Đăng ký tài khoản Người chơi thành công | `ten_hien_thi="Bao2412"`, `email=" Bao@Gmail.com "`, `so_dien_thoai="0901234567"`, `vai_tro="NGUOI_CHOI"`, `mat_khau="MatKhau123"` | HTTP `201`; `email` chuẩn hóa chữ thường `"bao@gmail.com"`; `diem_uy_tin=90`; `mat_khau_hash` dạng bcrypt 60 ký tự, không trả mật khẩu gốc. | P0 |
| `TC-AUTH-02` | UC-01, BR-04 | Chặn tự đăng ký vai trò `ADMIN` hoặc tự gán `diem_uy_tin` | `vai_tro="ADMIN"` hoặc gửi thêm `diem_uy_tin=100` | HTTP `422`, trả lỗi trường tương ứng; không tạo bản ghi trong DB. | P0 |
| `TC-AUTH-03` | UC-01, BR-02..03 | Validation đầu vào sai định dạng (mật khẩu, SĐT, email, tên) | Mật khẩu thiếu chữ hoa/số/ngắn <8 hoặc >32; SĐT sai đầu số `02...` hoặc 9 số; email không phải `@gmail.com`; tên có khoảng trắng/rỗng | HTTP `422`, `errors` chứa đúng tên trường vi phạm, response không chứa chuỗi mật khẩu. | P1 |
| `TC-AUTH-04` | UC-01 | Đăng ký trùng email / SĐT / tên hiển thị (kể cả đồng thời) | Gửi 2 request trùng `email`, `so_dien_thoai`, `ten_hien_thi` (tuần tự & song song) | Request thứ 2 trả HTTP `409` (`DA_TON_TAI`), `errors` liệt kê đủ các trường bị trùng; chỉ 1 bản ghi tồn tại trong DB. | P1 |
| `TC-AUTH-05` | UC-02 | Đăng nhập thành công & kiểm tra cấu trúc JWT 30 phút | Email & mật khẩu hợp lệ (`NGUOI_CHOI` / `CHU_SAN` / `ADMIN`) | HTTP `200`; trả `access_token`, `expires_in=1800`, `vai_tro`; decode JWT có `exp - iat == 1800`, đúng `role`. | P0 |
| `TC-AUTH-06` | UC-02 | Email không tồn tại và sai mật khẩu trả thông báo đồng nhất | Email chưa đăng ký vs email đúng + mật khẩu sai | Cả 2 trả HTTP `401` (`SAI_THONG_TIN`) cùng 1 `message` (chống dò email). | P1 |
| `TC-AUTH-07` | UC-02, BR-06 | Khóa đăng nhập tạm 15 phút sau 5 lần sai liên tiếp | Nhập sai mật khẩu 5 lần liên tiếp, lần 6 nhập đúng mật khẩu | 4 lần đầu HTTP `401`; lần 5 và lần 6 HTTP `423` (`TAM_KHOA_DANG_NHAP`); sau khi qua mốc `khoa_dang_nhap_den` đăng nhập đúng thành công và reset `so_lan_dang_nhap_sai = 0`. | P0 |
| `TC-AUTH-08` | UC-02, BR-05, SC-01 | Chặn tài khoản bị Admin `TAM_KHOA` / `KHOA_VINH_VIEN` | Tài khoản có `trang_thai = TAM_KHOA` (còn hạn) hoặc `KHOA_VINH_VIEN` | HTTP `403` (`TAI_KHOA_BI_KHOA`); nếu `TAM_KHOA` đã quá hạn `khoa_den` thì đăng nhập thành công và tự mở về `HOAT_DONG`. | P0 |
| `TC-AUTH-09` | UC-03 | Xem & cập nhật hồ sơ cá nhân (`GET/PATCH /api/ho-so`) | Token `NGUOI_CHOI`, cập nhật `ten_hien_thi`, `ma_trinh_do=8` | HTTP `200`, cập nhật `ngay_cap_nhat`; không cho sửa `diem_uy_tin` hay `vai_tro`. | P1 |
| `TC-AUTH-10` | UC-03 | Đổi mật khẩu thành công làm vô hiệu hóa mọi token cũ | `POST /api/ho-so/doi-mat-khau` với mật khẩu cũ đúng & mật khẩu mới hợp lệ | HTTP `200`, trả token mới; gọi `/api/ho-so` bằng token cũ trả HTTP `401`, dùng token mới trả HTTP `200`. | P0 |
| `TC-AUTH-11` | UC-03, BR-67 | Phân quyền 3 vai trò (`require_roles`, `ensure_owner`) | `ADMIN` gọi `PATCH /api/ho-so`; `NGUOI_CHOI` gọi endpoint `CHU_SAN`; Chủ sân B thao tác sân Chủ sân A | Đều bị chặn HTTP `403`. | P0 |
| `TC-AUTH-12` | UC-03 | Lấy danh mục 14 bậc trình độ công khai (`GET /api/trinh-do`) | Gọi không cần token | HTTP `200`, trả đúng 14 bản ghi `ma = 1..14`. | P2 |
| `TC-DB-01` | PA03 4.1 | Migration Alembic tạo đủ 21 bảng PostgreSQL & ràng buộc | Chạy `alembic upgrade head` trên DB sạch | Đủ 21 bảng, có extension `btree_gist`, các `CHECK` và partial unique index hoạt động đúng. | P0 |
| `TC-DB-02` | PA03 | Chạy `scripts/seed.py` nhiều lần (Idempotent) | Chạy `python -m scripts.seed` 2 lần liên tiếp | Không lỗi trùng khóa; `trinh_do = 14`, `tien_ich = 5`, chỉ có 1 tài khoản Admin theo `ADMIN_EMAIL`. | P1 |
| `TC-DB-03` | PA03 | Kiểm tra ràng buộc `EXCLUDE USING gist` & `CHECK` trên `bang_gia` | Insert 2 khung giờ giao nhau (`05:00–17:00` và `16:00–20:00`) cùng `(id_co_so, loai_san, loai_ngay)` khi `hieu_luc_den IS NULL` | PostgreSQL từ chối với lỗi `ExclusionViolation`. | P0 |

---

## NHÓM B — GĐ2: CỤM SÂN, BẢNG GIÁ & QUẢN TRỊ

| Mã TC | UC / BR | Tên kịch bản kiểm thử | Dữ liệu đầu vào chính | Kết quả mong đợi | Mức độ |
|---|---|---|---|---|---|
| `TC-FAC-01` | UC-04 | Tìm kiếm cụm sân theo quận/huyện, tiện ích và từ khóa | Lọc `quan_huyen="Quận 10"`, tiện ích `Máy lạnh` | Chỉ trả các cơ sở có `trang_thai = DANG_HOAT_DONG` khớp điều kiện; ẩn cơ sở `CHO_DUYET`, `TU_CHOI`, `BI_DINH_CHI`. | P1 |
| `TC-FAC-02` | UC-05 | Hiển thị tọa độ GPS trên bản đồ Leaflet | Cơ sở có `vi_do`, `kinh_do` hợp lệ | Marker hiển thị đúng vị trí và popup dẫn tới trang chi tiết cụm sân. | P2 |
| `TC-FAC-03` | UC-23, SC-05 | Chủ sân đăng ký cơ sở mới kèm ảnh & GPKD | Đầy đủ thông tin cơ sở, GPS, GPKD, ảnh thảm sân | Tạo `co_so_san` ở trạng thái `CHO_DUYET`, `id_nguoi_duyet = NULL`; chưa hiện trên trang tìm kiếm. | P1 |
| `TC-FAC-04` | UC-17, BR-67 | Chủ sân thêm/sửa sân con & chặn sửa cơ sở người khác | Chủ sân A thêm `Sân VIP 1`; Chủ sân B gọi sửa sân của Chủ sân A | Chủ sân A thành công (`201`), trùng tên sân con trong cùng cơ sở trả `409`; Chủ sân B bị chặn `403`. | P0 |
| `TC-FAC-05` | UC-18, BR-82, NFR06 | Cấu hình bảng giá mới (thấp điểm, cao điểm ×1.5, ngày cuối tuần) | `don_gia_co_ban=100000`, `he_so_gia=1.50` (`17:00–22:00`), lưu lần 2 với giá mới | Dòng cũ được cập nhật `hieu_luc_den = now()`; dòng mới `hieu_luc_den = NULL`; đơn đặt sân đã tạo trước đó giữ nguyên `khung_gio_dat.don_gia` (`BR-84`). | P0 |
| `TC-FAC-06` | UC-18 | Chặn đơn giá không hợp lệ (≤ 0 hoặc không chia hết cho 2.000đ) | `don_gia_co_ban = 99500` hoặc `gio_bat_dau >= gio_ket_thuc` | HTTP `422`, không lưu vào `bang_gia`. | P1 |
| `TC-FAC-07` | UC-25, SC-05 | Admin duyệt / từ chối hồ sơ cơ sở sân | Duyệt cơ sở `CHO_DUYET` → `DANG_HOAT_DONG`; Từ chối thiếu lý do vs có lý do | Duyệt ghi `id_nguoi_duyet`, `ngay_duyet`, tạo `thong_bao` + gửi email; Từ chối thiếu `ly_do_tu_choi` bị chặn `422`. | P1 |
| `TC-FAC-08` | UC-26, SC-01 | Admin khóa tạm 7/30 ngày, khóa vĩnh viễn và mở khóa | Admin khóa `TAM_KHOA` 7 ngày với lý do hợp lệ; sau đó `MO_KHOA` | Ghi đủ nhật ký trong `lich_su_khoa_tai_khoan`; không cho chuyển trực tiếp `TAM_KHOA → KHOA_VINH_VIEN` theo `SC-01`. | P1 |

---

## NHÓM C — GĐ3: ĐẶT SÂN, GIỮ CHỖ 15 PHÚT & THANH TOÁN VNPAY

| Mã TC | UC / BR | Tên kịch bản kiểm thử | Dữ liệu đầu vào chính | Kết quả mong đợi | Mức độ |
|---|---|---|---|---|---|
| `TC-BOOK-01` | UC-06, BR-70..71 | Xem lịch trống theo từng block 30 phút (05:00–22:00) | Chọn sân con và ngày mai | Trả đúng các block `05:00` → `21:30` với trạng thái trống / đang giữ / đã cọc. | P1 |
| `TC-BOOK-02` | UC-06, BR-72, BR-83 | **Unit Test:** Tính giá đơn đặt vắt qua mốc `17:00` | Đặt `16:00–18:00` (2 block thấp điểm `100k/h` + 2 block cao điểm `×1.5`) | Tổng tiền = `100.000 + 150.000 = 250.000đ`, tiền cọc 50% = `125.000đ`. | P0 |
| `TC-BOOK-03` | UC-06, BR-81 | **Unit Test:** Ngày lễ rơi vào ngày thường áp dụng giá cuối tuần | Ngày có trong bảng `ngay_le` (thứ Ba) | Hệ thống tra `ngay_le` và tính theo `loai_ngay = CUOI_TUAN`. | P1 |
| `TC-BOOK-04` | UC-07, BR-73, SC-02 | Tạo đơn đặt sân trực tuyến & giữ chỗ 15 phút | 2 block liên tiếp `18:00–19:00` còn trống | Tạo `dat_san` ở `CHO_THANH_TOAN_COC`, `het_han_giu_cho = ngay_tao + 15p`; 2 dòng `khung_gio_dat` có `dang_giu = true`. | P0 |
| `TC-BOOK-05` | UC-07, BR-77 | **Race Condition:** 2 người chơi đặt đồng thời cùng 1 block giờ | 2 request đồng thời (`ThreadPoolExecutor`) đặt `Sân 1, 18:00–19:00` | Đúng 1 request thành công (`201`), request còn lại bị chặn (`409` – khung giờ đã có người giữ); không phát sinh đặt trùng trong `khung_gio_dat`. | P0 |
| `TC-BOOK-06` | UC-07, BR-73 | Tự động giải phóng khung giờ sau 15 phút không cọc | Đơn `CHO_THANH_TOAN_COC` quá `het_han_giu_cho` | Job tự hủy đơn (`DA_HUY`, `huy_boi=HE_THONG`) và set `khung_gio_dat.dang_giu = false` để người khác đặt được. | P0 |
| `TC-BOOK-07` | UC-08, BR-75 | Thanh toán cọc 50% qua VNPay Sandbox & xử lý IPN Callback | Callback IPN hợp lệ (`ma_phan_hoi="00"`, chữ ký HMAC đúng) | `giao_dich` (`loai=COC`) chuyển `THANH_CONG`, `dat_san` chuyển `DA_COC`. | P0 |
| `TC-BOOK-08` | UC-08 | Chống xử lý trùng IPN Callback (Idempotency) & sai chữ ký | Gửi lại cùng 1 IPN `00` lần 2; gửi IPN giả mạo chữ ký | Lần 2 không tạo thêm giao dịch / không lỗi; IPN sai chữ ký bị từ chối và không đổi trạng thái đơn. | P0 |
| `TC-BOOK-09` | UC-11, UC-27, SC-04 | Hoàn tiền cọc tự động & xử lý ca hoàn tiền `THAT_BAI` | Hủy hợp lệ → tạo `hoan_tien`; mô phỏng VNPay trả lỗi rồi Admin hoàn thủ công | Khi hoàn thủ công (`CHUYEN_KHOAN_THU_CONG`) bắt buộc có `duong_dan_bien_lai`; chống tạo 2 bản ghi `hoan_tien` trên cùng 1 `id_giao_dich`. | P0 |
| `TC-BOOK-10` | UC-21 | Tạo mã Dynamic VietQR đúng số tiền cọc 50% | Đơn tại chỗ tổng `240.000đ` | Sinh QR với số tiền `120.000đ` và nội dung chuyển khoản chứa `ma_dat_san`. | P1 |

---

## NHÓM D — GĐ4: HỦY SÂN, GHÉP KÈO, ĐÁNH GIÁ, UY TÍN & KHIẾU NẠI

| Mã TC | UC / BR | Tên kịch bản kiểm thử | Dữ liệu đầu vào chính | Kết quả mong đợi | Mức độ |
|---|---|---|---|---|---|
| `TC-MATCH-01` | UC-09 | Xem lịch sử đặt sân phân lọc theo trạng thái | Người chơi đã có các đơn `DA_COC`, `HOAN_THANH`, `DA_HUY` | Trả đúng danh sách đơn của chính người chơi đó (không lộ đơn người khác). | P1 |
| `TC-MATCH-02` | UC-10 | Hủy đặt sân **trước mốc 8 giờ** | Đơn `DA_COC` còn > 8 giờ trước `bat_dau` | Chuyển `DA_HUY`, `dang_giu=false`, tạo lệnh hoàn 100% cọc, **không trừ** điểm uy tín. | P0 |
| `TC-MATCH-03` | UC-10 | Hủy đặt sân **dưới mốc 8 giờ** | Đơn `DA_COC` còn < 8 giờ trước `bat_dau` | Chuyển `DA_HUY`, `dang_giu=false`, **không hoàn cọc**, trừ điểm uy tín và ghi `lich_su_uy_tin` (`HUY_SAT_GIO`, `id_dat_san`). | P0 |
| `TC-MATCH-04` | UC-12, BR-29 | Tạo kèo thành công từ đơn đặt sân hợp lệ & chặn uy tín < 60 | (a) Đơn `DA_COC` của chính người chơi, uy tín 90; (b) Người chơi uy tín 55 | (a) Tạo `keo` (`DANG_TUYEN`), tự động thêm chủ kèo vào `thanh_vien_keo`; (b) Bị chặn `403`. | P0 |
| `TC-MATCH-05` | UC-13 | Tham gia kèo & tự động chuyển `DA_DU_NGUOI` khi đủ slot | Kèo cần 4 người, đang có 3 người; người thứ 4 (uy tín ≥ 60) đăng ký | Thêm vào `thanh_vien_keo`, `keo.trang_thai → DA_DU_NGUOI`; người thứ 5 bị chặn. | P0 |
| `TC-MATCH-06` | UC-14 | Rút kèo trước 8 giờ vs rút kèo sát giờ (< 8 giờ) | Thành viên rút kèo (không phải chủ kèo) ở 2 mốc thời gian | Trước 8h: `DA_RUT`, không trừ điểm; Dưới 8h: `DA_RUT`, trừ 5 điểm uy tín (`RUT_KEO_SAT_GIO`, `id_keo`); Chủ kèo không được tự rút bằng luồng thành viên. | P0 |
| `TC-MATCH-07` | UC-12..14, SC-03 | Luồng hỏi xác nhận tiếp tục ở mốc 2–3 giờ trước trận | Kèo chưa đủ người ở mốc 2–3h; có thành viên chọn `xac_nhan_tiep_tuc = false` | Kèo chuyển `DA_HUY` (`huy_boi=HE_THONG`) và kích hoạt hoàn cọc hợp lệ. | P1 |
| `TC-MATCH-08` | UC-15, BR-28..33 | **Unit Test:** Cộng/trừ điểm uy tín (biên `0` và `100`, chống trừ trùng) | Cộng `+2` khi đang `99`; trừ `-10` khi đang `5`; gọi trừ điểm 2 lần cùng `(id_nguoi_dung, ly_do, id_keo)` | Kẹp đúng trong `[0, 100]` (`100` và `0`); lần gọi thứ 2 bị chặn bởi partial unique index; `CHECK` chỉ đúng 1 FK nguồn khác `NULL`. | P0 |
| `TC-MATCH-09` | UC-15 | Đánh giá chéo ẩn danh 3 tiêu chí trong hạn 48 giờ | Thành viên A đánh giá B (`1–5` sao); thử tự đánh giá chính mình hoặc đánh giá sau 48h | Lưu `danh_gia` hợp lệ, API hiển thị không lộ `id_nguoi_danh_gia`; tự đánh giá hoặc quá 48h bị từ chối. | P1 |
| `TC-MATCH-10` | UC-16, UC-28, BR-97 | Gửi khiếu nại (kể cả ca lỗi chưa tạo đơn `id_dat_san = NULL`) & Admin xử lý | Gửi khiếu nại `HOAN_COC` kèm `ma_giao_dich_vnpay`, `noi_dung >= 20` ký tự; Admin chấp thuận/từ chối | Nội dung < 20 ký tự báo `422`; Admin chấp thuận hoàn tiền/cộng uy tín ghi `lich_su_uy_tin (id_khieu_nai)` + `hoan_tien (id_khieu_nai)`; Từ chối đặt `han_khang_nghi` (`SC-06`). | P0 |
| `TC-MATCH-11` | UC-20 | Chủ sân đặt tại chỗ cho khách vãng lai (QR cọc 50% & tiền mặt 100%) | Không cần `id_nguoi_dat`, bắt buộc `ten_khach` & `sdt_khach` 10 số; luồng 3a trả đủ tiền mặt | Trả đủ tiền mặt tạo `giao_dich (THANH_TOAN_DU, TIEN_MAT_TAI_QUAY)` và đưa `dat_san → DA_COC`; thiếu tên/SĐT khách báo `422`. | P1 |
| `TC-MATCH-12` | UC-22 | Chủ sân hủy đặt sân do sự cố bất khả kháng | Chủ sân hủy đơn `DA_COC` kèm `ly_do_huy` | Bắt buộc có `ly_do_huy`; giải phóng `khung_gio_dat`, hoàn 100% cọc cho khách, không trừ điểm uy tín khách (`BR-122`). | P0 |

---

## NHÓM E — GĐ5: THỐNG KÊ, END-TO-END & PHI CHỨC NĂNG

| Mã TC | UC / NFR | Tên kịch bản kiểm thử | Dữ liệu đầu vào chính | Kết quả mong đợi | Mức độ |
|---|---|---|---|---|---|
| `TC-SYS-01` | UC-24 | Thống kê doanh thu tách bạch lượt chơi hoàn thành & cọc phạt | Bộ đơn gồm `HOAN_THANH`, `DA_HUY` (<8h mất cọc), `DA_HUY` (>8h hoàn cọc) | Doanh thu lượt chơi và doanh thu cọc phạt hiển thị tách biệt chính xác; không tính đơn đã hoàn cọc. | P1 |
| `TC-SYS-02` | E2E | Luồng hoàn chỉnh: Đăng ký → Tìm sân → Đặt sân → Cọc → Tạo kèo → Đánh giá | Toàn bộ vòng đời trên bản deploy Render + Vercel | Dữ liệu đồng bộ xuyên suốt giữa Player, Owner và Admin, không lỗi CORS/500. | P0 |
| `TC-SYS-03` | NFR02, NFR05 | Bảo mật: Không rò rỉ `mat_khau_hash`, không sửa biên bản khiếu nại đã đóng | Kiểm tra toàn bộ response JSON và thao tác cập nhật ticket `DA_GIAI_QUYET` | Không có trường nhạy cảm trong response; ticket đã đóng bị khóa chỉnh sửa. | P0 |
| `TC-SYS-04` | NFR11 | Hiệu năng phản hồi các API chính | Đo thời gian tìm sân, tải lịch trống, tạo đơn, gửi khiếu nại | Thời gian phản hồi đạt ngưỡng NFR (`< 1.5s–3s` tùy thao tác). | P2 |
| `TC-SYS-05` | Responsive | Hiển thị giao diện trên Mobile (375px) & Desktop (1440px) | Mở bản deploy Vercel trên Chrome DevTools các kích thước màn hình | Không vỡ layout, không tràn bảng/lưới lịch 30 phút. | P2 |
