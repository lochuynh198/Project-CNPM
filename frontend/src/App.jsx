import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ROLE_HOME_PATH, ROLES } from './constants/domain';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { ToastProvider } from './contexts/ToastContext';
import AdminLayout from './layouts/AdminLayout';
import OwnerLayout from './layouts/OwnerLayout';
import PlayerLayout from './layouts/PlayerLayout';
import LoginPage from './pages/auth/LoginPage';
import ProfilePage from './pages/auth/ProfilePage';
import RegisterPage from './pages/auth/RegisterPage';
import ModulePlaceholderPage from './pages/ModulePlaceholderPage';
import { GuestOnlyRoute, ProtectedRoute } from './routes/ProtectedRoute';

function RootRedirect() {
  const { isAuthenticated, user } = useAuth();
  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }
  return <Navigate to={ROLE_HOME_PATH[user.vai_tro] || '/player/courts'} replace />;
}

/**
 * Trang Hồ sơ cá nhân (`UC-03`) tự động hiển thị bên trong đúng Layout của vai trò đang đăng nhập.
 */
function RoleScopedProfileRoute() {
  const { user } = useAuth();
  if (user?.vai_tro === ROLES.OWNER) return <OwnerLayout />;
  if (user?.vai_tro === ROLES.ADMIN) return <AdminLayout />;
  return <PlayerLayout />;
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<RootRedirect />} />

            {/* Nhóm Auth dành cho khách chưa đăng nhập (UC-01, UC-02) */}
            <Route element={<GuestOnlyRoute />}>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
            </Route>

            {/* Hồ sơ cá nhân & đổi mật khẩu dùng chung cho cả 3 vai trò (UC-03) */}
            <Route
              element={<ProtectedRoute allowedRoles={[ROLES.PLAYER, ROLES.OWNER, ROLES.ADMIN]} />}
            >
              <Route element={<RoleScopedProfileRoute />}>
                <Route path="/profile" element={<ProfilePage />} />
              </Route>
            </Route>

            {/* ================= PHÂN HỆ NGƯỜI CHƠI (UC-04 -> UC-16) ================= */}
            <Route element={<ProtectedRoute allowedRoles={[ROLES.PLAYER]} />}>
              <Route path="/player" element={<PlayerLayout />}>
                <Route index element={<Navigate to="courts" replace />} />
                <Route
                  path="courts"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-04 · UC-05"
                      stage="GĐ2"
                      backendOwner="Khoa"
                      title="Tìm kiếm cụm sân & Bản đồ OpenStreetMap (Leaflet)"
                      description="Tìm kiếm cụm sân theo từ khóa, quận/huyện, mức giá, khung giờ, tiện ích và xem vị trí trực quan trên bản đồ Leaflet."
                      showMapPreview
                      highlights={[
                        'Chuyển đổi Danh sách / Bản đồ Leaflet thật (thay thế bản đồ SVG mô phỏng của prototype)',
                        'Trang chi tiết cụm sân, danh sách tiện ích, ảnh thực tế và sơ đồ sân con',
                      ]}
                    />
                  }
                />
                <Route
                  path="courts/:courtId/booking"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-06 · UC-07 · UC-08"
                      stage="GĐ3"
                      backendOwner="Kha"
                      title="Lưới lịch 30 phút, Giữ chỗ 15:00 & Thanh toán cọc 50% VNPay"
                      description="Chọn sân con, chọn các khung giờ 30 phút (05:00 – 22:00), giữ chỗ 15 phút chống đặt trùng và thanh toán cọc qua VNPay."
                      highlights={[
                        'Tính giá linh hoạt theo giờ thường, cao điểm, cuối tuần/ngày lễ và sân VIP',
                        'Đồng hồ đếm ngược 15:00 đồng bộ mốc het_han_giu_cho từ Backend & xử lý mã lỗi 409 Conflict',
                      ]}
                    />
                  }
                />
                <Route
                  path="payment/result"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-08"
                      stage="GĐ3"
                      backendOwner="Kha"
                      title="Kết quả Thanh toán cọc VNPay"
                      description="Hiển thị biên lai mã đơn đặt sân, số tiền đã cọc 50% và phần còn lại thanh toán tại sân."
                    />
                  }
                />
                <Route
                  path="bookings"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-09 · UC-10 · UC-11"
                      stage="GĐ4"
                      backendOwner="Bảo & Kha"
                      title="Lịch sử đặt sân & Hủy đặt sân theo mốc 8 giờ"
                      description="Theo dõi danh sách các đơn đặt sân của người chơi và thực hiện hủy đơn trực tuyến (bổ sung màn hình còn thiếu ở TC-12 & TC-13)."
                      highlights={[
                        'Lọc đơn theo trạng thái: Chờ thanh toán cọc, Đã cọc, Đang diễn ra, Hoàn thành, Đã hủy',
                        'Hộp thoại xác nhận hủy đơn tự động cảnh báo: hủy trước ≥ 8h hoàn 100% cọc, < 8h mất cọc',
                      ]}
                    />
                  }
                />
                <Route
                  path="matchmaking"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-13 · UC-14"
                      stage="GĐ4"
                      backendOwner="Bảo"
                      title="Sàn ghép kèo cầu lông & Quản lý tham gia"
                      description="Lọc kèo theo 14 bậc trình độ, khu vực, trạng thái; tham gia kèo (yêu cầu điểm uy tín ≥ 60), rút khỏi kèo hoặc chủ kèo hủy kèo (khắc phục TC-19)."
                    />
                  }
                />
                <Route
                  path="match-create"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-12"
                      stage="GĐ4"
                      backendOwner="Bảo"
                      title="Tạo bài đăng ghép kèo mới"
                      description="Khởi tạo phòng ghép kèo từ đơn đặt sân đã xác nhận (cách giờ thi đấu ≥ 24 giờ, điểm uy tín ≥ 60)."
                    />
                  }
                />
                <Route
                  path="matches/:matchId/rating"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-15"
                      stage="GĐ4"
                      backendOwner="Bảo"
                      title="Đánh giá người chơi sau trận (cửa sổ 48 giờ)"
                      description="Chấm sao và nhận xét đồng đội sau khi trận đấu hoàn thành để cập nhật điểm uy tín cộng đồng."
                    />
                  }
                />
                <Route
                  path="reputation"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-16"
                      stage="GĐ4"
                      backendOwner="Bảo"
                      title="Lịch sử Điểm uy tín & Gửi khiếu nại kèm bằng chứng"
                      description="Theo dõi sổ cái biến động điểm uy tín và gửi phiếu khiếu nại đính kèm ảnh biên lai VNPay / bằng chứng."
                    />
                  }
                />
              </Route>
            </Route>

            {/* ================= PHÂN HỆ CHỦ SÂN (UC-17 -> UC-24) ================= */}
            <Route element={<ProtectedRoute allowedRoles={[ROLES.OWNER]} />}>
              <Route path="/owner" element={<OwnerLayout />}>
                <Route index element={<Navigate to="timeline" replace />} />
                <Route
                  path="timeline"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-19 · UC-22"
                      stage="GĐ3 – GĐ4"
                      backendOwner="Kha"
                      title="Lịch đặt sân Timeline Realtime & Chủ sân hủy đơn"
                      description="Ma trận lịch đặt các sân con theo thời gian thực qua WebSocket (wss:// + fallback polling 15s), thu 50% tại quầy và hủy đơn do sự cố (khắc phục TC-27)."
                    />
                  }
                />
                <Route
                  path="walkin"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-20 · UC-21"
                      stage="GĐ4"
                      backendOwner="Kha"
                      title="Đặt sân tại chỗ (Walk-in) & Dynamic VietQR giữ chỗ 15:00"
                      description="Tạo nhanh đơn cho khách vãng lai tại quầy, sinh mã Dynamic VietQR cọc 50% và tự đóng popup ngay khi IPN/WebSocket báo thành công."
                    />
                  }
                />
                <Route
                  path="facilities"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-17"
                      stage="GĐ2"
                      backendOwner="Khoa"
                      title="Quản lý thông tin cụm sân & Sơ đồ sân con"
                      description="Cập nhật tiện ích, ảnh cụm sân, giờ mở cửa (05:00 – 22:00) và danh sách sân con Tiêu chuẩn / VIP (bổ sung màn hình thiếu ở TC-23)."
                    />
                  }
                />
                <Route
                  path="facility-register"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-23"
                      stage="GĐ2"
                      backendOwner="Khoa"
                      title="Đăng ký cơ sở sân cầu lông mới"
                      description="Nộp hồ sơ mở sân gồm Giấy phép kinh doanh, ảnh thực tế mặt thảm sân và chấm chọn tọa độ GPS trên bản đồ Leaflet gửi Admin duyệt."
                      showMapPreview
                    />
                  }
                />
                <Route
                  path="pricing"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-18"
                      stage="GĐ2 – GĐ3"
                      backendOwner="Kha"
                      title="Cấu hình bảng giá linh hoạt"
                      description="Thiết lập đơn giá cơ bản (bội số 2.000đ) và hệ số theo loại sân (Tiêu chuẩn/VIP), loại ngày (Thường/Cuối tuần & Lễ) và khung giờ."
                    />
                  }
                />
                <Route
                  path="analytics"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-24"
                      stage="GĐ5"
                      backendOwner="Khoa"
                      title="Thống kê hoạt động & Doanh thu cụm sân"
                      description="Báo cáo doanh thu ca hoàn thành, tiền cọc không hoàn lại (đơn hủy < 8h) và tỷ lệ lấp đầy theo Tuần / Tháng / Năm."
                    />
                  }
                />
              </Route>
            </Route>

            {/* ================= PHÂN HỆ ADMIN (UC-25 -> UC-28) ================= */}
            <Route element={<ProtectedRoute allowedRoles={[ROLES.ADMIN]} />}>
              <Route path="/admin" element={<AdminLayout />}>
                <Route index element={<Navigate to="complaints" replace />} />
                <Route
                  path="complaints"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-28"
                      stage="GĐ4"
                      backendOwner="Bảo"
                      title="Bảng Kanban Tiếp nhận & Xử lý khiếu nại"
                      description="Đối chiếu biên lai VNPay, ảnh bằng chứng và phê duyệt hoàn tiền / khôi phục điểm uy tín hoặc từ chối kèm giải trình."
                    />
                  }
                />
                <Route
                  path="facilities"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-25"
                      stage="GĐ2"
                      backendOwner="Khoa"
                      title="Kiểm duyệt hồ sơ cơ sở sân đăng ký mới"
                      description="Thẩm định GPKD, ảnh thảm sân, vị trí GPS; phê duyệt kích hoạt hoặc từ chối kèm lý do (đã sửa cấu trúc Modal form ở TC-30)."
                    />
                  }
                />
                <Route
                  path="users"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-26"
                      stage="GĐ2"
                      backendOwner="Khoa"
                      title="Quản lý tài khoản người dùng & Áp dụng chế tài"
                      description="Tìm kiếm, lọc nhanh tài khoản có điểm uy tín < 60, khóa tạm thời 7/30 ngày hoặc khóa vĩnh viễn kèm lưu lịch sử (đã sửa lỗi Modal TC-32)."
                    />
                  }
                />
                <Route
                  path="transactions"
                  element={
                    <ModulePlaceholderPage
                      ucCode="UC-27"
                      stage="GĐ3"
                      backendOwner="Kha"
                      title="Giám sát giao dịch & Lệnh hoàn tiền VNPay toàn hệ thống"
                      description="Tra cứu tập trung nhật ký giao dịch cọc và xử lý đối soát hoàn tiền (bổ sung màn hình thiếu ở TC-33)."
                    />
                  }
                />
              </Route>
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}

