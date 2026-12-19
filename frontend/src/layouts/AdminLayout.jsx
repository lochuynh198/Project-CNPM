import React from 'react';
import { Building, CreditCard, KanbanSquare, ShieldAlert } from 'lucide-react';
import AppShell from '../components/AppShell';

/**
 * Layout phân hệ Quản trị viên (`ADMIN`) — bao phủ đầy đủ UC-25 đến UC-28
 * (đã bổ sung sẵn mục Giám sát giao dịch & hoàn tiền VNPay UC-27 từng thiếu trên prototype cũ).
 */
export default function AdminLayout() {
  const navItems = [
    { to: '/admin/complaints', label: 'Xử lý khiếu nại (Kanban)', icon: KanbanSquare },
    { to: '/admin/facilities', label: 'Kiểm duyệt cơ sở sân', icon: Building },
    { to: '/admin/users', label: 'Người dùng & Chế tài', icon: ShieldAlert },
    { to: '/admin/transactions', label: 'Giao dịch & Hoàn tiền', icon: CreditCard, badge: 'UC-27' },
  ];

  return (
    <AppShell
      portalTag="SYSTEM ADMIN"
      portalTitle="Phân hệ Quản trị Hệ thống — Kiểm duyệt, Chế tài & Đối soát"
      navItems={navItems}
      accentBadgeVariant="info"
    />
  );
}

