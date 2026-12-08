import os
import uuid
from pathlib import Path
from typing import Any

import httpx

GATEWAY_SOCKET = "/var/run/trim_open_gateway_apiscope.socket"
APP_NAME = "tgmedia"


class FnosApiError(Exception):
    pass


def is_available() -> bool:
    """仅在 fnOS 环境（存在网关 socket 且系统注入了 token）下可用"""
    return bool(os.environ.get("TRIM_API_TOKEN")) and Path(GATEWAY_SOCKET).exists()


async def _call(req: str, data: dict) -> Any:
    # token 会随应用重装或环境变化而更新，每次调用都从环境变量读取
    headers = {"Authorization": f"Bearer {os.environ.get('TRIM_API_TOKEN', '')}"}
    body = {"reqId": uuid.uuid4().hex, "req": req, "appName": APP_NAME, "data": data}
    transport = httpx.AsyncHTTPTransport(uds=GATEWAY_SOCKET)
    try:
        async with httpx.AsyncClient(transport=transport, timeout=10) as client:
            resp = await client.post("http://localhost/api/v1/trimapp", json=body, headers=headers)
        result = resp.json()
    except (httpx.HTTPError, ValueError) as e:
        raise FnosApiError(f"调用系统接口 {req} 失败: {e}") from e

    if result.get("code") != 0:
        raise FnosApiError(f"系统接口 {req} 返回错误: {result.get('msg') or result.get('code')}")
    return result.get("data") or {}


async def get_shared_folders() -> list[str]:
    """查询管理员授权给应用的目录"""
    data = await _call("trim.file.getSharedAccessibleFolders", {})
    return data.get("paths", [])


async def check_user_acl(uid: int, path: str) -> dict[str, bool]:
    """检查指定用户对路径的权限 {readable, writable, deletable}"""
    data = await _call("trim.file.checkUserACL", {"uid": uid, "path": path})
    return data[0] if isinstance(data, list) and data else {}


async def convert_paths(paths: list[str], language: str = "zh-CN") -> dict[str, str]:
    """将内部路径转换为用户可读的展示路径 {内部路径: 展示路径}"""
    if not paths:
        return {}
    data = await _call("trim.file.convertPath", {"path": paths, "language": language})
    return {item["path"]: item["semanticPath"] for item in data.get("result", [])}
