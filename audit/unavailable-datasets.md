# Datasets with no verified current data access

Follow-up completed 2026-12-21 00:17:21 UTC. Scope: 249 datasets. Every package retains CKAN metadata access.

## Definitive current payload gaps (0)

No dataset remains in the definitive unsupported category. The remaining water-consumption dataset is unavailable for the tested valid API calls, with only a related historical archive confirmed. Askıdan Alınan Fatura Listesi works at the publisher-documented replacement endpoint. Otopark Doluluk ve Lokasyon Bilgileri returned the required JSON payload on the trailing-slash route. The SDK exposes generic interfaces for all three published resources.

## Ambiguous / requires manual verification (1)

- **Yıllık/Aylık Mahalle Bazlı Su Tüketim Listesi** (package `93ec37c1-42c8-4774-84a3-fd2c5505f2b0`, resource `d369283b-072a-4515-b415-e2a681295911`). Correct documented year/month and OData requests timed out for multiple periods (including official sample); archive-overlapping 2024/09 returned HTTP 502 after 120.31 s. Missing-month control returned documented HTTP 400. Exact CKAN Datastore UUID returned 404. Related archive confirmed 1,143,347 rows, January 2014–September 2024, average consumption field versus API total consumption; September 2024 filter returned 3,107 rows; newer or equivalent exact API payload remains unverified. [Package metadata](https://acikveri.bizizmir.com/api/3/action/package_show?id=93ec37c1-42c8-4774-84a3-fd2c5505f2b0).

The historical archive for the remaining water-consumption dataset is confirmed accessible through CKAN; full equivalence to the current API is not verified. See [follow-up investigation](followup-investigation.md), [request evidence](followup-probes.jsonl), and [complete coverage](coverage.md).
