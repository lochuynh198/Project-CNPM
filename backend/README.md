# Badminton Connect: Backend (GĐ1)

## Kiến trúc
- Client–Server 3 tầng, backend **Modular Monolith** (FastAPI), PostgreSQL.
- Mỗi module một thư mục trong `app/modules/`, gồm `router` (Controller) → `service` → `repository`.
  Thêm `models`, `schemas`; gắn router trong `app/main.py`.
- Dùng chung trong `app/core/`: cấu hình, CSDL, lỗi, JWT, phân quyền.
- Đã có: module `tai_khoan` (UC-01, UC-02, UC-03).

## Chạy
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # điền DATABASE_URL, JWT_SECRET, ADMIN_*
createdb badminton
python -m scripts.seed --tao-bang
uvicorn app.main:app --reload      # tài liệu API: http://localhost:8000/docs
```

## Kiểm thử
```bash
createdb badminton_test     # dữ liệu trong CSDL này bị xóa mỗi lần test
TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/badminton_test pytest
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
