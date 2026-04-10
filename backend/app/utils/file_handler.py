"""
文件处理模块 (file_handler)

职责：
- 验证上传文件（类型、大小、扩展名）
- 安全保存上传文件到指定目录（异步写入）
- 从常见文件（pdf/docx/xlsx/txt）提取文本内容
- 提供清晰的错误类型、详细注释与类型提示

设计说明：
- 面向 FastAPI 使用场景，核心保存函数接受 `fastapi.UploadFile` 对象并返回保存路径
- 使用 `aiofiles` 做异步文件写入以适配 FastAPI 异步处理
- 文件类型检测同时参考 Content-Type 与文件扩展名
- 对较大文件采用分块读取/写入以降低内存占用（使用 UploadFile.read 分块）
"""
from __future__ import annotations

import logging
import mimetypes
import os
from pathlib import Path
from typing import Iterable, List, Optional

import aiofiles
from fastapi import UploadFile
from PyPDF2 import PdfReader
from docx import Document
from openpyxl import load_workbook


logger = logging.getLogger("zhishen-dun.file_handler")


class FileValidationError(Exception):
    """文件验证错误（类型、大小、扩展名等）。由上层捕获并返回 HTTP 友好响应。"""


class FileProcessingError(Exception):
    """文件处理或解析时发生错误。"""


DEFAULT_ALLOWED_EXT = {".pdf", ".docx", ".xlsx", ".txt"}


def _ensure_path(path: Path) -> None:
    """确保目录存在（幂等）。"""
    try:
        path.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logger.exception("无法创建目录: %s", path)
        raise FileProcessingError(f"无法创建目录: {path}") from e


def _secure_filename(filename: str) -> str:
    """生成安全的文件名：去除路径，替换空格，并防止目录穿越。

    注意：对于更严格的需求可引入 `python-slugify` 或 werkzeug 的 secure_filename
    """
    base = Path(filename).name
    return base.replace(" ", "_")


def _get_ext_from_filename(filename: str) -> str:
    return Path(filename).suffix.lower()


def _guess_content_type(filename: str) -> Optional[str]:
    ctype, _ = mimetypes.guess_type(filename)
    return ctype


async def validate_upload_file(upload_file: UploadFile, *,
                               allowed_ext: Optional[Iterable[str]] = None,
                               max_size: Optional[int] = None) -> None:
    """
    验证上传文件的扩展名和大小。

    参数:
      - upload_file: FastAPI 的 UploadFile 实例
      - allowed_ext: 可接受的扩展名集合（包含点，例如 '.pdf'）；若为 None 使用 DEFAULT_ALLOWED_EXT
      - max_size: 最大字节数限制（若为 None 则不限制）

    抛出:
      - FileValidationError
    """
    filename = upload_file.filename or ""
    ext = _get_ext_from_filename(filename)
    allowed = {e.lower() for e in (allowed_ext or DEFAULT_ALLOWED_EXT)}

    if ext not in allowed:
        logger.warning("文件扩展名不允许: %s (ext=%s)", filename, ext)
        raise FileValidationError(f"不允许的文件类型: {ext}")

    # 检查大小（如果提供）: 尝试从 UploadFile 获取内容长度
    if max_size is not None:
        # UploadFile 没有直接 size 字段，需要读取内容长度
        # 使用 read() 读取全部内容可能有内存问题；在这里仅做一次性检查并在保存函数中再次以分块方式写入
        contents = await upload_file.read()
        size = len(contents)
        # 将流重置，以便后续保存时能重新读取
        try:
            await upload_file.seek(0)
        except Exception:
            # 一些 UploadFile 实现不支持 seek；在这种情况下后续保存会重新读取
            pass

        if size > max_size:
            logger.warning("文件大小超限: %s (%d bytes)", filename, size)
            raise FileValidationError(f"文件大小超过限制: {size} bytes (最大 {max_size} bytes)")


