from datetime import time

from pathlib import Path as FilePath
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, Path, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.domain_enums import TrangThaiCoSo
from app.core.errors import AppError
from app.modules.co_so import schemas as s
from app.modules.co_so.service import CoSoService
from app.modules.tai_khoan.models import NguoiDung, VaiTro

router = APIRouter(prefix="/api")
chu_san_only = require_roles(VaiTro.CHU_SAN)
admin_only = require_roles(VaiTro.ADMIN)

BIGINT_MAX = 9_223_372_036_854_775_807


def get_service(db: Session = Depends(get_db)) -> CoSoService:
    return CoSoService(db)


@router.get("/co-so", response_model=s.CoSoListResponse, tags=["UC-04"])
def tim_kiem_co_so(
    tu_khoa: str | None = Query(default=None, max_length=150),
    quan_huyen: str | None = Query(default=None, max_length=100),
    gia_tu: int | None = Query(default=None, ge=0, le=1_000_000_000),
    gia_den: int | None = Query(default=None, ge=0, le=1_000_000_000),
    khung_gio: time | None = Query(default=None),
    tien_ich_ids: list[int] | None = Query(default=None),
    vi_do: float | None = Query(default=None, ge=-90, le=90),
    kinh_do: float | None = Query(default=None, ge=-180, le=180),
    page: int = Query(default=1, ge=1, le=10_000),
    page_size: int = Query(default=12, ge=1, le=50),
    service: CoSoService = Depends(get_service),
):
    return service.tim_kiem_co_so(
        tu_khoa=tu_khoa,
        quan_huyen=quan_huyen,
        gia_tu=gia_tu,
        gia_den=gia_den,
        khung_gio=khung_gio,
        tien_ich_ids=tien_ich_ids,
        vi_do=vi_do,
        kinh_do=kinh_do,
        page=page,
        page_size=page_size,
    )


@router.get("/co-so/{co_so_id}", response_model=s.CoSoDetailResponse, tags=["UC-05"])
def chi_tiet_co_so(
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    service: CoSoService = Depends(get_service),
):
    return service.chi_tiet_co_so(co_so_id)


@router.get("/tien-ich", response_model=list[s.TienIchResponse], tags=["UC-04"])
def danh_sach_tien_ich(service: CoSoService = Depends(get_service)):
    return service.repo.danh_sach_tien_ich()


UPLOAD_ROOT = FilePath(__file__).resolve().parents[3] / "uploads"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_PHOTO_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_GPKD_EXTS = ALLOWED_PHOTO_EXTS | {".pdf"}


@router.post("/chu-san/upload", response_model=s.UploadResponse, tags=["UC-17", "UC-23"])
async def tai_len_tep_co_so(
    loai: Literal["gpkd", "anh_san"] = Form(...),
    file: UploadFile = File(...),
    _: NguoiDung = Depends(chu_san_only),
):
    ext = FilePath(file.filename or "").suffix.lower()
    allowed = ALLOWED_GPKD_EXTS if loai == "gpkd" else ALLOWED_PHOTO_EXTS
    if ext not in allowed:
        raise AppError(
            422,
            "DU_LIEU_KHONG_HOP_LE",
            "Định dạng tệp không được hỗ trợ",
            {"file": f"Chỉ hỗ trợ: {', '.join(sorted(allowed))}"},
        )
    content = await file.read()
    if not content:
        raise AppError(422, "DU_LIEU_KHONG_HOP_LE", "Tệp tải lên rỗng", {"file": "Tệp tải lên rỗng"})
    if len(content) > MAX_UPLOAD_BYTES:
        raise AppError(
            422,
            "DU_LIEU_KHONG_HOP_LE",
            "Kích thước tệp vượt quá 10 MB",
            {"file": "Kích thước tệp tối đa 10 MB"},
        )
    target_dir = UPLOAD_ROOT / loai
    target_dir.mkdir(parents=True, exist_ok=True)
    saved_name = f"{uuid4().hex}{ext}"
    (target_dir / saved_name).write_bytes(content)
    return s.UploadResponse(
        duong_dan=f"/uploads/{loai}/{saved_name}",
        ten_tep=file.filename or saved_name,
    )


