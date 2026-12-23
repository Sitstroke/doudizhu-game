"""运行配置与环境变量。"""
from __future__ import annotations

import hmac
import os

DEFAULT_PORT = 5000
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800

DEFAULT_ADMIN_USER = "admin"
DEFAULT_ADMIN_PASSWORD = "421111"


def admin_credentials():
    """调试（管理员）模式账号：默认 admin / 421111，可用环境变量覆盖（密码设为空可禁用）。"""
    username = os.environ.get("DOUDIZHU_ADMIN_USER", DEFAULT_ADMIN_USER)
    password = os.environ.get("DOUDIZHU_ADMIN_PASSWORD", DEFAULT_ADMIN_PASSWORD)
    return username, password


def check_admin(username: str, password: str) -> tuple[bool, str]:
    """返回 (是否通过, 错误提示)。"""
    expected_user, expected_password = admin_credentials()
    if not expected_password:
        return False, "管理员账号未启用（DOUDIZHU_ADMIN_PASSWORD 为空）"
    if username == expected_user and hmac.compare_digest(password, expected_password):
        return True, ""
    return False, "用户名或密码错误"