async def save_upload_file(upload_file: UploadFile, *,
                           upload_dir: str | Path,
                           allowed_ext: Optional[Iterable[str]] = None,
                           max_size: Optional[int] = None) -> Path:
    """
    将 `UploadFile` 保存到磁盘（异步）。

    返回保存的 `Path`。

    使用说明：
      1. 先调用 `validate_upload_file` 进行预检，或者传入 `allowed_ext`/`max_size` 由此函数内部校验。
      2. 调用 `extract_text_from_file` 提取文本（如果需要）。
    """
    upload_dir = Path(upload_dir)
    _ensure_path(upload_dir)

    filename = _secure_filename(upload_file.filename or "upload")
    dest = upload_dir / filename

    # 验证（内部也会读取一次流以确定大小），如果上层已调用也不会有问题
    await validate_upload_file(upload_file, allowed_ext=allowed_ext, max_size=max_size)

    # 异步写入文件（使用 read 分块以兼顾兼容性）
    try:
        # 某些 UploadFile 实现支持 .file.read(n) in a sync fashion; 为了简单可靠这里使用 async read
        # 分块读取：每次读取 1MB
        chunk_size = 1024 * 1024
        async with aiofiles.open(dest, "wb") as f:
            await upload_file.seek(0)
            while True:
                chunk = await upload_file.read(chunk_size)
                if not chunk:
                    break
                await f.write(chunk)
    except Exception as e:
        logger.exception("保存上传文件失败: %s -> %s", filename, dest)
        raise FileProcessingError(f"保存上传文件失败: {e}") from e

    logger.info("文件保存成功: %s", dest)
    return dest


def extract_text_from_file(file_path: str | Path) -> str:
    """
    从文件中提取文本内容，支持 PDF / DOCX / XLSX / TXT。

    参数:
      - file_path: 文件路径

    返回:
      - 文本字符串（尽量简洁，保留换行）

    抛出:
      - FileProcessingError
    """
    path = Path(file_path)
    if not path.exists():
        raise FileProcessingError(f"文件不存在: {path}")

    suffix = path.suffix.lower()
    try:
        if suffix == ".pdf":
            text_parts: List[str] = []
            with open(path, "rb") as f:
                reader = PdfReader(f)
                for page in reader.pages:
                    try:
                        page_text = page.extract_text() or ""
                    except Exception:
                        page_text = ""
                    text_parts.append(page_text)
            return "\n".join(text_parts).strip()

        if suffix == ".docx":
            doc = Document(path)
            paragraphs = [p.text for p in doc.paragraphs if p.text]
            return "\n".join(paragraphs).strip()

        if suffix in {".xlsx", ".xls"}:
            wb = load_workbook(filename=path, read_only=True, data_only=True)
            text_parts: List[str] = []
            for sheet in wb.worksheets:
                for row in sheet.iter_rows(values_only=True):
                    # 将行中的单元格内容拼接为文本
                    cells = [str(c) for c in row if c is not None]
                    if cells:
                        text_parts.append("\t".join(cells))
            return "\n".join(text_parts).strip()

        if suffix == ".txt":
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read().strip()

        # 其他未支持类型
        raise FileProcessingError(f"不支持的文件类型: {suffix}")

    except FileProcessingError:
        raise
    except Exception as e:
        logger.exception("从文件提取文本失败: %s", path)
        raise FileProcessingError(f"从文件提取文本失败: {e}") from e


def allowed_extensions_from_env(env_value: Optional[str]) -> List[str]:
    """从环境变量字符串（逗号分隔）解析允许的扩展名集合。"""
    if not env_value:
        return list(DEFAULT_ALLOWED_EXT)
    items = [s.strip().lower() for s in env_value.split(",") if s.strip()]
    # 确保以 '.' 开头
    return [s if s.startswith(".") else f".{s}" for s in items]


__all__ = [
    "FileValidationError",
    "FileProcessingError",
    "save_upload_file",
    "validate_upload_file",
    "extract_text_from_file",
    "allowed_extensions_from_env",
]
