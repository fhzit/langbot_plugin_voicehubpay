"""真实 HTTP 冒烟：用本地 aiohttp 桩替代两个服务端。"""

from __future__ import annotations

import asyncio

from aiohttp import web

from langbot_plugin_voicehubpay.lib.config import CouponConfig
from langbot_plugin_voicehubpay.lib.service import CouponQueryService

ORDER = "20261122153000001234"
CODE = f"{ORDER}-001"
TOKEN = "e2e-bot-token"
KEY = "e2e-vh-key"


async def _pay(request: web.Request) -> web.Response:
    assert request.headers.get("X-Bot-Token") == TOKEN
    body = await request.json()
    assert body["query"] == ORDER
    return web.json_response({
        "ok": True,
        "found_by": "shop_order",
        "source": "shop",
        "order": {
            "order_no": ORDER,
            "source": "shop",
            "amount_cents": 990,
            "amount_paid_cents": 990,
            "currency": "CNY",
            "payment_status": "paid",
            "order_status": "active",
            "fulfillment_status": "success",
            "created_at": "2026-11-22T07:30:00.000Z",
            "paid_at": "2026-11-22T07:31:00.000Z",
            "fulfilled_at": "2026-11-22T07:32:00.000Z",
            "expires_at": None,
            "items": [{"name": "点歌券", "quantity": 1, "unit_price_cents": 990, "delivery_mode": "voicehub"}],
            "buyer": {"username": "buyer01", "display_name": "下单同学", "email": "buyer01@example.com"},
            "afdian": None,
        },
        "coupons": [{
            "code": CODE,
            "masked_code": "2026****01",
            "unit_no": CODE,
            "kind": "voicehub",
            "unit_status": "success",
            "voicehub_status": "success",
            "voicehub_error": None,
            "delivered_at": "2026-11-22T07:32:00.000Z",
        }],
    })


async def _card(request: web.Request) -> web.Response:
    assert request.headers.get("x-api-key") == KEY
    assert request.query.get("code") == CODE
    return web.json_response({
        "success": True,
        "data": {
            "code": CODE,
            "status": "REDEEMED",
            "createdAt": "2026-11-22T07:30:00.000Z",
            "assignment": {"status": "USED", "usedAtText": "2026/11/22 18:00:00"},
            "redeem": {"redeemedAtText": "2026/11/22 18:00:00", "source": "SCHEDULE_AUTO", "songTitle": "告白气球", "songArtist": "周杰伦"},
        },
    })


def test_real_http_query_merges_buyer_and_card_status():
    async def run():
        app = web.Application()
        app.router.add_post("/api/bot/coupon-query", _pay)
        app.router.add_get("/api/open/card-codes/status", _card)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]
        try:
            config = CouponConfig.from_mapping({
                "voicehubpay_base_url": f"http://127.0.0.1:{port}",
                "voicehubpay_bot_token": TOKEN,
                "voicehub_base_url": f"http://127.0.0.1:{port}",
                "voicehub_api_key": KEY,
                "group_ids": "681083581",
            })
            outcome = await CouponQueryService(config).query(ORDER, "681083581")
            assert outcome.state == "ok"
            assert "下单人：buyer01（下单同学） · 邮箱：buyer01@example.com" in outcome.text
            assert "站点：已核销" in outcome.text
            assert "《告白气球》- 周杰伦" in outcome.text
            assert CODE not in outcome.text
        finally:
            await runner.cleanup()

    asyncio.run(run())
