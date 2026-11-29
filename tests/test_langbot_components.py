"""LangBot 组件发现、命令与被动监听的真实加载测试。"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("langbot_plugin")

from langbot_plugin.api.entities import events
from langbot_plugin.utils.discover.engine import ComponentDiscoveryEngine

from langbot_plugin_voicehubpay.lib.config import CouponConfig
from langbot_plugin_voicehubpay.lib.service import Outcome
from langbot_plugin_voicehubpay.lib.texts import TEXT_GROUP_DENIED, TEXT_PRIVATE_DENIED

ROOT = Path(__file__).resolve().parents[1]


class StubService:
    def __init__(self):
        self.calls = []

    async def query(self, text, group_id=""):
        self.calls.append((text, group_id))
        return Outcome("ok", f"结果:{text}")


class StubPlugin:
    def __init__(self, config, service):
        self.config_obj = config
        self.service = service

    async def services(self):
        return self.config_obj, self.service

    @staticmethod
    def is_group(session):
        value = getattr(session, "launcher_type", None)
        return str(getattr(value, "value", value)).lower() == "group"

    @staticmethod
    def group_id(session):
        return str(getattr(session, "launcher_id", "") or "")

    @staticmethod
    def params_text(context):
        params = getattr(context, "crt_params", None)
        return " ".join(str(x) for x in params) if params else ""


def config(**overrides):
    base = {
        "voicehubpay_base_url": "https://pay.example.com",
        "voicehubpay_bot_token": "token",
        "voicehub_base_url": "https://music.example.com",
        "voicehub_api_key": "key",
        "group_ids": "681083581",
        "allow_private": False,
    }
    base.update(overrides)
    return CouponConfig.from_mapping(base)


def load_component(filename, attr, stub):
    old = os.getcwd()
    os.chdir(ROOT)
    try:
        engine = ComponentDiscoveryEngine()
        manifest = engine.load_component_manifest(str(ROOT / filename), no_save=True)
        assert manifest is not None
        cls = manifest.get_python_component_class()
        component = cls()
        component.plugin = stub
        asyncio.run(component.initialize())
        return component
    finally:
        os.chdir(old)


def run(gen):
    async def collect():
        return [item async for item in gen]

    return asyncio.run(collect())


def test_manifest_and_components_discover():
    old = os.getcwd()
    os.chdir(ROOT)
    try:
        engine = ComponentDiscoveryEngine()
        for filename, attr in (
            ("components/commands/coupon.yaml", "CouponQuery"),
            ("components/commands/order.yaml", "OrderQuery"),
            ("components/event_listener/coupon_query.yaml", "CouponAutoQuery"),
        ):
            manifest = engine.load_component_manifest(str(ROOT / filename), no_save=True)
            assert manifest is not None, filename
            assert manifest.get_python_component_class().__name__ == attr
    finally:
        os.chdir(old)


@pytest.mark.parametrize("filename,attr", [
    ("components/commands/coupon.yaml", "CouponQuery"),
    ("components/commands/order.yaml", "OrderQuery"),
])
def test_command_queries_whitelisted_group(filename, attr):
    stub = StubPlugin(config(), StubService())
    component = load_component(filename, attr, stub)
    ctx = SimpleNamespace(
        crt_params=["20261122153000001234"],
        session=SimpleNamespace(launcher_type=SimpleNamespace(value="group"), launcher_id="681083581"),
    )
    returns = run(component.registered_subcommands[""].subcommand(component, ctx))
    assert returns[0].text == "结果:20261122153000001234"
    assert stub.service.calls == [("20261122153000001234", "681083581")]


def test_command_refuses_other_group_without_query():
    stub = StubPlugin(config(), StubService())
    component = load_component("components/commands/coupon.yaml", "CouponQuery", stub)
    ctx = SimpleNamespace(
        crt_params=["20261122153000001234"],
        session=SimpleNamespace(launcher_type=SimpleNamespace(value="group"), launcher_id="999"),
    )
    returns = run(component.registered_subcommands[""].subcommand(component, ctx))
    assert returns[0].text == TEXT_GROUP_DENIED
    assert stub.service.calls == []


def test_private_command_refused_by_default():
    stub = StubPlugin(config(), StubService())
    component = load_component("components/commands/coupon.yaml", "CouponQuery", stub)
    ctx = SimpleNamespace(
        crt_params=["20261122153000001234"],
        session=SimpleNamespace(launcher_type=SimpleNamespace(value="person"), launcher_id="u1"),
    )
    returns = run(component.registered_subcommands[""].subcommand(component, ctx))
    assert returns[0].text == TEXT_PRIVATE_DENIED


class EventContext:
    def __init__(self, text, group_id="681083581"):
        self.event = SimpleNamespace(
            launcher_type=SimpleNamespace(value="group"),
            launcher_id=group_id,
            text_message=text,
        )
        self.replies = []
        self.prevented = False

    async def reply(self, chain):
        self.replies.append(chain)

    def prevent_default(self):
        self.prevented = True


def test_group_listener_replies_and_prevents_default():
    stub = StubPlugin(config(), StubService())
    component = load_component("components/event_listener/coupon_query.yaml", "CouponAutoQuery", stub)
    ctx = EventContext("20261122153000001234")
    asyncio.run(component.registered_handlers[events.GroupNormalMessageReceived][0](ctx))
    assert stub.service.calls == [("20261122153000001234", "681083581")]
    assert len(ctx.replies) == 1
    assert ctx.replies[0][0].text == "结果:20261122153000001234"
    assert ctx.prevented is True


def test_group_listener_silent_for_other_group_and_non_candidate():
    stub = StubPlugin(config(), StubService())
    component = load_component("components/event_listener/coupon_query.yaml", "CouponAutoQuery", stub)
    other = EventContext("20261122153000001234", group_id="999")
    asyncio.run(component.registered_handlers[events.GroupNormalMessageReceived][0](other))
    text = EventContext("今天天气不错")
    asyncio.run(component.registered_handlers[events.GroupNormalMessageReceived][0](text))
    assert stub.service.calls == []
    assert other.replies == [] and text.replies == []
