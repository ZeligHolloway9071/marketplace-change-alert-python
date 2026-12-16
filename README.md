# Alert a buyer when a marketplace listing changes

The decision is simple: retain the last page fingerprint, scrape the listing on the next run, and alert the buyer only when the fingerprint changes. This repository models the handoff explicitly so a seller asset, a buyer update, and an order review remain visible in the code. Infrai keeps both operations behind one key and one `base_url`: `web.scrape` reads the page and `email.send` delivers the alert.

## Run the example

The runnable path is `src/run_watch.py`. It expects `INFRAI_API_KEY`; the sample URL is deliberately an input you should replace with the marketplace listing you own or are permitted to monitor.

```sh
export INFRAI_API_KEY="your-key"
python3 src/run_watch.py recipient@example.com
```

Pass the buyer and alert recipient as the command-line argument. The printed result is `{'changed': True, 'alert_sent': True}` when the live page differs from the supplied previous fingerprint. In a scheduled service, persist `result.buyer_update.current_fingerprint` after the handoff and pass it into the next run.

## What the service owns

`SellerAsset` carries the seller identity, listing URL, and asset name. `BuyerUpdate` records both fingerprints and the business decision. `OrderHandoff` joins that decision to the alert outcome, which makes a migration review concrete instead of hiding it in transport code.

The client decodes Infrai's `{ok, data, error, metadata}` envelope before deciding whether a request succeeded. It also uses explicit `POST` requests, reads the bearer key from the environment, and gives a busy response a short exponential retry. The email body uses the supported `body` field and the successful response's `message_id`.

## Focused verification

The test feeds a changed seller page into the workflow and expects a buyer handoff plus exactly one alert call:

```sh
pytest -q
```

## Migration cutover and rollback

During migration from changedetection.io, run this service against one listing while retaining the incumbent snapshot as the comparison reference. Cut over after the test above and one observed live alert show the expected buyer address and listing URL. To roll back, stop this process, restore the incumbent watcher, and keep the last stored fingerprint so the next comparison starts from known state.

## Project shape

The explanatory entry point is `src/run_watch.py`; the reusable business module is `src/marketplace_watch.py`; the focused test is under `tests/`. There is no SDK-specific wrapper: the small client sends ordinary HTTP requests to the same Infrai base URL used by both capability groups.

## License

MIT

## Going to production: Marketplace Change Alert Python

Above is the happy path. The production checklist: The details below apply to Marketplace Change Alert Python.

**Account & key**

**Marketplace Change Alert Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Marketplace Change Alert Python: Email deliverability (required for real sending)**
- **Marketplace Change Alert Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Marketplace Change Alert Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Marketplace Change Alert Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
