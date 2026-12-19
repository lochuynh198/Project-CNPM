import React from 'react';
import { CalendarClock, History, Search, ShieldCheck, Users } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import AppShell from '../components/AppShell';

/**
 * Layout phân hệ Người chơi (`NGUOI_CHOI`) — bao phủ đầy đủ menu từ UC-04 đến UC-16
 * (đã bổ sung sẵn mục Lịch sử đặt sân & Hủy sân UC-09/UC-10 từng thiếu trên prototype cũ).
 */
export default function PlayerLayout() {
  const { user } = useAuth();

  const navItems = [
    { to: '/player/courts', label: 'Tìm sân & Bản đồ', icon: Search },
    { to: '/player/bookings', label: 'Lịch sử đặt sân', icon: History, badge: 'UC-09/10' },
    { to: '/player/matchmaking', label: 'Sàn ghép kèo', icon: Users },
    { to: '/player/match-create', label: 'Tạo kèo mới', icon: CalendarClock },
    {
      to: '/player/reputation',
      label: 'Điểm uy tín & Khiếu nại',
      icon: ShieldCheck,
      badge: `${user?.diem_uy_tin ?? 90}đ`,
    },
  ];

  return (
    <AppShell
      portalTag="PLAYER PORTAL"
      portalTitle="Phân hệ Người chơi — Tìm sân, Đặt chỗ & Ghép kèo"
      navItems={navItems}
      accentBadgeVariant="primary"
    />
  );
}

