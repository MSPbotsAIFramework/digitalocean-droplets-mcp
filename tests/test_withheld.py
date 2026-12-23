"""Credential-like fields never come back; descriptions carry the required notes."""
from __future__ import annotations

import json

from digitalocean_droplets_mcp.tools import generated as G


def test_user_data_and_credentials_are_dropped():
    data = {"autoscale_pool": {"id": "p", "config": {"min_instances": 1}, "droplet_template": {
        "size": "s-1vcpu-1gb", "user_data": "#cloud-config\nsecret: hunter2", "password": "x", "ssh_keys": ["ab:cd"]}}}
    text = G.render(data)
    assert "hunter2" not in text and "user_data" not in text and "password" not in text
    assert "s-1vcpu-1gb" in text


def test_name_value_pairs_with_secret_names_are_dropped():
    text = G.render({"env": [{"name": "DB_PASSWORD", "value": "hunter2"}, {"name": "REGION", "value": "nyc3"}]})
    assert "hunter2" not in text and "nyc3" in text


def test_classes_and_wording():
    ops = G.OPS
    assert {o["cls"] for o in ops} == {"read", "restricted_read", "write", "high_risk"}
    assert not G.SECRET_TOOLS and not G.NEVER_SERVED
    for o in ops:
        if o["cls"] in ("write", "high_risk"):
            assert o["name"] in G.EFFECTS and "confirm" not in {p["py"] for p in o["params"]}


def test_hyphenated_user_data_is_dropped():
    assert "hunter2" not in G.render({"x": {"user-data": "hunter2"}})


def test_truncation_hint_names_per_page_and_page():
    text = G.render({"droplets": [{"id": i} for i in range(120)]}, frozenset({"per_page", "page"}))
    assert "per_page" in text and "page" in text and "no paging parameter" not in text
