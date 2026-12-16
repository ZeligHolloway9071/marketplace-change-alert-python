import argparse

from marketplace_watch import SellerAsset, client_from_environment, watch_once


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("recipient", help="email address for the buyer and alert recipient")
    args = parser.parse_args()

    client = client_from_environment()
    asset = SellerAsset("field-guide-books", "https://example.com/marketplace/listing", "used field guide")
    result = watch_once(client, asset, args.recipient, "previous-snapshot-fingerprint", args.recipient)
    print({"changed": result.buyer_update.changed, "alert_sent": result.alert_sent})


if __name__ == "__main__":
    main()
