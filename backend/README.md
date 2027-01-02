# Badminton Connect: Backend (GĐ1)

## Kiến trúc
- Client–Server 3 tầng, backend **Modular Monolith** (FastAPI), PostgreSQL.
- Mỗi module một thư mục trong `app/modules/`, gồm `router` (Controller) → `service` → `repository`.
  Thêm `models`, `schemas`; gắn router trong `app/main.py`.
- Dùng chung trong `app/core/`: cấu hình, CSDL, lỗi, JWT, phân quyền.
- Schema PostgreSQL gồm **22 bảng**; ORM models nằm theo module trong `app/modules/`.
- Đã có API module `tai_khoan` (UC-01, UC-02, UC-03).

## Schema & migration
Migration được quản lý bằng Alembic. Tạo database `badminton` và `badminton_test` trong PostgreSQL trước khi chạy.
Tệp tải lên được lưu trong `tep_tin.du_lieu` (`BYTEA`) và liên kết từ ảnh cơ sở,
giấy phép kinh doanh hoặc ảnh khiếu nại; các cột đường dẫn hiện có được giữ lại
để tương thích dữ liệu cũ.

Với database mới:
```powershell
python -m alembic upgrade head
python -m scripts.seed
```

Nếu database đã có hai bảng `nguoi_dung` và `trinh_do` được tạo trước khi thêm Alembic, ghi nhận baseline **một lần** rồi nâng cấp:
```powershell
python -m alembic stamp 0001_account_schema
python -m alembic upgrade head
python -m scripts.seed
```

Seed chạy lặp an toàn: nạp 14 bậc trình độ, danh mục tiện ích và Admin theo cấu hình `ADMIN_*`. Bảng `ngay_le` là dữ liệu lịch cần cập nhật theo từng năm.

## Chạy
```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Điền DATABASE_URL, JWT_SECRET và ADMIN_* trong .env
python -m alembic upgrade head
python -m scripts.seed
python -m uvicorn app.main:app --reload  # tài liệu API: http://localhost:8000/docs
```

## Kiểm thử
```powershell
# PowerShell: database badminton_test sẽ bị xóa/tạo lại bảng trong mỗi test
$env:TEST_DATABASE_URL="postgresql+psycopg://postgres:MAT_KHAU@localhost:5432/badminton_test"
python -m pytest -q
```

## API
| Phương thức | Đường dẫn | Quyền |
|---|---|---|
| POST | /api/auth/dang-ky | công khai |
| POST | /api/auth/dang-nhap | công khai |
| GET | /api/ho-so | đã đăng nhập |
| PATCH | /api/ho-so | Người chơi, Chủ sân |
| POST | /api/ho-so/doi-mat-khau | Người chơi, Chủ sân (trả về token mới) |
| GET | /api/trinh-do | công khai |

Đăng xuất: frontend xóa token. Lỗi trả về dạng `{"code", "message", "errors": {trường: thông báo}}`.

## Dùng phân quyền trong module khác
```python
from app.core.deps import get_current_user, require_roles, ensure_owner

user: NguoiDung = Depends(require_roles(VaiTro.CHU_SAN))
ensure_owner(co_so.id_chu_san, user)   # BR-67
```

## Quyết định ngoài đặc tả
- Đổi mật khẩu làm mọi token cũ hết hiệu lực.
- Số điện thoại gồm 10 chữ số, đầu 03, 05, 07, 08, 09.
- Tên hiển thị chỉ gồm chữ không dấu và số (1–50 ký tự).
- Email phải là @gmail.com theo ràng buộc trong Thiết kế dữ liệu.
