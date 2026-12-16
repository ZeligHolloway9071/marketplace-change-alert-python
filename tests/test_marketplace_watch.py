import sys
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from marketplace_watch import InfraiClient, SellerAsset, watch_once


def test_changed_page_creates_buyer_handoff_and_alert() -> None:
    client = Mock(spec=InfraiClient)
    client.scrape.return_value = "seller revised delivery date"
    client.send_alert.return_value = "message-123"
    asset = SellerAsset("seller-7", "https://example.test/item", "camera lens")

    result = watch_once(client, asset, "buyer-4", "old-fingerprint", "buyer@example.com")

    assert result.buyer_update.changed
    assert result.alert_sent
    client.send_alert.assert_called_once()
