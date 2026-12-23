"""运行配置与环境变量。"""
from __future__ import annotations

import hmac
import os

DEFAULT_PORT = 5000
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800


def admin_credentials():
    """调试（管理员）模式账号：从环境变量读取，默认不启用。"""
    username = os.environ.get("DOUDIZHU_ADMIN_USER", "admin")
    password = os.environ.get("DOUDIZHU_ADMIN_PASSWORD", "")
    return username, password


def check_admin(username: str, password: str) -> tuple[bool, str]:
    """返回 (是否通过, 错误提示)。"""
    expected_user, expected_password = admin_credentials()
    if not expected_password:
        return False, "未配置管理员账号（设置 DOUDIZHU_ADMIN_USER / DOUDIZHU_ADMIN_PASSWORD）"
    if username == expected_user and hmac.compare_digest(password, expected_password):
        return True, ""
    return False, "用户名或密码错误"
