"""白名单群内直接发送订单号/券码时自动查询（EventListener）。"""

from __future__ import annotations

from langbot_plugin.api.definition.components.common.event_listener import EventListener
from langbot_plugin.api.entities import context, events
from langbot_plugin.api.entities.builtin.platform import message as platform_message

from lib.contract import STATE_OK
from lib.detect import looks_like_coupon_query
from lib.log import logger


class CouponAutoQuery(EventListener):
    """监听群普通消息，命中订单号/券码时静默查询并接管消息。"""

    def __init__(self):
        super().__init__()

        @self.handler(events.GroupNormalMessageReceived)
        async def on_group_message(event_context: context.EventContext) -> None:
            try:
                await self._handle(event_context)
            except Exception as exc:  # noqa: BLE001 - 监听器异常不得影响消息主流程
                logger.warning("[VoiceHubPay] 群消息查询异常: %s", exc)

    async def _handle(self, event_context: context.EventContext) -> None:
        plugin = self.plugin
        config, service = await plugin.services()
        if not config.auto_query:
            return

        event = event_context.event
        group_id = str(getattr(event, "launcher_id", "") or "").strip()
        if not group_id or not plugin.is_group(event) or not config.is_group_allowed(group_id):
            return

        text = str(getattr(event, "text_message", "") or "").strip()
        if not text or text.startswith("/") or not looks_like_coupon_query(text):
            return

        outcome = await service.query(text, group_id)
        if outcome.state != STATE_OK or not outcome.text:
            return

        await event_context.reply(
            platform_message.MessageChain([platform_message.Plain(text=outcome.text)])
        )
        event_context.prevent_default()
