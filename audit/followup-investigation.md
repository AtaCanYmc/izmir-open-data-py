# Follow-up investigation of the three unresolved datasets

Completed 2026-12-21 00:17:21 UTC. Catalog basis: 249 datasets / 632 resources from the original audited retrieval. Fresh SDK package_show calls confirmed each target package still has exactly one resource. All three exact resource_show results have datastore_active=false; all three datastore_search calls returned HTTP 404. Related CKAN resources were queried by UUID and their schemas and counts recorded.

| Dataset | Revised primary classification | Result |
|---|---|---|
| Askıdan Alınan Fatura Listesi | Accessible through generic CSV/resource download only | Official replacement API returned HTTP 200 twice; generic configured JSON get returned one sample record and 22,483 total rows. Published CKAN URL still returns 404; exact Datastore resource also returns 404. |
| Otopark Doluluk ve Lokasyon Bilgileri | Dedicated SDK method | Trailing-slash variant returned HTTP 200 after 40.47 s: four JSON records with occupancy, openingHours, lat/lng and other published fields. No-slash route previously timed out repeatedly. Dedicated izum.get_otoparklar subsequently returned four records using a 120-second configured timeout (96.77 s elapsed); all four validated against OtoparkBilgisi. Generic client.get with slash later returned HTTP 500 after 60.22 s, demonstrating intermittent upstream behavior. Exact CKAN Datastore UUID returned 404. Response coverage is the four returned live records, not a guarantee of all city parking inventory. |
| Yıllık/Aylık Mahalle Bazlı Su Tüketim Listesi | Ambiguous / requires manual verification | Correct documented year/month and OData requests timed out for multiple periods (including official sample); archive-overlapping 2024/09 returned HTTP 502 after 120.31 s. Missing-month control returned documented HTTP 400. Exact CKAN Datastore UUID returned 404. Related archive confirmed 1,143,347 rows, January 2014–September 2024, average consumption field versus API total consumption; September 2024 filter returned 3,107 rows; newer or equivalent exact API payload remains unverified. |

## Askıdan Alınan Fatura Listesi — resolved

The catalog still advertises `/AcikVeriIzsu/askidan-alinan-fatura-listesi`, which returned HTTP 404 again. The publisher's current [İZSU OpenAPI specification](https://acikveriwapi.izmir.bel.tr/openapi/izsu.json) documents `/AcikVeriIzsu/askida-fatura-listesi` under Askıda Fatura and explicitly associates the operation with both the paid-bill list and the earlier billing report. This establishes dataset identity independently of the route name.

