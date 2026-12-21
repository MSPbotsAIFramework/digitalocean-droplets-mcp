"""Reference-data tools an agent needs before creating a Droplet:
digitalocean_list_regions, digitalocean_list_sizes, digitalocean_list_images.
"""

from __future__ import annotations

import json
from typing import Callable

from fastmcp import FastMCP
from mcp.types import ToolAnnotations

from digitalocean_droplets_mcp.client import DigitalOceanClient
from digitalocean_droplets_mcp.errors import UpstreamApiError, error_envelope, handle_upstream_error, invalid_argument, not_configured
from digitalocean_droplets_mcp.pagination import has_more, resolve_limit

ClientFactory = Callable[[], DigitalOceanClient | None]

SUPPORTED_IMAGE_TYPES = ("distribution", "application", "private")


def _compact_region(region: dict) -> dict:
    return {
        "slug": region.get("slug"),
        "name": region.get("name"),
        "available": region.get("available"),
        "sizes": region.get("sizes"),
    }


def _compact_size(size: dict) -> dict:
    return {
        "slug": size.get("slug"),
        "memory": size.get("memory"),
        "vcpus": size.get("vcpus"),
        "disk": size.get("disk"),
        "price_monthly": size.get("price_monthly"),
        "regions": size.get("regions"),
        "available": size.get("available"),
    }


def _compact_image(image: dict) -> dict:
    return {
        "id": image.get("id"),
        "slug": image.get("slug"),
        "name": image.get("name"),
        "distribution": image.get("distribution"),
        "type": image.get("type"),
        "regions": image.get("regions"),
    }


def register(mcp: FastMCP, client_factory: ClientFactory) -> None:
    @mcp.tool(
        meta={"category": "reference_data", "tags": ["digitalocean-droplets", "reference_data", "backups"]},
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True),
    )
    async def digitalocean_list_supported_backup_policies() -> str:
        """Compare available Droplet backup plans, retention days and supported backup windows."""
        client = client_factory()
        if client is None:
            return not_configured("No DigitalOcean credential available for this request")
        async with client:
            try:
                response = await client.request(
                    "GET", "/droplets/backups/supported_policies",
                    tool_name="digitalocean_list_supported_backup_policies",
                )
            except UpstreamApiError as exc:
                return handle_upstream_error(exc)
        rows = response.get("supported_policies") if isinstance(response, dict) else None
        invalid = error_envelope("upstream_error", "Invalid backup plan response", False)
        if not isinstance(rows, list):
            return invalid
        plans = []
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("name"), str) or not row["name"].strip():
                return invalid
            plan = {"name": row["name"]}
            for key in ("window_length_hours", "retention_period_days"):
                if key in row:
                    if type(row[key]) is not int or row[key] < 0:
                        return invalid
                    plan[key] = row[key]
            for key, kind in (("possible_window_starts", int), ("possible_days", str)):
                if key in row:
                    if not isinstance(row[key], list) or any(type(x) is not kind for x in row[key]):
                        return invalid
                    plan[key] = row[key]
            plans.append(plan)
        return json.dumps({"supported_policies": plans}, separators=(",", ":"))

    @mcp.tool(meta={"category": "reference_data", "tags": ["digitalocean-droplets", "reference_data"]},
        description="List DigitalOcean regions and their slugs, for use in digitalocean_create_droplet.",
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False),
    )
    async def digitalocean_list_regions(limit: int | None = None) -> str:
        """Args: limit (optional, default 50, max 200)."""

        client = client_factory()
        if client is None:
            return not_configured("No DigitalOcean credential available for this request")

        per_page = resolve_limit(limit)
        async with client:
            try:
                response = await client.request(
                    "GET", "/regions", params={"per_page": per_page}, tool_name="digitalocean_list_regions"
                )
            except UpstreamApiError as exc:
                return handle_upstream_error(exc)

        raw_regions = response.get("regions", [])
        return json.dumps(
            {
                "regions": [_compact_region(r) for r in raw_regions],
                "has_more": has_more(response, len(raw_regions), per_page),
            },
            separators=(",", ":"),
            ensure_ascii=False,
        )

    @mcp.tool(meta={"category": "reference_data", "tags": ["digitalocean-droplets", "reference_data"]},
        description="List DigitalOcean Droplet sizes and their slugs, for use in digitalocean_create_droplet.",
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False),
    )
    async def digitalocean_list_sizes(limit: int | None = None) -> str:
        """Args: limit (optional, default 50, max 200)."""

        client = client_factory()
        if client is None:
            return not_configured("No DigitalOcean credential available for this request")

        per_page = resolve_limit(limit)
        async with client:
            try:
                response = await client.request(
                    "GET", "/sizes", params={"per_page": per_page}, tool_name="digitalocean_list_sizes"
                )
            except UpstreamApiError as exc:
                return handle_upstream_error(exc)

        raw_sizes = response.get("sizes", [])
        return json.dumps(
            {
                "sizes": [_compact_size(s) for s in raw_sizes],
                "has_more": has_more(response, len(raw_sizes), per_page),
            },
            separators=(",", ":"),
            ensure_ascii=False,
        )

    @mcp.tool(meta={"category": "reference_data", "tags": ["digitalocean-droplets", "reference_data"]},
        description="List DigitalOcean images and their slugs/ids, for use in digitalocean_create_droplet.",
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False),
    )
    async def digitalocean_list_images(type: str | None = None, limit: int | None = None) -> str:
        """Args: type (optional, one of distribution/application/private; omit for all).
        limit (optional, default 50, max 200)."""

        if type is not None and type not in SUPPORTED_IMAGE_TYPES:
            return invalid_argument(f"Unsupported type '{type}'. Supported: {', '.join(SUPPORTED_IMAGE_TYPES)}")

        client = client_factory()
        if client is None:
            return not_configured("No DigitalOcean credential available for this request")

        per_page = resolve_limit(limit)
        params: dict = {"per_page": per_page}
        if type:
            params["type"] = type

        async with client:
            try:
                response = await client.request(
                    "GET", "/images", params=params, tool_name="digitalocean_list_images"
                )
            except UpstreamApiError as exc:
                return handle_upstream_error(exc)

        raw_images = response.get("images", [])
        return json.dumps(
            {
                "images": [_compact_image(i) for i in raw_images],
                "has_more": has_more(response, len(raw_images), per_page),
            },
            separators=(",", ":"),
            ensure_ascii=False,
        )

    @mcp.tool(
        description="Get one image by numeric ID using the same fields as the list.",
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True),
        meta={"category": "reference_data", "tags": ["digitalocean", "reference_data"]},
    )
    async def digitalocean_get_image(image_id: int) -> str:
        if image_id <= 0:
            return invalid_argument("Provide positive IDs.")
        client = client_factory()
        if client is None:
            return not_configured("No DigitalOcean credential available for this request")
        async with client:
            try:
                response = await client.request("GET", f"/images/{image_id}", tool_name="digitalocean_get_image")
            except UpstreamApiError as exc:
                return handle_upstream_error(exc)
        record = response.get("image") if isinstance(response, dict) else None
        if not isinstance(record, dict) or type(record.get("id")) is not int or record["id"] != image_id:
            return invalid_argument("Unexpected resource")
        return json.dumps(_compact_image(response["image"]), separators=(",", ":"), ensure_ascii=False)
