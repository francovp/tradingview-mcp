"""Exercise the same Streamable HTTP application Render starts."""

from importlib import reload

import httpx
import pytest

from tradingview_mcp import server


@pytest.mark.asyncio
async def test_render_hostname_only(monkeypatch):
    host = "example-tradingmcp.onrender.com"
    with monkeypatch.context() as env:
        env.setenv("RENDER_EXTERNAL_HOSTNAME", host)
        app = reload(server).mcp.streamable_http_app()
        try:
            async with app.router.lifespan_context(app), httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url=f"https://{host}",
            ) as client:
                headers = {"Accept": "application/json, text/event-stream"}
                request = {
                    "jsonrpc": "2.0",
                    "method": "initialize",
                    "id": 1,
                    "params": {
                        "protocolVersion": "2025-03-26",
                        "capabilities": {},
                        "clientInfo": {"name": "transport-test", "version": "1"},
                    },
                }
                accepted = await client.post("/mcp", headers=headers, json=request)
                assert accepted.status_code == 200
                assert "serverInfo" in accepted.text
                denied_host = await client.post(
                    "/mcp", headers={**headers, "Host": "unconfigured.example"}, json=request
                )
                assert denied_host.status_code == 421
                denied_origin = await client.post(
                    "/mcp",
                    headers={**headers, "Origin": "https://unconfigured.example"},
                    json=request,
                )
                assert denied_origin.status_code == 403
        finally:
            env.delenv("RENDER_EXTERNAL_HOSTNAME", raising=False)
            reload(server)