The replacement GET returned HTTP 200 with a nonempty OData array and fields `faturaAdet`, `ilce`, `mahalle`, `tutar`, `kapanmaTarihi`. Native SDK JSON retrieval independently returned one sample and `@odata.count=22483`. The earlier related [Askıda Fatura Rakamları ve Başvurular package](https://acikveri.bizizmir.com/api/3/action/package_show?id=57227193-7b02-44d9-a879-e4b8f594b8d3) contains a separate active [CSV Datastore resource](https://acikveri.bizizmir.com/api/3/action/resource_show?id=6db088a9-0feb-47cd-b711-f68675a83804) with 22,479 aggregate records and corresponding fields. The official route has no required path parameters; optional OData filters and pagination are supported.

Verified Python call:

```python
async with IzmirClient(base_url="https://acikveriwapi.izmir.bel.tr/") as client:
    data = await client.get("AcikVeriIzsu/askida-fatura-listesi?$top=1&$count=true")
```

The route is accessible through existing generic JSON and raw HTTP interfaces ([client.py](../src/izmir_open_data/core/client.py#L332)).

## Otopark Doluluk ve Lokasyon Bilgileri — resolved

The published [CKAN resource](https://acikveri.bizizmir.com/dataset/otopark-doluluk-ve-lokasyon-bilgileri/resource/273e5c89-9eca-4ba2-a267-c722e309b18d) points to `https://openapi.izmir.bel.tr/api/ibb/izum/otoparklar`; repeated requests including a 105-second timeout failed. Adding the trailing slash retrieved HTTP 200 after 40.47 seconds and returned four JSON records containing `openingHours`, `occupancy`, `lat`, `lng`, `name`, `ufid`, `status`, and other parking fields. This is the same municipal service route with a URL variant, and the fields match the intended dataset.

```python
async with IzmirClient(timeout=120) as client:
    response = await client.fetch_raw(
        "https://openapi.izmir.bel.tr/api/ibb/izum/otoparklar/"
    )
    response.raise_for_status()
    data = response.json()
```

Generic `client.get("ibb/izum/otoparklar/", timeout=120)` constructs the same URL. The dedicated methods [izum.get_otoparklar](../src/izmir_open_data/endpoints/izum.py#L81) and [otopark.get_list](../src/izmir_open_data/endpoints/otopark.py#L100) use the no-slash path. Trailing-slash variant returned HTTP 200 after 40.47 s: four JSON records with occupancy, openingHours, lat/lng and other published fields. No-slash route previously timed out repeatedly. Dedicated izum.get_otoparklar subsequently returned four records using a 120-second configured timeout (96.77 s elapsed); all four validated against OtoparkBilgisi. Generic client.get with slash later returned HTTP 500 after 60.22 s, demonstrating intermittent upstream behavior. Exact CKAN Datastore UUID returned 404. Response coverage is the four returned live records, not a guarantee of all city parking inventory.

Independently, the official [Bizİzmir parking page](https://www.bizizmir.com/tr/Otoparklar/Index) returned four HTML cards containing names, coordinates, occupancy, free spaces and capacity; its displayed update was 03:04 local time. Opening hours were absent from these cards. The [static parking inventory package](https://acikveri.bizizmir.com/api/3/action/package_show?id=bbd99177-529e-401a-85b1-9d369dae0148) has four working Datastore resources with 48, 23, 11 and 17 rows respectively; they include hours, capacity and coordinates, but have no live occupancy column. Neither partial source establishes full matching inventory independently. The municipal JSON response is the decisive result. The guessed /api/izum/otoparklar and /IzBel/OtoparklariGetir alternatives returned 404. HTTP variant timed out; the public IZUM homepage had a certificate chain verification failure. TLS verification was kept enabled.

## Yıllık/Aylık Mahalle Bazlı Su Tüketim Listesi — current API still unverified

The [publisher's OpenAPI specification](https://acikveriwapi.izmir.bel.tr/openapi/izsu.json) confirms the exact API URL and required path parameters: four-digit year plus month 1–12; both zero-padded and unpadded forms are allowed. It describes monthly per-district/neighborhood totals by subscriber group, subscription type and subscriber type, with read-subscriber counts and total consumption in m³. An omitted-month control returned HTTP 400 with the expected explanation. Valid requests were made with a documented March 2026 query, 2023/06 and 2025/1 ($top=1), plus September 2024 to overlap the historical archive. Prior audit also tested 2025/01 and 2026/01.

The service documents OData processing against the full cached dataset. Querying one row does not necessarily avoid the upstream data fetch, so the successful parameter validation is distinct from obtaining a data response. Correct documented year/month and OData requests timed out for multiple periods (including official sample); archive-overlapping 2024/09 returned HTTP 502 after 120.31 s. Missing-month control returned documented HTTP 400. Exact CKAN Datastore UUID returned 404. Related archive confirmed 1,143,347 rows, January 2014–September 2024, average consumption field versus API total consumption; September 2024 filter returned 3,107 rows; newer or equivalent exact API payload remains unverified.

Verified historical fallback:

```python
async with IzmirClient() as client:
    data = await client.ckan.search_datastore(
        "7a7485e5-2f04-4daf-9cc0-75ef1c24bc23",
        filters={"YIL": 2024, "AY": 9},
        limit=1,
    )
```

The verified September 2024 filter reported 3,107 matching historical records. The related [archive package](https://acikveri.bizizmir.com/api/3/action/package_show?id=98fe31a5-3d2f-46b5-b548-0102a4648e6a) represents 1,143,347 historical records; ascending and descending year/month queries confirmed the range January 2014 to September 2024. Its schema includes `YIL`, `AY`, `ILCE`, `MAHALLE`, `ABONELIK_GRUBU`, `ABONELIK_TURU`, `ABONE_TIPI`, `ABONE_ADEDI`, `ORTALAMA_TUKETIM`. The latter is labelled average consumption, whereas the API documents total consumption. No assertion of exact semantic equivalence or current-period coverage is warranted. The archived data are genuinely queryable using the existing SDK ([ckan.py](../src/izmir_open_data/endpoints/ckan.py#L55)).

## Live evidence

Each request, timestamp, result, response status, timeout, row count or schema (where available), and tested alternative is in [followup-probes.jsonl](followup-probes.jsonl). The extracted official parameter schema is in [followup-openapi-evidence.json](followup-openapi-evidence.json); the parking webpage data summary is in [followup-parking-page-evidence.json](followup-parking-page-evidence.json). Original probe logs and catalog snapshot are preserved. No application code changed.
