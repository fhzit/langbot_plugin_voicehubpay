"""命令组件共用：群白名单与私聊闸门。"""

from __future__ import annotations

from typing import Any, Tuple

from lib.texts import TEXT_GROUP_DENIED, TEXT_PRIVATE_DENIED


async def resolve_target(plugin: Any, session: Any) -> Tuple[str, str]:
    """返回 ``(group_id, 错误文案)``。

    群聊校验白名单，私聊按 ``allow_private`` 放行；错误文案非空时不要再调用服务。
    """
    config, _ = await plugin.services()
    if plugin.is_group(session):
        group_id = plugin.group_id(session)
        if not config.is_group_allowed(group_id):
            return group_id, TEXT_GROUP_DENIED
        return group_id, ""
    if not config.allow_private:
        return "", TEXT_PRIVATE_DENIED
    return "", ""
