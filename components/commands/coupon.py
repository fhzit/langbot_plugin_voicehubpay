"""``/查券``：按订单号、爱发电订单号/交易号或点歌券码查询。"""

from __future__ import annotations

from typing import AsyncGenerator

from langbot_plugin.api.definition.components.command.command import Command
from langbot_plugin.api.entities.builtin.command.context import CommandReturn, ExecuteContext

from components.commands._shared import resolve_target
from lib.texts import TEXT_QUERY_FAILED


class CouponQuery(Command):
    """查询订单与点歌券状态。"""

    async def initialize(self) -> None:
        await super().initialize()

        @self.subcommand(name="", help="查询订单与点歌券状态", usage="查券 <订单号或点歌券码>")
        async def handler(
            self: "CouponQuery", context: ExecuteContext
        ) -> AsyncGenerator[CommandReturn, None]:
            plugin = self.plugin
            _, service = await plugin.services()
            group_id, error = await resolve_target(plugin, context.session)
            if error:
                yield CommandReturn(text=error)
                return

            query = plugin.params_text(context)
            outcome = await service.query(query, group_id)
            yield CommandReturn(text=outcome.text or TEXT_QUERY_FAILED)
