from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.services import fnos_api

router = APIRouter(prefix="/api/fs", tags=["fs"])


@router.get("/shared-folders")
async def list_shared_folders():
    """管理员授权给应用的目录及其展示路径；非 fnOS 环境 available 为 false"""
    if not fnos_api.is_available():
        return {"available": False, "folders": []}
    try:
        paths = await fnos_api.get_shared_folders()
    except fnos_api.FnosApiError as e:
        raise HTTPException(502, str(e))
    try:
        display = await fnos_api.convert_paths(paths)
    except fnos_api.FnosApiError:
        display = {}
    return {
        "available": True,
        "folders": [{"path": p, "display": display.get(p, p)} for p in paths],
    }


async def ensure_download_path_authorized(path: str) -> None:
    """下载目录必须位于数据共享目录或管理员授权的目录内；非 fnOS 环境不校验"""
    if not path or not fnos_api.is_available():
        return
    try:
        allowed = [settings.data_dir, *await fnos_api.get_shared_folders()]
    except fnos_api.FnosApiError as e:
        raise HTTPException(502, str(e))
    target = Path(path).resolve()
    if not any(target.is_relative_to(Path(root).resolve()) for root in allowed):
        raise HTTPException(400, "该目录未授权给应用，请先点击「授权目录」完成授权")


async def ensure_user_permission(
    uid: str | None, path: Path, permission: Literal["readable", "deletable"]
) -> None:
    """按网关注入的当前用户 uid 检查其对文件的权限；非 fnOS 环境不校验"""
    if not fnos_api.is_available():
        return
    if not uid or not uid.isdigit():
        raise HTTPException(401, "无法识别当前用户")
    try:
        acl = await fnos_api.check_user_acl(int(uid), str(path))
    except fnos_api.FnosApiError as e:
        raise HTTPException(502, str(e))
    if not acl.get(permission):
        raise HTTPException(403, "当前用户没有该文件的访问权限")