@router.get("/chu-san/co-so", response_model=list[s.ChuSanCoSoResponse], tags=["UC-17"])
def danh_sach_co_so_cua_toi(
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.danh_sach_co_so_cua_toi(user.id)


@router.post(
    "/chu-san/co-so",
    status_code=201,
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-23"],
)
def dang_ky_co_so(
    data: s.DangKyCoSoRequest,
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.dang_ky_co_so(user.id, data)


@router.patch(
    "/chu-san/co-so/{co_so_id}",
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-17"],
)
def cap_nhat_co_so(
    data: s.CapNhatCoSoRequest,
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.cap_nhat_co_so(user, co_so_id, data)


@router.post(
    "/chu-san/co-so/{co_so_id}/san-con",
    status_code=201,
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-17"],
)
def them_san_con(
    data: s.SanConRequest,
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.them_san_con(user, co_so_id, data)


@router.patch(
    "/chu-san/co-so/{co_so_id}/san-con/{san_con_id}",
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-17"],
)
def cap_nhat_san_con(
    data: s.SanConRequest,
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    san_con_id: int = Path(ge=1, le=BIGINT_MAX),
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.cap_nhat_san_con(user, co_so_id, san_con_id, data)


@router.patch(
    "/chu-san/co-so/{co_so_id}/san-con/{san_con_id}/trang-thai",
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-17"],
)
def doi_trang_thai_san_con(
    data: s.CapNhatTrangThaiSanConRequest,
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    san_con_id: int = Path(ge=1, le=BIGINT_MAX),
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.doi_trang_thai_san_con(user, co_so_id, san_con_id, data.trang_thai)


@router.get(
    "/chu-san/co-so/{co_so_id}/bang-gia",
    response_model=list[s.BangGiaResponse],
    tags=["UC-18"],
)
def danh_sach_bang_gia(
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.danh_sach_bang_gia(user, co_so_id)


@router.post(
    "/chu-san/co-so/{co_so_id}/bang-gia",
    status_code=201,
    response_model=s.BangGiaResponse,
    tags=["UC-18"],
)
def them_bang_gia(
    data: s.BangGiaRequest,
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.them_bang_gia(user, co_so_id, data)


@router.patch(
    "/chu-san/co-so/{co_so_id}/bang-gia/{bang_gia_id}",
    response_model=s.BangGiaResponse,
    tags=["UC-18"],
)
def cap_nhat_bang_gia(
    data: s.BangGiaRequest,
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    bang_gia_id: int = Path(ge=1, le=BIGINT_MAX),
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.cap_nhat_bang_gia(user, co_so_id, bang_gia_id, data)


@router.delete(
    "/chu-san/co-so/{co_so_id}/bang-gia/{bang_gia_id}",
    status_code=204,
    tags=["UC-18"],
)
def xoa_bang_gia(
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    bang_gia_id: int = Path(ge=1, le=BIGINT_MAX),
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    service.xoa_bang_gia(user, co_so_id, bang_gia_id)


@router.get("/admin/co-so", response_model=s.AdminCoSoListResponse, tags=["UC-25"])
def admin_danh_sach_co_so(
    trang_thai: TrangThaiCoSo | None = Query(default=None),
    tu_khoa: str | None = Query(default=None, max_length=150),
    page: int = Query(default=1, ge=1, le=10_000),
    page_size: int = Query(default=20, ge=1, le=50),
    _: NguoiDung = Depends(admin_only),
    service: CoSoService = Depends(get_service),
):
    return service.admin_danh_sach_co_so(
        trang_thai=trang_thai, tu_khoa=tu_khoa, page=page, page_size=page_size
    )


@router.patch(
    "/admin/co-so/{co_so_id}/duyet",
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-25"],
)
def admin_duyet_co_so(
    data: s.AdminDuyetCoSoRequest,
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    admin: NguoiDung = Depends(admin_only),
    service: CoSoService = Depends(get_service),
):
    return service.admin_duyet_co_so(admin.id, co_so_id, data)
