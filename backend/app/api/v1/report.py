from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.schemas.report import ReportDetailOut, ReportListItemOut, ReportStatsOut
from app.services.auth_service import get_current_user
from app.services.report_service import get_report_by_id, get_report_stats, list_reports

router = APIRouter(prefix="/reports", tags=["报告"])


@router.get(
    "/stats/summary",
    response_model=ReportStatsOut,
    summary="报告统计汇总",
    description="返回当前用户的报告数量与风险等级分布。",
)
def report_summary(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return get_report_stats(db, current_user)


@router.get(
    "/{report_id}",
    response_model=ReportDetailOut,
    summary="报告详情",
    description="按报告 ID 查询详细检测结果。",
)
def get_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    report = get_report_by_id(db, report_id, current_user)
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在或无权限访问")
    return report


@router.get(
    "",
    response_model=list[ReportListItemOut],
    summary="报告列表",
    description="分页查询当前用户报告历史。",
)
def get_reports(
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    safe_limit = min(max(limit, 1), 100)
    safe_offset = max(offset, 0)
    return list_reports(db, current_user, limit=safe_limit, offset=safe_offset)
