"""Hand-written change tools: sent once, outcome reported as it is known (unknown / not carried out / refused)."""
from __future__ import annotations

import json

import httpx
import pytest
from fastmcp import Client

from conftest import build_mcp

CHANGES = [
    ("digitalocean_create_droplet", {"name": "a", "region": "nyc3", "size": "s-1vcpu-1gb", "image": "ubuntu-24-04-x64"}),
    ("digitalocean_delete_droplet", {"droplet_id": 1}),
    ("digitalocean_delete_snapshot", {"snapshot_id": 1}),
    ("digitalocean_droplet_action", {"droplet_id": 1, "type": "reboot"}),
]


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    import asyncio

    async def fast(*a, **k):
        return None

    monkeypatch.setattr(asyncio, "sleep", fast)


async def run(name, args, responder):
    calls = []

    def handler(request):
        calls.append(request)
        return responder(request)

    async with Client(build_mcp(handler)) as client:
        result = await client.call_tool(name, args)
    return json.loads(result.data), calls


@pytest.mark.parametrize("name,args", CHANGES)
@pytest.mark.parametrize("resp", [
    lambda r: httpx.Response(500, json={"message": "x"}),
    lambda r: httpx.Response(503, text="down"),
    lambda r: httpx.Response(302, headers={"Location": "https://example.invalid/"}),
    lambda r: httpx.Response(200, text="<html>"),
    lambda r: httpx.Response(200, content=b""),
])
async def test_unknown_outcome_is_not_retried(name, args, resp):
    body, calls = await run(name, args, resp)
    assert len(calls) == 1
    assert "may already have been carried out" in body["error"]["message"]
    assert body["error"]["retryable"] is False


@pytest.mark.parametrize("name,args", CHANGES)
async def test_timeout_is_unknown_and_sent_once(name, args):
    def boom(request):
        raise httpx.ReadTimeout("t", request=request)

    body, calls = await run(name, args, boom)
    assert len(calls) == 1
    assert "may already have been carried out" in body["error"]["message"] and body["error"]["retryable"] is False


@pytest.mark.parametrize("name,args", CHANGES)
async def test_429_is_not_carried_out_and_retryable(name, args):
    body, calls = await run(name, args, lambda r: httpx.Response(429, json={"message": "slow"}))
    assert "Not carried out" in body["error"]["message"] and body["error"]["retryable"] is True


@pytest.mark.parametrize("name,args", CHANGES)
async def test_4xx_gives_vendor_reason(name, args):
    body, calls = await run(name, args, lambda r: httpx.Response(422, json={"message": "bad size"}))
    assert len(calls) == 1
    assert body["error"]["message"] == "bad size" and body["error"]["retryable"] is False


async def test_read_still_retries_5xx():
    body, calls = await run("digitalocean_list_regions", {}, lambda r: httpx.Response(503, json={"message": "x"}))
    assert len(calls) > 1 and body["error"]["retryable"] is True
