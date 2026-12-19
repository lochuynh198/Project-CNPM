import React from 'react';
import { BarChart3, Building2, CalendarRange, PlusSquare, QrCode, Sliders } from 'lucide-react';
import AppShell from '../components/AppShell';

/**
 * Layout phân hệ Chủ sân (`CHU_SAN`) — bao phủ đầy đủ UC-17 đến UC-24
 * (đã bổ sung sẵn 2 mục Đăng ký cơ sở mới UC-23 & Quản lý cụm sân/sân con UC-17 từng thiếu trên prototype cũ).
 */
export default function OwnerLayout() {
  const navItems = [
    { to: '/owner/timeline', label: 'Lịch đặt sân (Timeline)', icon: CalendarRange },
    { to: '/owner/walkin', label: 'Đặt tại chỗ & VietQR', icon: QrCode, badge: '15:00' },
    { to: '/owner/facilities', label: 'Cụm sân & Sân con', icon: Building2, badge: 'UC-17' },
    { to: '/owner/facility-register', label: 'Đăng ký cơ sở mới', icon: PlusSquare, badge: 'UC-23' },
    { to: '/owner/pricing', label: 'Cấu hình bảng giá', icon: Sliders },
    { to: '/owner/analytics', label: 'Thống kê doanh thu', icon: BarChart3 },
  ];

  return (
    <AppShell
      portalTag="OWNER DASHBOARD"
      portalTitle="Phân hệ Chủ sân — Quản lý cụm sân, Lịch đặt & Doanh thu"
      navItems={navItems}
      accentBadgeVariant="warning"
    />
  );
}

