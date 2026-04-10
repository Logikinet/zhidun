from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.schemas.scan import BatchScanRequest, ScanReportOut, TextScanRequest
from app.services.auth_service import get_optional_current_user
from app.services.report_service import create_report
from app.services.scan_service import ScanService
from app.utils.file_handler import (
    FileProcessingError,
    FileValidationError,
    allowed_extensions_from_env,
    extract_text_from_file,
    save_upload_file,
)


router = APIRouter(prefix="/scan", tags=["检测"])
scan_service = ScanService()


def _safe_int_from_env(name: str, default: int) -> int:
    raw = os.getenv(name, str(default)).strip()
    clean = raw.split("#", 1)[0].strip()
    try:
        return int(clean)
    except ValueError:
        return default


@router.post(
    "/text",
    response_model=ScanReportOut,
    summary="文本检测",
    description="对输入文本执行规则检测、语义分析和可选脱敏处理。",
)
async def scan_text(
    data: TextScanRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_optional_current_user),
):
    result = await scan_service.scan_text(data.text, do_masking=data.do_masking)
    if data.save_report:
        report = create_report(
            db,
            source_type="text",
            filename=None,
            original_text=data.text,
            masked_text=result["masked_preview"],
            detections=result["detections_raw"],
            semantic=result["semantic_raw"],
            user=current_user,
        )
        result["report_id"] = report.id
        result["created_at"] = report.created_at
    result.pop("detections_raw", None)
    result.pop("semantic_raw", None)
    return result


@router.post(
    "/file",
    response_model=ScanReportOut,
    summary="文件检测",
    description="上传文件后自动提取文本并执行检测流程。",
)
async def scan_file(
    file: UploadFile = File(..., description="待检测文件（支持 PDF/DOCX/XLSX/TXT）"),
    do_masking: bool = Form(True, description="是否执行脱敏"),
    save_report: bool = Form(True, description="是否保存报告"),
    db: Session = Depends(get_db),
    current_user=Depends(get_optional_current_user),
):
    upload_dir = os.getenv("UPLOAD_DIR", "./uploads")
    allowed_types = allowed_extensions_from_env(os.getenv("ALLOWED_FILE_TYPES"))
    max_file_size = _safe_int_from_env("MAX_FILE_SIZE", 10 * 1024 * 1024)

    try:
        saved_path = await save_upload_file(
            file,
            upload_dir=upload_dir,
            allowed_ext=allowed_types,
            max_size=max_file_size,
        )
        text = extract_text_from_file(saved_path)
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileProcessingError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    result = await scan_service.scan_text(text, do_masking=do_masking)
    result["source_type"] = "file"
    result["filename"] = Path(saved_path).name
    result["original_preview"] = text[:2000]

    if save_report:
        report = create_report(
            db,
            source_type="file",
            filename=Path(saved_path).name,
            original_text=text,
            masked_text=result["masked_preview"],
            detections=result["detections_raw"],
            semantic=result["semantic_raw"],
            user=current_user,
        )
        result["report_id"] = report.id
        result["created_at"] = report.created_at

    result.pop("detections_raw", None)
    result.pop("semantic_raw", None)
    return result


@router.post(
    "/batch",
    response_model=list[ScanReportOut],
    summary="批量文本检测",
    description="批量处理多段文本，逐条返回检测结果。",
)
async def scan_batch_text(
    data: BatchScanRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_optional_current_user),
):
    raw_results = await scan_service.scan_batch_texts(data.texts, do_masking=data.do_masking)
    response_items: list[dict] = []
    for i, result in enumerate(raw_results):
        if data.save_report:
            report = create_report(
                db,
                source_type="text",
                filename=f"batch_item_{i + 1}.txt",
                original_text=result["original_preview"],
                masked_text=result["masked_preview"],
                detections=result["detections_raw"],
                semantic=result["semantic_raw"],
                user=current_user,
            )
            result["report_id"] = report.id
            result["created_at"] = report.created_at
        result.pop("detections_raw", None)
        result.pop("semantic_raw", None)
        response_items.append(result)
    return response_items
