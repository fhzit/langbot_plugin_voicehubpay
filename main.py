"""LangBot 版 VoiceHubPay 点歌券查询插件。

职责：
- 读取插件配置并构造查询服务；
- 为命令组件和群消息监听器提供配置快照与服务实例。

导入约定：插件主模块由 LangBot 运行时以顶层模块 ``main`` 导入，因此这里使用
绝对导入 ``from lib.xxx import ...``；``lib`` 是普通包，内部用相对导入。
"""

from __future__ import annotations

from typing import Any, Optional, Tuple

from langbot_plugin.api.definition.plugin import BasePlugin

from lib.config import CouponConfig
from lib.log import logger
from lib.service import CouponQueryService
from lib.texts import TEXT_CARD_DISABLED


class VoiceHubPayPlugin(BasePlugin):
    """VoiceHubPay 订单与点歌券查询插件。"""

    def __init__(self):
        super().__init__()
        self._config = CouponConfig()
        self._service: Optional[CouponQueryService] = None
        self._signature: Optional[tuple] = None

    async def initialize(self) -> None:
        """插件启动：读取一次配置并打印关键状态。"""
        await self.services()
        config = self._config
        missing = config.missing_pay_settings()
        if missing:
            logger.warning(
                "[VoiceHubPay] 未配置 %s，/查券 与 /查单 只会回复配置提示。",
                "、".join(missing),
            )
        if not config.voicehub_ready:
            logger.info(
                "[VoiceHubPay] 未配置 voicehub_base_url 或 voicehub_api_key："
                "订单仍可查询，站点券状态显示为「%s」。",
                TEXT_CARD_DISABLED,
            )
        if not config.group_ids:
            logger.warning(
                "[VoiceHubPay] 群号白名单为空：群内指令与被动识别都不会生效；"
                "需要私聊查询时请开启 allow_private。"
            )
        else:
            logger.info(
                "[VoiceHubPay] 已授权 %d 个群，被动识别%s。",
                len(config.group_ids),
                "已开启" if config.auto_query else "已关闭",
            )

    async def services(self) -> Tuple[CouponConfig, CouponQueryService]:
        """返回当前配置与服务；配置变化时重建服务。"""
        raw = self.get_config() or {}
        config = CouponConfig.from_mapping(raw)
        signature = tuple(sorted((key, repr(value)) for key, value in vars(config).items()))
        if self._service is None or signature != self._signature:
            self._config = config
            self._signature = signature
            self._service = CouponQueryService(config)
        return self._config, self._service

    @staticmethod
    def is_group(session: Any) -> bool:
        """当前会话是否为群聊。"""
        launcher_type = getattr(session, "launcher_type", None)
        return str(getattr(launcher_type, "value", launcher_type)).lower() == "group"

    @staticmethod
    def group_id(session: Any) -> str:
        """取当前群号；私聊返回空字符串。"""
        return str(getattr(session, "launcher_id", "") or "").strip()

    @staticmethod
    def params_text(context: Any) -> str:
        """把命令参数还原成空格分隔的原文。"""
        params = getattr(context, "crt_params", None)
        if params:
            return " ".join(str(item) for item in params)
        return str(getattr(context, "command_text", "") or "").strip()


__all__ = ["VoiceHubPayPlugin"]
