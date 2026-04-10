from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.report import router as report_router
from app.api.v1.scan import router as scan_router

router = APIRouter()
router.include_router(auth_router)
router.include_router(scan_router)
router.include_router(report_router)


@router.get("/ping", tags=["系统"], summary="接口连通测试", description="用于快速验证 v1 API 是否可访问。")
async def ping():
    return {"message": "pong", "api_version": "v1"}
