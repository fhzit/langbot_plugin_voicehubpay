"""主插件：配置快照、服务重建与会话判定。"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from main import VoiceHubPayPlugin  # noqa: E402


def build_plugin(**overrides):
    plugin = VoiceHubPayPlugin()
    config = {
        "voicehubpay_base_url": "https://pay.example.com",
        "voicehubpay_bot_token": "token",
        "voicehub_base_url": "https://music.example.com",
        "voicehub_api_key": "key",
        "group_ids": "681083581",
        "allow_private": False,
    }
    config.update(overrides)
    plugin.config = config
    return plugin


def test_services_returns_config_and_rebuilds_on_change():
    plugin = build_plugin()

    async def run():
        first_config, first_service = await plugin.services()
        same_config, same_service = await plugin.services()
        plugin.config = {**plugin.config, "group_ids": "123456789"}
        changed_config, changed_service = await plugin.services()
        return first_config, first_service, same_config, same_service, changed_config, changed_service

    first_config, first_service, same_config, same_service, changed_config, changed_service = asyncio.run(run())
    assert first_config.group_ids == ["681083581"]
    assert first_config is same_config
    assert first_service is same_service
    assert changed_config.group_ids == ["123456789"]
    assert changed_service is not first_service


def test_is_group_and_params_text():
    plugin = build_plugin()
    group = SimpleNamespace(launcher_type=SimpleNamespace(value="group"), launcher_id=681083581)
    person = SimpleNamespace(launcher_type="person", launcher_id="u1")

    assert plugin.is_group(group) is True
    assert plugin.group_id(group) == "681083581"
    assert plugin.is_group(person) is False
    assert plugin.params_text(SimpleNamespace(crt_params=["A", "B"])) == "A B"
    assert plugin.params_text(SimpleNamespace(crt_params=[])) == ""
