"""Marketplace page monitoring with a concrete buyer handoff decision."""

from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass
from typing import Any

import requests


class InfraiError(RuntimeError):
    """An application-level rejection returned in Infrai's response envelope."""


@dataclass(frozen=True)
class SellerAsset:
    seller: str
    listing_url: str
    asset_name: str


@dataclass(frozen=True)
class BuyerUpdate:
    buyer: str
    previous_fingerprint: str
    current_fingerprint: str
    changed: bool


@dataclass(frozen=True)
class OrderHandoff:
    seller_asset: SellerAsset
    buyer_update: BuyerUpdate
    alert_sent: bool


class InfraiClient:
    def __init__(self, key: str, base_url="https://api.infrai.cc/v1") -> None:
        self.key = key
        self.base_url = base_url
        self.session = requests.Session()

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        for attempt in range(3):
            response = self.session.request("POST", f"{self.base_url}{path}", json=payload, headers=headers, timeout=30)
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if response.status_code == 429 and attempt < 2:
                    retry_after = response.headers.get("Retry-After")
                    time.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")))
            if response.status_code >= 500 and attempt < 2:
                time.sleep(2**attempt)
                continue
            return envelope["data"]
        raise InfraiError("REQUEST_REJECTED")

    def scrape(self, url: str) -> str:
        data = self._post("/web/scrape", {"url": url, "format": "text"})
        return str(data.get("content", data.get("text", "")))

    def send_alert(self, recipient: str, subject: str, body: str) -> str:
        data = self._post("/email/send", {"to": recipient, "subject": subject, "body": body})
        return str(data["message_id"])


def fingerprint(page: str) -> str:
    return hashlib.sha256(page.encode("utf-8")).hexdigest()


def watch_once(
    client: InfraiClient,
    asset: SellerAsset,
    buyer: str,
    previous_fingerprint: str,
    alert_recipient: str,
) -> OrderHandoff:
    current = fingerprint(client.scrape(asset.listing_url))
    update = BuyerUpdate(buyer, previous_fingerprint, current, current != previous_fingerprint)
    message_id = ""
    if update.changed:
        message_id = client.send_alert(
            alert_recipient,
            f"Marketplace update: {asset.asset_name}",
            f"Buyer {buyer} should review {asset.listing_url}. New page fingerprint: {current}",
        )
    return OrderHandoff(asset, update, bool(message_id))


def client_from_environment() -> InfraiClient:
    key = os.environ["INFRAI_API_KEY"]
    return InfraiClient(key)
