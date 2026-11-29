"""清单与配置契约：manifest 字段、组件名、版本。"""

from __future__ import annotations

from pathlib import Path

import yaml

from langbot_plugin_voicehubpay.lib.config import CONFIG_KEYS

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_declares_every_config_key():
    data = yaml.safe_load((ROOT / "manifest.yaml").read_text(encoding="utf-8"))
    names = [item["name"] for item in data["spec"]["config"]]
    assert set(names) == set(CONFIG_KEYS)
    assert data["metadata"]["name"] == "langbot_plugin_voicehubpay"
    assert data["metadata"]["version"] == "0.1.0"
    assert data["metadata"]["repository"].endswith("/langbot_plugin_voicehubpay")


def test_components_use_expected_names_and_attrs():
    expected = {
        "components/commands/coupon.yaml": ("查券", "coupon.py", "CouponQuery"),
        "components/commands/order.yaml": ("查单", "order.py", "OrderQuery"),
        "components/event_listener/coupon_query.yaml": (
            "coupon_query",
            "coupon_query.py",
            "CouponAutoQuery",
        ),
    }
    for rel, (name, filename, attr) in expected.items():
        data = yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))
        assert data["metadata"]["name"] == name
        assert data["execution"]["python"]["path"] == filename
        assert data["execution"]["python"]["attr"] == attr
