# İzmir Open Data CKAN coverage audit

- Live catalog retrieval: 2026-12-21 00:02:09–00:02:43 UTC. Subsequent SDK probes completed by 2026-12-21T00:08:58Z.
- Repository revision: `7fb0cb0d0fa47ee0f602deb80ef26171da8e6df8` (package 0.4.1).
- Public catalog: **262 distinct CKAN package slugs and UUIDs**. Of these, **249 are datasets**, and **13 are showcases**.
- Resource total: **632** across the 249 datasets, of which **399** are marked Datastore-active across **185** datasets. Formats, case-normalized as published: CSV 263, XLSX 158, API 136, PDF 54, GEOJSON 5, HTML 5, ZIP 5, XLS 4, JSON 2.
- Reconciliation: [package_list](https://acikveri.bizizmir.com/api/3/action/package_list) returned 262; [search page 1](https://acikveri.bizizmir.com/api/3/action/package_search?rows=100&start=0&sort=name%20asc) reported 249 dataset results; [page 2](https://acikveri.bizizmir.com/api/3/action/package_search?rows=100&start=100&sort=name%20asc) returned 100; [page 3](https://acikveri.bizizmir.com/api/3/action/package_search?rows=100&start=200&sort=name%20asc) returned 49. The first page returned 100. Individual package_show calls supplied the 13 remaining showcase packages. Exact slug and UUID uniqueness validated; no missing or extra entries.
- Actual SDK `IzmirClient().ckan.list_packages()` independently returned the identical 262 slugs.
- Local non-live test suite: **189 passed**. SDK live probes cover every dataset with one successful Datastore query per active dataset, one or more dedicated calls for datasets without active Datastore, and representative raw HTTP requests for the remainder.

## Results for the 249 datasets

Follow-up verification completed 2026-12-21 00:17:21 UTC. See [targeted investigation](followup-investigation.md) for the three revised findings.

| Classification | Count |
|---|---:|
| Dedicated SDK method | 69 |
| Supported through generic CKAN client | 148 |
| Accessible through generic CSV/resource download only | 31 |
| Not currently supported | 0 |
| Ambiguous / requires manual verification | 1 |
| Total | 249 |

Each dataset carries one primary result, with all available alternatives recorded in the CSV. Showcase packages are present in both reports and have CKAN metadata coverage, but their external applications/articles have zero CKAN dataset resources.

## Scope and source verification

A dataset is available through a supported interface when the source provides a usable way to retrieve at least one published resource or dataset payload. The classification gives priority to a dedicated method with an implemented resource URL or UUID match, then active CKAN Datastore, then generic file/API access. A repeated 404 for a sole published resource is a current upstream availability gap. Timeout or unsuccessful parameterized samples without a verified alternative are ambiguous. Catalog metadata is demonstrated for every package, independently of resource availability. An active Datastore flag applies to the individual resource; the successful representative query is recorded by UUID, and does not establish that every resource or historical version responds.

The inspection covered all endpoint implementations and namespace initialization in [core/client.py](../src/izmir_open_data/core/client.py#L189), the package export surface in [__init__.py](../src/izmir_open_data/__init__.py), the API contract and its parity tests ([contract](../specs/api-contract.v1.json), [test_contract.py](../tests/test_contract.py)), CLI, MCP, streaming, security, monitoring, testing fixtures, and configuration ([pyproject.toml](../pyproject.toml)). The site and documentation were checked for registry context; source request paths and resource constants supplied the matching evidence. Endpoint classes are initialized directly by the client; MCP discovers those namespaces at runtime. CLI's generic get prefixes ibb/; CLI search/inspect/datastore use CKAN. MCP exposes catalog and Datastore tools and allows endpoint coroutine calls, with restrictions on direct fetch_raw/get_csv/get_ckan. SDK coverage therefore applies to Python callers; it does not assume every route is exposed identically by CLI/MCP.

### Implemented generic interfaces

- `client.ckan.get_package(UUID)` calls `package_show`, and `list_packages` / `search_packages` call the CKAN catalog endpoints. [ckan.py](../src/izmir_open_data/endpoints/ckan.py#L14), [client.py](../src/izmir_open_data/core/client.py#L381).
- `client.ckan.search_datastore(resource_id, limit=1)`, `dump_datastore(resource_id)`, `query(resource_id).execute()`, and `paginate_datastore` support active resources. [ckan.py](../src/izmir_open_data/endpoints/ckan.py#L55), [ckan_query_builder.py](../src/izmir_open_data/endpoints/ckan_query_builder.py#L86), [stream.py](../src/izmir_open_data/core/stream.py#L122).
- `client.get_csv(url, delimiter=...)` and `stream_csv_rows` parse CSV. Default delimiter is semicolon, callers can specify comma or another delimiter. Allowed hosts default to openapi.izmir.bel.tr, acikveri.bizizmir.com, openfiles.izmir.bel.tr, www.eshot.gov.tr; public external hosts can be explicitly allowed. [client.py](../src/izmir_open_data/core/client.py#L520), [security.py](../src/izmir_open_data/core/security.py#L16), [stream.py](../src/izmir_open_data/core/stream.py#L179).
- `client.fetch_raw(url)` returns an httpx.Response including binary content for PDF, XLSX, ZIP, GeoJSON, HTML and arbitrary published HTTP API responses. This is a public Python method with redirect validation and DNS safeguards; initial host need not be in the CSV allowlist. Call `response.raise_for_status()` and use `response.content` or `response.json()`. API templates require concrete parameters. `client.get(relative_path)` supports JSON APIs on the configured base URL. [client.py](../src/izmir_open_data/core/client.py#L243), [client.py](../src/izmir_open_data/core/client.py#L332), [security.py](../src/izmir_open_data/core/security.py#L179). A downloaded binary does not imply native XLSX/PDF/ZIP parsing.
- Tests of generic routes and security behavior include [test_ckan.py](../tests/test_ckan.py), [test_csv_and_transit.py](../tests/test_csv_and_transit.py), [test_new_endpoints.py](../tests/test_new_endpoints.py), [test_security.py](../tests/test_security.py), [test_stream_csv.py](../tests/test_stream_csv.py), [test_cli.py](../tests/test_cli.py), [test_mcp.py](../tests/test_mcp.py).

### Matching procedure and caveats

Titles and slugs were case-folded with Turkish dotless ı converted to i, combining accents removed, and punctuation discarded. Name and docstring matches generated candidates only. Actual request URL paths (with placeholders normalized and case normalized for matching), package and resource UUIDs, CSV URL literals and dictionary lookups were matched against current resource metadata. The output identifies each source file and line. Matching a resource UUID despite a changed filename is reported as an identity match; HTTP availability may differ. The probe logs distinguish GET data responses, HEAD accessibility, Datastore sample queries, and dedicated method success. Used representative probes rather than downloading every resource. HTTP GET success establishes a successful response; application-level completeness and records for all parameters were not tested.

The live ESHOT APIs have moved to acikveriwapi.izmir.bel.tr for several datasets. The previously implemented openfiles CSV paths are recorded as related candidates. Similar legacy İZSU paths and the deprecated İZBAN timetable method lack exact current route matches. The CKAN Datastore and raw fallbacks preserve coverage where available. Fare API `izban.get_tarife(1, 2, 0, "false")` returned successfully, although the SDK annotates the last parameter as int and tested integer values returned HTTP 400. The current API expects boolean text for that segment. See probe logs.

### Evidence files

- [coverage.csv](coverage.csv) contains every package, normalized title, ID, primary classification, matched methods, source evidence, generic routes, related candidates, all resource IDs, formats, URLs and probe results.
- [resources.csv](resources.csv) contains one row per resource, including IDs, URL, format, Datastore flag and source-matched methods.
- [ckan-catalog.json](ckan-catalog.json) contains complete live package metadata; [ckan-package-list.json](ckan-package-list.json) is the original list response.
- [Datastore probes](datastore-live-probes.jsonl), [dedicated probes](dedicated-live-probes.jsonl), [raw probes](raw-live-probes.jsonl) contain direct SDK runtime observations, including failures and successful retries.
- [Unavailable datasets](unavailable-datasets.md) lists the updated current gaps and ambiguous cases. [Targeted follow-up](followup-investigation.md) records alternate URLs, exact CKAN resource tests, and documented parameter validation.

## Complete package-by-package audit

### 1. 2014-2021 Yılları Arası Meyve - Sebze Hal Fiyatları İnceleme Raporu

- CKAN package: [2014-2021-yillari-arasi-meyve-sebze-hal-fiyatlari-inceleme-raporu](https://acikveri.bizizmir.com/api/3/action/package_show?id=b4d0f955-5b0c-4c6d-94cb-aa4a8abd0b00) — `b4d0f955-5b0c-4c6d-94cb-aa4a8abd0b00`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('b4d0f955-5b0c-4c6d-94cb-aa4a8abd0b00'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://youtu.be/ZkHt1HEoRws

### 2. Açık Yönetişim Verisi (Open Government Data) Uygulamaları ve İzmir’de Yerel Fiyatlar

- CKAN package: [acik-yonetisim-verisi-open-government-data-uygulamalari-ve-izmir-de-yerel-fiyatlar](https://acikveri.bizizmir.com/api/3/action/package_show?id=e68fed7b-75ea-4da4-81a2-6d74313d98b5) — `e68fed7b-75ea-4da4-81a2-6d74313d98b5`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e68fed7b-75ea-4da4-81a2-6d74313d98b5'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://firatgundem.github.io/izmir_prices/

### 3. Afet ve Acil Durum Toplanma Alanları

- CKAN package: [afet-ve-acil-durum-toplanma-alanlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=9f3aac1a-ac71-40e7-ad4b-1566f6d2fb72) — `9f3aac1a-ac71-40e7-ad4b-1566f6d2fb72`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: afetler.get_acil_durum_toplanma_alanlari
- Generic interfaces: ckan.get_package('9f3aac1a-ac71-40e7-ad4b-1566f6d2fb72'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: afetler.get_acil_durum_toplanma_alanlari (src/izmir_open_data/endpoints/afetler.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/afetaciltoplanmaalani) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/afet-ve-acil-durum-toplanma-alanlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a6352e08-450d-4225-8a6a-33199d0c74ca` | Afet ve Acil Durum Toplanma Alanları Listesi | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/afetaciltoplanmaalani) | fetch_raw (HTTP response bytes); afetler.get_acil_durum_toplanma_alanlari (src/izmir_open_data/endpoints/afetler.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/afetaciltoplanmaalani) |
| `e626876b-f121-4101-90c2-b6db03b13d6b` | Afet ve Acil Durum Toplanma Alanları Listesi | CSV | True | [URL](https://openfiles.izmir.bel.tr/100104/docs/izbb-afet-ve-acil-durum-toplanma-alanlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `d03ecaae-40b5-41db-9e47-cbd0ac0e1237` | Afet ve Acil Durum Toplanma Alanları Listesi | XLSX | True | [URL](https://openfiles.izmir.bel.tr/100104/docs/izbb-afet-ve-acil-durum-toplanma-alanlari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `87d2161e-0e62-422a-8bac-99551c75842f` | Acil Durum Kitapçığı | PDF | False | [URL](https://www.bizizmir.com/assets/ACIL_DURUM_KITAPCIK.pdf) | fetch_raw (HTTP response bytes) |

### 4. Eğitim Hizmetleri

- CKAN package: [afete-hazirlik-egitim-hizmetleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=434a0026-b78e-4068-b4ec-c6aa2a875351) — `434a0026-b78e-4068-b4ec-c6aa2a875351`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('434a0026-b78e-4068-b4ec-c6aa2a875351'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `6e10ef7e-ad2f-4545-b5dd-7b6d604bc54d` | Afet Farkındalık Eğitimleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/434a0026-b78e-4068-b4ec-c6aa2a875351/resource/6e10ef7e-ad2f-4545-b5dd-7b6d604bc54d/download/2025-afete-hazrlk-ube-mudurluu-afet-ve-acil-durum-eitim-saylar.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `dbb90e79-1387-479a-9974-baa5bacc412c` | Afet ve Acil Durum Tatbikat Sayıları | XLSX | False | [URL](https://acikveri.bizizmir.com/dataset/434a0026-b78e-4068-b4ec-c6aa2a875351/resource/dbb90e79-1387-479a-9974-baa5bacc412c/download/2025-afete-hazrlk-ube-mudurluu-kurumici-afet-ve-acil-durum-tatbikat-katlm-saylar.xlsx) | fetch_raw (HTTP response bytes) |

### 5. 1.Sınıf Gayri Müessese Kapsamındaki İşletme Sayısı İle Akaryakıt Ve/Veya Otogaz Satış İstasyonu Sayısı

- CKAN package: [akaryakit-ve-veya-otogaz-satis-istasyonu-sayisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=93015a8c-dcd2-49af-aeba-e5a0e35389d5) — `93015a8c-dcd2-49af-aeba-e5a0e35389d5`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('93015a8c-dcd2-49af-aeba-e5a0e35389d5'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/akaryakit-ve-veya-otogaz-satis-istasyonu-sayisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `950314d2-50b8-463b-8ded-d27e0319ed09` | 1.Sınıf Gayri Müessese Kapsamındaki  İşletme Sayısı İle Akaryakıt Ve/Veya Otogaz Satış İstasyonu Sayısı. | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/93015a8c-dcd2-49af-aeba-e5a0e35389d5/resource/950314d2-50b8-463b-8ded-d27e0319ed09/download/1.sinifgsmveakaryakitistasyonsayisi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `c2720938-7c73-4bc7-b47e-26e4bb375c4d` | 1.Sınıf Gayri Müessese Kapsamındaki  İşletme Sayısı İle Akaryakıt Ve/Veya Otogaz Satış İstasyonu Sayısı. | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/93015a8c-dcd2-49af-aeba-e5a0e35389d5/resource/c2720938-7c73-4bc7-b47e-26e4bb375c4d/download/1.sinifgsmveakaryakitistasyonsayisi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 6. Akıllı Tuvaletler

- CKAN package: [akilli-tuvaletler](https://acikveri.bizizmir.com/api/3/action/package_show?id=8e661626-5fcf-4759-9840-fb9ddb18256e) — `8e661626-5fcf-4759-9840-fb9ddb18256e`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tuvalet.dump_akilli_tuvaletler; tuvalet.get_akilli_tuvaletler
- Generic interfaces: ckan.get_package('8e661626-5fcf-4759-9840-fb9ddb18256e'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: tuvalet.get_akilli_tuvaletler (src/izmir_open_data/endpoints/tuvalet.py:14; matching active CKAN resource UUID) | tuvalet.dump_akilli_tuvaletler (src/izmir_open_data/endpoints/tuvalet.py:58; matching active CKAN resource UUID) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/akilli-tuvaletler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d87de3c1-9bc0-4a8c-842a-90cd2a30d03a` | Akıllı Tuvaletler | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/8e661626-5fcf-4759-9840-fb9ddb18256e/resource/d87de3c1-9bc0-4a8c-842a-90cd2a30d03a/download/grandplaza-tuvaletler.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); tuvalet.get_akilli_tuvaletler (src/izmir_open_data/endpoints/tuvalet.py:14; matching active CKAN resource UUID); tuvalet.dump_akilli_tuvaletler (src/izmir_open_data/endpoints/tuvalet.py:58; matching active CKAN resource UUID) |

### 7. Ana Arterler Günlük Hız ve Süre Verileri

- CKAN package: [ana-arterler-gunluk-hiz-ve-sure-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=d1d8be3e-d83c-4f79-9fd1-46652a5b418c) — `d1d8be3e-d83c-4f79-9fd1-46652a5b418c`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izum.dump_ana_arter_hiz_ve_sure; izum.get_ana_arter_hiz_ve_sure
- Generic interfaces: ckan.get_package('d1d8be3e-d83c-4f79-9fd1-46652a5b418c'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: izum.get_ana_arter_hiz_ve_sure (src/izmir_open_data/endpoints/izum.py:15; matching active CKAN resource UUID) | izum.dump_ana_arter_hiz_ve_sure (src/izmir_open_data/endpoints/izum.py:91; matching active CKAN resource UUID) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: http://acikveri.bizizmir.com/dataset/ana-arterler-gunluk-hiz-ve-sure-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a3bd880f-dfc6-4f65-bbfd-5fcc998268c3` | Ana Arterler Hız ve Süre Verileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/d1d8be3e-d83c-4f79-9fd1-46652a5b418c/resource/a3bd880f-dfc6-4f65-bbfd-5fcc998268c3/download/izbb-hiz-sure-verileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes); izum.get_ana_arter_hiz_ve_sure (src/izmir_open_data/endpoints/izum.py:15; matching active CKAN resource UUID); izum.dump_ana_arter_hiz_ve_sure (src/izmir_open_data/endpoints/izum.py:91; matching active CKAN resource UUID) |

### 8. Antik Kent Konum Verisi

- CKAN package: [antik-kent-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=84b767f1-0706-4955-bf5c-aee1f5632bbd) — `84b767f1-0706-4955-bf5c-aee1f5632bbd`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tarihi.get_antik_kentler_list
- Generic interfaces: ckan.get_package('84b767f1-0706-4955-bf5c-aee1f5632bbd'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: tarihi.get_antik_kentler_list success
- Evidence: tarihi.get_antik_kentler_list (src/izmir_open_data/endpoints/tarihi.py:12; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/antikkentler) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/antik-kent-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `531e4032-6d4b-47c4-ac04-f365ee671302` | Antik Kentler | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/antikkentler) | fetch_raw (HTTP response bytes); tarihi.get_antik_kentler_list (src/izmir_open_data/endpoints/tarihi.py:12; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/antikkentler) |

### 9. Antik Kent Yapıları Konum Verisi

- CKAN package: [antik-kent-yapilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=8a454d34-1d7f-4a39-b91b-80614734da93) — `8a454d34-1d7f-4a39-b91b-80614734da93`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tarihi.get_antik_kent_yapilari_list
- Generic interfaces: ckan.get_package('8a454d34-1d7f-4a39-b91b-80614734da93'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: tarihi.get_antik_kent_yapilari_list success
- Evidence: tarihi.get_antik_kent_yapilari_list (src/izmir_open_data/endpoints/tarihi.py:19; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/antikkentyapilari) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/antik-kent-yapilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `9167f7f0-9eef-4c0e-a758-3c329d611148` | Antik Kent Yapıları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/antikkentyapilari) | fetch_raw (HTTP response bytes); tarihi.get_antik_kent_yapilari_list (src/izmir_open_data/endpoints/tarihi.py:19; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/antikkentyapilari) |

### 10. Araç Muayene İstasyonları

- CKAN package: [arac-muayene-istasyonlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=9c074fff-7782-4f94-aa55-594edc925910) — `9c074fff-7782-4f94-aa55-594edc925910`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tren.get_arac_muayene_istasyonlari_list
- Generic interfaces: ckan.get_package('9c074fff-7782-4f94-aa55-594edc925910'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: tren.get_arac_muayene_istasyonlari_list (src/izmir_open_data/endpoints/tren.py:33; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/aracmuayeneistasyonlari) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/arac-muayene-istasyonlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `0130ae60-4d46-4535-abc9-e88da36c9d83` | Araç Muayene İstasyonları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/aracmuayeneistasyonlari) | fetch_raw (HTTP response bytes); tren.get_arac_muayene_istasyonlari_list (src/izmir_open_data/endpoints/tren.py:33; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/aracmuayeneistasyonlari) |
| `7b57b635-bfa7-4e6e-856c-afcb96cea251` | Araç Muayene İstasyonları | CSV | True | [URL](https://openfiles.izmir.bel.tr/100104/docs/izbb-arac-muayene-istasyonlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `e1ba131f-73d9-4928-b391-3e5b85a147a5` | Araç Muayene İstasyonları | XLSX | True | [URL](https://openfiles.izmir.bel.tr/100104/docs/izbb-arac-muayene-istasyonlari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 11. Arıcılık Desteği

- CKAN package: [aricilik-desteginin-yillara-gore-ilce-ve-mahallere-dagilimi](https://acikveri.bizizmir.com/api/3/action/package_show?id=3b23a65e-df24-40d6-912d-a61d7976d82c) — `3b23a65e-df24-40d6-912d-a61d7976d82c`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('3b23a65e-df24-40d6-912d-a61d7976d82c'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/aricilik-desteginin-yillara-gore-ilce-ve-mahallere-dagilimi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `f6b56d38-2d52-4ca9-b58d-79aca7937b68` | Arıcılık Desteğinin Yıllara göre İlçe ve Mahallere Dağılımı | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/3b23a65e-df24-40d6-912d-a61d7976d82c/resource/f6b56d38-2d52-4ca9-b58d-79aca7937b68/download/aricilik_destegi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 12. Aşık Veysel Rekreasyon Alanı Buz Pisti Kullanıcı Verileri

- CKAN package: [asik-veysel-rekreasyon-alani-buz-pisti-kullanici-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=de7059b3-3a1c-405b-aca1-985d164a3236) — `de7059b3-3a1c-405b-aca1-985d164a3236`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('de7059b3-3a1c-405b-aca1-985d164a3236'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/asik-veysel-rekreasyon-alani-buz-pisti-kullanici-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d41f258e-7f01-4ebc-b6a1-05a43ce48374` | Aşık Veysel Rekreasyon Alanı Buz Pisti Kullanıcı Verileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/111342/docs/izbb-buzpisti-kullanici-sayilari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `5898f652-6eff-423e-b320-48bf8dd57aa2` | Aşık Veysel Rekreasyon Alanı Buz Pisti Kullanıcı Verileri | XLSX | True | [URL](https://openfiles.izmir.bel.tr/111342/docs/izbb-buzpisti-kullanici-sayilari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 13. Askıda Fatura Rakamları ve Başvurular

- CKAN package: [askida-fatura-rakamlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=57227193-7b02-44d9-a879-e4b8f594b8d3) — `57227193-7b02-44d9-a879-e4b8f594b8d3`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('57227193-7b02-44d9-a879-e4b8f594b8d3'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/askida-fatura-rakamlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `cbe6232a-bc4e-420d-8641-8ed2ddbef61a` | İlçe ve Semt Bazında Yapılan Başvurular | CSV | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-askidafatura-yapilan-basvurular.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `e1116a54-6681-4359-b67c-6785257d0ceb` | İlçe ve Semt Bazında Yapılan Başvurular | XLSX | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-askidafatura-yapilan-basvurular.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `6db088a9-0feb-47cd-b711-f68675a83804` | Askıdan Alınan Fatura Adetleri | CSV | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-askidan-alinan-faturalar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `7084adda-e144-4d8b-b1d0-b9ab12dcc334` | Askıdan Alınan Fatura Adetleri | XLSX | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-askidan-alinan-faturalar.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 14. Askıdan Alınan Fatura Listesi

- CKAN package: [askidan-alinan-fatura-listesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=3253803d-1caa-40f7-94e4-6ee4b47d97ac) — `3253803d-1caa-40f7-94e4-6ee4b47d97ac`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('3253803d-1caa-40f7-94e4-6ee4b47d97ac'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: Official replacement API returned HTTP 200 twice; generic configured JSON get returned one sample record and 22,483 total rows. Published CKAN URL still returns 404; exact Datastore resource also returns 404.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveriwapi.izmir.bel.tr/AcikVeriIzsu/askidan-alinan-fatura-listesi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `5d38b964-8990-4884-93e4-8f7ed89a531c` | Askıdan Alınan Fatura Listesi | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsu/askidan-alinan-fatura-listesi) | fetch_raw (HTTP response bytes) |

- Follow-up verified route or related fallback: https://acikveriwapi.izmir.bel.tr/AcikVeriIzsu/askida-fatura-listesi
- SDK interface: IzmirClient.get with base_url=https://acikveriwapi.izmir.bel.tr/ and path AcikVeriIzsu/askida-fatura-listesi?$top=1&$count=true; fetch_raw documented alternate
- Source evidence: https://acikveriwapi.izmir.bel.tr/openapi/izsu.json (operation explicitly represents both billing reports); src/izmir_open_data/core/client.py:133-155,243-330,332-378; endpoints/ckan.py:40-53
- [Targeted follow-up probes](followup-probes.jsonl).


### 15. Bademsu Fabrikası Üretim Verileri

- CKAN package: [bademsu-fabrikasi-uretim-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=f372e933-ba2a-41f4-b089-26e087710e67) — `f372e933-ba2a-41f4-b089-26e087710e67`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f372e933-ba2a-41f4-b089-26e087710e67'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/bademsu-fabrikasi-uretim-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `dfc56e0f-411d-4044-9a91-0c590dcd2a1c` | Bademsu Fabrikası Üretim Verileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/f372e933-ba2a-41f4-b089-26e087710e67/resource/dfc56e0f-411d-4044-9a91-0c590dcd2a1c/download/badem-suu.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `213cf3bd-5b6b-49c8-bceb-8788e32f142d` | Bademsu Fabrikası Üretim Verileri | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/f372e933-ba2a-41f4-b089-26e087710e67/resource/213cf3bd-5b6b-49c8-bceb-8788e32f142d/download/bademsu_fabrika_uretim_verileri.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 16. Metro, İzban, Vapur, Havaalanı ve Otogar Bağlantılı Otobüs Hatları

- CKAN package: [baglanti-noktalarindan-gecen-otobus-hat-listesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=21e6c772-f636-4274-8ee6-508432b4d42f) — `21e6c772-f636-4274-8ee6-508432b4d42f`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: eshot.get_baglanti_hatlari
- Generic interfaces: ckan.get_package('21e6c772-f636-4274-8ee6-508432b4d42f'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: eshot.get_baglanti_hatlari (src/izmir_open_data/endpoints/eshot.py:218; matching implemented URL https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-baglantili-hatlar.csv) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/baglanti-noktalarindan-gecen-otobus-hat-listesi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `81138188-9e50-476d-a1d0-d069e3ec3878` | Metro, İzban, Vapur, Havaalanı ve Otogar Bağlantılı Otobüs Hatları | CSV | True | [URL](https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-baglantili-hatlar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); eshot.get_baglanti_hatlari (src/izmir_open_data/endpoints/eshot.py:218; matching implemented URL https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-baglantili-hatlar.csv) |

### 17. Balık Hal Fiyatları

- CKAN package: [balik-hal-fiyatlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=96a32452-2b91-4120-b9c7-395e0dd0e4b5) — `96a32452-2b91-4120-b9c7-395e0dd0e4b5`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: pazarlar.get_balik_hal_fiyatlari
- Generic interfaces: ckan.get_package('96a32452-2b91-4120-b9c7-395e0dd0e4b5'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: pazarlar.get_balik_hal_fiyatlari (src/izmir_open_data/endpoints/pazarlar.py:85; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/halfiyatlari/balik/{}) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/balik-hal-fiyatlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `5a78ae35-a085-4c57-adb1-f6a07b8d7264` | Balık Hal Fiyatları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/halfiyatlari/balik/{yyyy-MM-dd}) | fetch_raw (HTTP response bytes); pazarlar.get_balik_hal_fiyatlari (src/izmir_open_data/endpoints/pazarlar.py:85; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/halfiyatlari/balik/{}) |
| `27832153-b03c-4008-9eb0-e33fa6165de8` | 2007 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/27832153-b03c-4008-9eb0-e33fa6165de8/download/izbb-balik-hal-fiyatlari_2007.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `2b65a199-4cdb-4bde-b342-2fb56a402139` | 2008 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/2b65a199-4cdb-4bde-b342-2fb56a402139/download/izbb-balik-hal-fiyatlari_2008.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `587478c8-584c-4d14-8de3-840130817960` | 2009 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/587478c8-584c-4d14-8de3-840130817960/download/izbb-balik-hal-fiyatlari_2009.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `7d69ce36-7327-46d8-987b-7e41326d0024` | 2010 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/7d69ce36-7327-46d8-987b-7e41326d0024/download/izbb-balik-hal-fiyatlari_2010.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `b58006b0-f099-457d-ac09-1b0504d95079` | 2011 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/b58006b0-f099-457d-ac09-1b0504d95079/download/izbb-balik-hal-fiyatlari_2011.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `723ffd91-29dd-4647-a881-562d4fc7cb24` | 2012 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/723ffd91-29dd-4647-a881-562d4fc7cb24/download/izbb-balik-hal-fiyatlari_2012.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `8cda8838-4f90-46ac-b9e7-182d90212a75` | 2013 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/8cda8838-4f90-46ac-b9e7-182d90212a75/download/balik-hal-fiyatlari_2013.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `1cb5555d-6dbb-4b95-88cc-72af90957748` | 2014 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/1cb5555d-6dbb-4b95-88cc-72af90957748/download/izbb-balik-hal-fiyatlari_2014.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `d8a607e9-8e6b-40fe-b161-dd4d2d36d713` | 2015 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/d8a607e9-8e6b-40fe-b161-dd4d2d36d713/download/izbb-balik-hal-fiyatlari_2015.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `d967fa8f-e6b7-4d20-bf5c-2ce3b1ed19f3` | 2016 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/d967fa8f-e6b7-4d20-bf5c-2ce3b1ed19f3/download/izbb-balik-hal-fiyatlari_2016.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `e92efbc2-09fc-4e35-84a3-9d75735c7096` | 2017 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/e92efbc2-09fc-4e35-84a3-9d75735c7096/download/izbb-balik-hal-fiyatlari_2017.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `68d4c4a9-9db0-4c8a-b964-ef151c91daff` | 2018 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/68d4c4a9-9db0-4c8a-b964-ef151c91daff/download/izbb-balik-hal-fiyatlari_2018.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `14a87034-353c-43f2-b6db-9b0135a771b1` | 2019 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/14a87034-353c-43f2-b6db-9b0135a771b1/download/izbb-balik-hal-fiyatlari_2019.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `8ef70d0f-cc2d-4df4-872e-b3297da44d0b` | 2020 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/8ef70d0f-cc2d-4df4-872e-b3297da44d0b/download/izbb-balik-hal-fiyatlari_2020.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `022e9a4d-b184-495f-8dc2-734fb07e350c` | 2021 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/022e9a4d-b184-495f-8dc2-734fb07e350c/download/izbb-balik-hal-fiyatlari_2021.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `fe1841f6-3da5-4b18-aa23-3079e211f755` | 2022 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/fe1841f6-3da5-4b18-aa23-3079e211f755/download/izbb-balik-hal-fiyatlari_2022.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `fc85a6e6-9061-489b-9508-e41b7f6fc67d` | 2023 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/fc85a6e6-9061-489b-9508-e41b7f6fc67d/download/izbb-balik-hal-fiyatlari_2023.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `f7f664c3-8589-482b-a21a-36b2b62e0055` | 2024 Yılı Günlük Balık Hal Fiyatları | CSV | True | [URL](https://openfiles.izmir.bel.tr/100160/docs/izbb-balik-hal-fiyatlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `7556bbc6-5954-41e8-807d-1083e37b9d1b` | 2025 Yılı Günlük Balık Hal Fiyatları | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/96a32452-2b91-4120-b9c7-395e0dd0e4b5/resource/7556bbc6-5954-41e8-807d-1083e37b9d1b/download/2025-yl-gunluk-balk-hal-fiyatlar.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 18. Baraj Su Kalite Raporları

- CKAN package: [baraj-su-kalite-raporlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=a0c0852d-6e57-437c-9fc9-199d509a2162) — `a0c0852d-6e57-437c-9fc9-199d509a2162`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('a0c0852d-6e57-437c-9fc9-199d509a2162'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (13937 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: izsu.get_baraj_su_kalite_raporlari (src/izmir_open_data/endpoints/izsu.py:166; implemented targets: https://openapi.izmir.bel.tr/api/izsu/barajsukaliteraporlari; no current resource URL/active UUID match)
- Published external link: https://acikveri.bizizmir.com/dataset/baraj-su-kalite-raporlari/resource/d1b2d88f-8976-45a5-9cc5-af6e18dfadb4

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d1b2d88f-8976-45a5-9cc5-af6e18dfadb4` | Baraj Su Kalite Raporları | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsuApi/WaterQualityAnalysisReport?damFellFacilityId={faciltyId}&analysisDate={date}) | fetch_raw (HTTP response bytes) |

### 19. Baraj Listesi

- CKAN package: [baraj-ve-kuyular](https://acikveri.bizizmir.com/api/3/action/package_show?id=805647d1-997e-478a-abff-671902f7003a) — `805647d1-997e-478a-abff-671902f7003a`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('805647d1-997e-478a-abff-671902f7003a'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (5646 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: izsu.get_baraj_ve_kuyu_list (src/izmir_open_data/endpoints/izsu.py:182; implemented targets: https://openapi.izmir.bel.tr/api/izsu/barajvekuyular; no current resource URL/active UUID match)
- Published external link: https://acikveri.bizizmir.com/dataset/baraj-ve-kuyular/resource/906b36cd-ad8b-4113-8155-525fe84c4ff0

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `906b36cd-ad8b-4113-8155-525fe84c4ff0` | Baraj ve Kuyular | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsuApi/DamWellFacility) | fetch_raw (HTTP response bytes) |

### 20. Barajların Doluluk Oranları

- CKAN package: [barajlarin-doluluk-oranlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=b5bec515-238b-4bc1-bf4a-57b48ec99d77) — `b5bec515-238b-4bc1-bf4a-57b48ec99d77`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('b5bec515-238b-4bc1-bf4a-57b48ec99d77'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: izsu.get_baraj_doluluk_oranlari (src/izmir_open_data/endpoints/izsu.py:150; implemented targets: https://openapi.izmir.bel.tr/api/izsu/barajdurum; no current resource URL/active UUID match)
- Published external link:  https://acikveri.bizizmir.com/dataset/barajlarin-doluluk-oranlari/resource/82aea8ad-d6db-4962-b36a-13d908686b1e

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `82aea8ad-d6db-4962-b36a-13d908686b1e` | Barajların Güncel Doluluk Oranları | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsuApi/DamWaterStatus) | fetch_raw (HTTP response bytes) |
| `5c2ad5b0-f681-45a6-b72c-170791ea8f50` | Barajların Güncel Doluluk Oranları | CSV | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-baraj-doluluk-oranlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 21. Bergama Elektrik Üretim Verileri

- CKAN package: [bergama-elektrik-uretim-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=e40f1c37-c3f9-4b21-9188-620c8fbc256d) — `e40f1c37-c3f9-4b21-9188-620c8fbc256d`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e40f1c37-c3f9-4b21-9188-620c8fbc256d'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/bergama-elektrik-uretim-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `53945d0c-3d3e-4f60-a3ce-7399917ba450` | Bergama Elektrik Üretim Verileri | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/e40f1c37-c3f9-4b21-9188-620c8fbc256d/resource/53945d0c-3d3e-4f60-a3ce-7399917ba450/download/bergama_elektrik_uretim_verileri.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `4634db61-2460-4b45-88ef-d7ca86c7c97c` | Bergama Elektrik Üretim Verileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/e40f1c37-c3f9-4b21-9188-620c8fbc256d/resource/4634db61-2460-4b45-88ef-d7ca86c7c97c/download/izbb-bergama-elektrik-uretimi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 22. Bina Kimlik Belgesi

- CKAN package: [bina-kimlik-belgesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=4fad0995-fa18-467c-89f6-163cc4062904) — `4fad0995-fa18-467c-89f6-163cc4062904`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('4fad0995-fa18-467c-89f6-163cc4062904'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/bina-kimlik-belgesi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `0fdfe219-3bec-49a9-bac4-56e0e0156e7e` | Bayraklı Bina Kimlik Belgesi | CSV | True | [URL](https://openfiles.izmir.bel.tr/111661/docs/izbb-bina-kimlik-belgesi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `a596d09a-8e1a-46b4-9b4d-46cbce08123e` | Bornova Bina Kimlik Belgesi | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/4fad0995-fa18-467c-89f6-163cc4062904/resource/a596d09a-8e1a-46b4-9b4d-46cbce08123e/download/bornova_yapi_envanter.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 23. Bisiklet Altyapı Haritası

- CKAN package: [bisiklet-altyapi-haritasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=e3553de7-c06d-4082-892b-974d2187a234) — `e3553de7-c06d-4082-892b-974d2187a234`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e3553de7-c06d-4082-892b-974d2187a234'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: HEAD 200 (HEAD response only)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/bisiklet-altyapi-haritasi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `966cffaa-ccf1-4306-8da9-ac0cffbebb88` | Bisiklet Yolları | GeoJSON | False | [URL](https://acikveri.bizizmir.com/dataset/e3553de7-c06d-4082-892b-974d2187a234/resource/966cffaa-ccf1-4306-8da9-ac0cffbebb88/download/bisikletyollari.geojson) | fetch_raw (HTTP response bytes) |
| `f98e23c5-2c5d-4f1c-ad7d-01507e877792` | Bisiklet Yolları | HTML | False | [URL](https://cbs.izmir.bel.tr/cbsuygulamalar/SehirPortaliCbsApi/BisikletYollari.aspx) | fetch_raw (HTTP response bytes) |

### 24. Bisikletli Giriş Sayıları

- CKAN package: [bisikletli-giris-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=1e18a436-b639-4678-abc0-1cc6276f7c15) — `1e18a436-b639-4678-abc0-1cc6276f7c15`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('1e18a436-b639-4678-abc0-1cc6276f7c15'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/bisikletli-giris-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c774b611-0be0-4021-ba4c-8bec8cc7201d` | Bisikletli Giriş sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/1e18a436-b639-4678-abc0-1cc6276f7c15/resource/c774b611-0be0-4021-ba4c-8bec8cc7201d/download/bisikletli_giris_sayilari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 25. Bisiklet ve Yaya Sayım İstasyonları

- CKAN package: [bisikletli-yaya-sayim-istasyonlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=f96adb92-1b98-40c6-92aa-5207e7b519bb) — `f96adb92-1b98-40c6-92aa-5207e7b519bb`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f96adb92-1b98-40c6-92aa-5207e7b519bb'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/bisikletli-yaya-sayim-istasyonlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `283c0f13-7fad-4637-9628-9c1b2b786584` | Bisiklet ve Yaya Sayım İstasyonları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f96adb92-1b98-40c6-92aa-5207e7b519bb/resource/283c0f13-7fad-4637-9628-9c1b2b786584/download/bisikletli-yaya-saym-istasyonlar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `a5627bda-b739-4b05-a47e-4c6e5ff0ce84` | 2018 Yılı Bisiklet ve Yaya Sayım Verileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f96adb92-1b98-40c6-92aa-5207e7b519bb/resource/a5627bda-b739-4b05-a47e-4c6e5ff0ce84/download/2018-saym-verileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `7ee6cb63-c315-48bf-a375-2b0b0dcbe660` | 2019 Yılı Bisiklet ve Yaya Sayım Verileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f96adb92-1b98-40c6-92aa-5207e7b519bb/resource/7ee6cb63-c315-48bf-a375-2b0b0dcbe660/download/2019-saym-verileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `60459c57-42d5-4c48-9c4d-80e0b1ee9796` | 2020 Yılı Bisiklet ve Yaya Sayım Verileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f96adb92-1b98-40c6-92aa-5207e7b519bb/resource/60459c57-42d5-4c48-9c4d-80e0b1ee9796/download/2020-sayim-verileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 26. Bizizmir Dayanışma Noktaları

- CKAN package: [bizizmir-dayanisma-noktalari](https://acikveri.bizizmir.com/api/3/action/package_show?id=03f37fbb-d69d-4a24-8149-b74763d6c8ca) — `03f37fbb-d69d-4a24-8149-b74763d6c8ca`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('03f37fbb-d69d-4a24-8149-b74763d6c8ca'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/bizizmir-dayanisma-noktalari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `6f9f1a9c-f438-4b96-809e-b88753b4d3b3` | Bizizmir Dayanışma Noktaları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/03f37fbb-d69d-4a24-8149-b74763d6c8ca/resource/6f9f1a9c-f438-4b96-809e-b88753b4d3b3/download/bizizmir-dayanma-noktalar.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 27. Bölge Bazlı Aboneden Alınan Dilekçelerin Kapanma Süreleri

- CKAN package: [bolge-bazli-aboneden-alinan-dilekcelerin-kapanma-sureleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=92aa2bb9-57e4-433e-b8cc-c5e8a246b537) — `92aa2bb9-57e4-433e-b8cc-c5e8a246b537`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('92aa2bb9-57e4-433e-b8cc-c5e8a246b537'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/bolge-bazli-aboneden-alinan-dilekcelerin-kapanma-sureleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `427a1c48-cced-415e-b16f-12907044e34b` | Aboneden Alınan Dilekçelerin Kapanma Süreleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/92aa2bb9-57e4-433e-b8cc-c5e8a246b537/resource/427a1c48-cced-415e-b16f-12907044e34b/download/izsu-dilekce-kapanma-sureleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `1608b37b-63ec-4360-aecf-9023189a3d99` | Aboneden Alınan Dilekçelerin Kapanma Süreleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/92aa2bb9-57e4-433e-b8cc-c5e8a246b537/resource/1608b37b-63ec-4360-aecf-9023189a3d99/download/izsu-dilekce-kapanma-sureleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 28. Çevre İlçe Merkezlerinin Güncel Analiz Sonuçları

- CKAN package: [cevre-ilce-merkezlerinin-analiz-sonuclari](https://acikveri.bizizmir.com/api/3/action/package_show?id=831c5eea-cf3f-4ec7-a2b2-cd9ea1ce06b3) — `831c5eea-cf3f-4ec7-a2b2-cd9ea1ce06b3`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('831c5eea-cf3f-4ec7-a2b2-cd9ea1ce06b3'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (1335 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/cevre-ilce-merkezlerinin-analiz-sonuclari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `3223fc46-5a31-4fd7-9aa0-f8fa186d9a30` | Çevre İlçe Merkezlerinin Güncel Analiz Sonuçları | API | False | [URL](https://openapi.izmir.bel.tr/api/izsu/cevreilcesuanalizleri) | fetch_raw (HTTP response bytes) |

### 29. Çevre Teması Uçtan Uca Veri Mühendisliği Projesi

- CKAN package: [cevre-temasi-uctan-uca-veri-muhendisligi-projesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=b74a6aa5-2b66-4741-a2bc-8f5241901c12) — `b74a6aa5-2b66-4741-a2bc-8f5241901c12`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('b74a6aa5-2b66-4741-a2bc-8f5241901c12'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://medium.com/@adem.ok624/%C3%A7evre-temas%C4%B1-veri-m%C3%BChendisli%C4%9Fi-projesi-755385b37d1e

### 30. Cinsiyete Göre Mahalle Nüfus Bilgileri

- CKAN package: [cinsiyete-gore-mahalle-nufus-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=133f2cf5-4202-4da7-97cc-7fbfd6365abe) — `133f2cf5-4202-4da7-97cc-7fbfd6365abe`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('133f2cf5-4202-4da7-97cc-7fbfd6365abe'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/cinsiyete-gore-mahalle-nufus-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `7ef10678-8a84-4e43-9122-3ac15c818b51` | 2023 Cinsiyete Göre Mahalle Nüfusları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/133f2cf5-4202-4da7-97cc-7fbfd6365abe/resource/7ef10678-8a84-4e43-9122-3ac15c818b51/download/ilcelere-gore-mahalle-nufuslari-2023.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `5b0761ce-e97d-4f0d-bcbe-99ff6b8afc91` | 2023 Cinsiyete Göre Mahalle Nüfusları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/133f2cf5-4202-4da7-97cc-7fbfd6365abe/resource/5b0761ce-e97d-4f0d-bcbe-99ff6b8afc91/download/cinsiyete-gore-mahalle-nufuslari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `52e06fbb-6434-4fd8-bddb-ac9b7bff1e94` | 2022 Cinsiyete Göre Mahalle Nüfusları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/133f2cf5-4202-4da7-97cc-7fbfd6365abe/resource/52e06fbb-6434-4fd8-bddb-ac9b7bff1e94/download/cinsiyete-gore-mahalle-nufuslari-2022.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `122d7302-aa3e-47a1-bf93-f90995c17717` | 2022 Cinsiyete Göre Mahalle Nüfusları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/133f2cf5-4202-4da7-97cc-7fbfd6365abe/resource/122d7302-aa3e-47a1-bf93-f90995c17717/download/cinsiyete-gore-mahalle-nufuslari-2022.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 31. CO2 Emisyon Değerleri ve Bir Milyon Yolcu Başına CO2 Miktarı

- CKAN package: [co2-emisyon-degerleri-ton-ve-bir-milyon-yolcu-basina-co2-miktari](https://acikveri.bizizmir.com/api/3/action/package_show?id=89785392-da99-4d7b-a01e-6601691ac731) — `89785392-da99-4d7b-a01e-6601691ac731`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('89785392-da99-4d7b-a01e-6601691ac731'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/co2-emisyon-degerleri-ton-ve-bir-milyon-yolcu-basina-co2-miktari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d2ec448e-f225-430e-9e26-2a7b51e539b6` | Karbondioksit Emisyon Değerleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/89785392-da99-4d7b-a01e-6601691ac731/resource/d2ec448e-f225-430e-9e26-2a7b51e539b6/download/co2_emisyon_deerleri_ton.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `987be479-6d1e-4016-8c74-9a340f07b577` | Bir Milyon Yolcu Başına CO2 Miktarı | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/89785392-da99-4d7b-a01e-6601691ac731/resource/987be479-6d1e-4016-8c74-9a340f07b577/download/1milyonyol.bas.co2_mik.ton.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 32. Çocuk ve Gençlik Merkezleri Konum Verisi

- CKAN package: [cocuk-ve-genclik-merkezleri-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=674d72aa-4176-4303-aec2-894a18f09390) — `674d72aa-4176-4303-aec2-894a18f09390`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: sosyal.get_cocuk_genclik_merkezleri_list
- Generic interfaces: ckan.get_package('674d72aa-4176-4303-aec2-894a18f09390'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: sosyal.get_cocuk_genclik_merkezleri_list success
- Evidence: sosyal.get_cocuk_genclik_merkezleri_list (src/izmir_open_data/endpoints/sosyal.py:22; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/cocukvegenclikmerkezleri) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/cocuk-ve-genclik-merkezleri-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `ff03f775-a427-4294-a85d-016d5ae9acd3` | Çocuk ve Gençlik Merkezleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/cocukvegenclikmerkezleri) | fetch_raw (HTTP response bytes); sosyal.get_cocuk_genclik_merkezleri_list (src/izmir_open_data/endpoints/sosyal.py:22; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/cocukvegenclikmerkezleri) |

### 33. Coğrafi Yer Şekilleri

- CKAN package: [cografi-yer-sekilleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=da53b295-d82d-43af-b251-bd37969ad99a) — `da53b295-d82d-43af-b251-bd37969ad99a`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: cografi.get_ada_yarimada_list; cografi.get_burunlar_list; cografi.get_dag_tepe_list; cografi.get_goller_list; cografi.get_korfez_koylar_list; cografi.get_nehir_caylar_list; cografi.get_ormanlar_list
- Generic interfaces: ckan.get_package('da53b295-d82d-43af-b251-bd37969ad99a'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: cografi.get_ada_yarimada_list success
- Evidence: cografi.get_ada_yarimada_list (src/izmir_open_data/endpoints/cografi.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/adayarimada) | cografi.get_burunlar_list (src/izmir_open_data/endpoints/cografi.py:17; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/burunlar) | cografi.get_dag_tepe_list (src/izmir_open_data/endpoints/cografi.py:24; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/dagtepe) | cografi.get_goller_list (src/izmir_open_data/endpoints/cografi.py:31; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/goller) | cografi.get_korfez_koylar_list (src/izmir_open_data/endpoints/cografi.py:38; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/korfezvekoylar) | cografi.get_nehir_caylar_list (src/izmir_open_data/endpoints/cografi.py:45; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/nehirvecaylar) | cografi.get_ormanlar_list (src/izmir_open_data/endpoints/cografi.py:52; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ormanlar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/cografi-yer-sekilleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `4c4e3aa5-2698-4d5e-aef4-5dc1ecb625a6` | Ada ve Yarımadalar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/adayarimada) | fetch_raw (HTTP response bytes); cografi.get_ada_yarimada_list (src/izmir_open_data/endpoints/cografi.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/adayarimada) |
| `e58e14fb-30d5-4a78-91a0-5574c98e04eb` | Burunlar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/burunlar) | fetch_raw (HTTP response bytes); cografi.get_burunlar_list (src/izmir_open_data/endpoints/cografi.py:17; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/burunlar) |
| `14a46902-1a1e-4742-b9a9-a0dc2b3b6c03` | Dağ ve Tepeler | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/dagtepe) | fetch_raw (HTTP response bytes); cografi.get_dag_tepe_list (src/izmir_open_data/endpoints/cografi.py:24; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/dagtepe) |
| `a3213f80-5c67-4e62-9629-8ba7f3cfbb58` | Göller | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/goller) | fetch_raw (HTTP response bytes); cografi.get_goller_list (src/izmir_open_data/endpoints/cografi.py:31; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/goller) |
| `43510ce4-1271-4b55-9b67-551d6b0dabf2` | Körfez ve Koylar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/korfezvekoylar) | fetch_raw (HTTP response bytes); cografi.get_korfez_koylar_list (src/izmir_open_data/endpoints/cografi.py:38; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/korfezvekoylar) |
| `f7e9cfb5-b4ad-4f05-8268-32d138abbf8f` | Nehir Ve Çaylar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/nehirvecaylar) | fetch_raw (HTTP response bytes); cografi.get_nehir_caylar_list (src/izmir_open_data/endpoints/cografi.py:45; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/nehirvecaylar) |
| `b6afd1ea-711d-42fe-b37d-1e32b34c72cb` | Ormanlar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/ormanlar) | fetch_raw (HTTP response bytes); cografi.get_ormanlar_list (src/izmir_open_data/endpoints/cografi.py:52; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ormanlar) |

### 34. Değişen Yol Sokak İsimleri

- CKAN package: [degisen-yol-sokak-isimleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=7658d098-0307-46a9-a42b-5d440beda68a) — `7658d098-0307-46a9-a42b-5d440beda68a`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('7658d098-0307-46a9-a42b-5d440beda68a'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/degisen-yol-sokak-isimleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `8b805910-e2f5-4675-9622-a30618ed0218` | Değişen Yol Sokak İsimleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/7658d098-0307-46a9-a42b-5d440beda68a/resource/8b805910-e2f5-4675-9622-a30618ed0218/download/degisen_yol_sokak_isimleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `eace0132-0ab8-49b1-bc06-e369fd92d894` | Değişen Yol Sokak İsimleri | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/7658d098-0307-46a9-a42b-5d440beda68a/resource/eace0132-0ab8-49b1-bc06-e369fd92d894/download/degisen_yol_sokak_isimlerii.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 35. Atık Depolama Sahaları

- CKAN package: [depolama-sahalari](https://acikveri.bizizmir.com/api/3/action/package_show?id=c8da7c84-aa17-4383-b39e-12ff9d3ec7db) — `c8da7c84-aa17-4383-b39e-12ff9d3ec7db`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('c8da7c84-aa17-4383-b39e-12ff9d3ec7db'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/depolama-sahalari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `14d88274-efcc-4f36-95f2-bb77b8e35cff` | Atık Depolama Sahaları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/c8da7c84-aa17-4383-b39e-12ff9d3ec7db/resource/14d88274-efcc-4f36-95f2-bb77b8e35cff/download/atik-yonetim-tesisleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 36. Dilekçe Sayıları ve Kapanma Süreleri

- CKAN package: [dilekce-sayilari-ve-kapanma-sureleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=711e6e72-f98c-4130-94e2-52bcb235a9a2) — `711e6e72-f98c-4130-94e2-52bcb235a9a2`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('711e6e72-f98c-4130-94e2-52bcb235a9a2'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (5720399 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `2b227abf-1fb2-434f-8725-dc4bd1beebe2` | Dilekçe Sayıları ve Kapanma Süreleri | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsu/vezne-dilekce-sayilari) | fetch_raw (HTTP response bytes) |

### 37. Durağa Yaklaşan Otobüsler

- CKAN package: [duraga-yaklasan-otobusler](https://acikveri.bizizmir.com/api/3/action/package_show?id=e44a41e6-13e9-4f81-b821-ccbdeb43b88f) — `e44a41e6-13e9-4f81-b821-ccbdeb43b88f`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e44a41e6-13e9-4f81-b821-ccbdeb43b88f'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (160 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: eshot.get_duraga_yaklasan_otobus_list (src/izmir_open_data/endpoints/eshot.py:259; implemented targets: https://openapi.izmir.bel.tr/api/iztek/duragayaklasanotobusler/{}; no current resource URL/active UUID match)
- Published external link: https://acikveri.bizizmir.com/dataset/duraga-yaklasan-otobusler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `0f26d368-0ba3-493c-a7dc-d56bfd17d5ec` | Durağa Yaklaşan Otobüsler | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriEshot/Araclar/DuragaYaklasanOtobusler?durakKodu={durakKodu}) | fetch_raw (HTTP response bytes) |

### 38. Eğitim Kurumları

- CKAN package: [egitim-kurumlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=2e2fc718-86ea-4aee-873a-9738c40d5f1d) — `2e2fc718-86ea-4aee-873a-9738c40d5f1d`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: egitim.get_anaokullar_list; egitim.get_engelli_okullari_list; egitim.get_etut_merkezleri_list; egitim.get_halk_egitim_list; egitim.get_ilkokullar_list; egitim.get_kolejler_list; egitim.get_liseler_list; egitim.get_meslek_liseleri_list; egitim.get_ortaokullar_list; egitim.get_sanat_okullari_list; egitim.get_universiteler_list
- Generic interfaces: ckan.get_package('2e2fc718-86ea-4aee-873a-9738c40d5f1d'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: egitim.get_anaokullar_list success
- Evidence: egitim.get_engelli_okullari_list (src/izmir_open_data/endpoints/egitim.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/engelliokullari) | egitim.get_anaokullar_list (src/izmir_open_data/endpoints/egitim.py:17; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/anaokullari) | egitim.get_etut_merkezleri_list (src/izmir_open_data/endpoints/egitim.py:24; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/etutmerkezleri) | egitim.get_halk_egitim_list (src/izmir_open_data/endpoints/egitim.py:31; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/halkegitim) | egitim.get_ilkokullar_list (src/izmir_open_data/endpoints/egitim.py:38; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ilkokullar) | egitim.get_kolejler_list (src/izmir_open_data/endpoints/egitim.py:45; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kolejler) | egitim.get_liseler_list (src/izmir_open_data/endpoints/egitim.py:52; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/liseler) | egitim.get_meslek_liseleri_list (src/izmir_open_data/endpoints/egitim.py:59; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/meslekliseleri) | egitim.get_ortaokullar_list (src/izmir_open_data/endpoints/egitim.py:66; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ortaokullar) | egitim.get_sanat_okullari_list (src/izmir_open_data/endpoints/egitim.py:73; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/sanatokullari) | egitim.get_universiteler_list (src/izmir_open_data/endpoints/egitim.py:80; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/universiteler) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/egitim-kurumlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `253fe7f9-267e-4973-9369-d0db7e39714a` | Üniversiteler | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/universiteler) | fetch_raw (HTTP response bytes); egitim.get_universiteler_list (src/izmir_open_data/endpoints/egitim.py:80; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/universiteler) |
| `59a8fbc4-c7c2-4fa3-840e-8fc026b07a11` | Liseler | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/liseler) | fetch_raw (HTTP response bytes); egitim.get_liseler_list (src/izmir_open_data/endpoints/egitim.py:52; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/liseler) |
| `c2fa327b-3400-4088-a9c3-81908933deae` | Meslek Lisesileri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/meslekliseleri) | fetch_raw (HTTP response bytes); egitim.get_meslek_liseleri_list (src/izmir_open_data/endpoints/egitim.py:59; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/meslekliseleri) |
| `00cb1495-1fb4-44b4-ae11-c453b021e174` | Kolejler | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/kolejler) | fetch_raw (HTTP response bytes); egitim.get_kolejler_list (src/izmir_open_data/endpoints/egitim.py:45; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kolejler) |
| `7294cede-5214-4389-af8c-c4db5ceb3e59` | Ortaokullar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/ortaokullar) | fetch_raw (HTTP response bytes); egitim.get_ortaokullar_list (src/izmir_open_data/endpoints/egitim.py:66; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ortaokullar) |
| `52898f21-2867-40a4-b202-edfcf9ee9da3` | İlkokullar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/ilkokullar) | fetch_raw (HTTP response bytes); egitim.get_ilkokullar_list (src/izmir_open_data/endpoints/egitim.py:38; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ilkokullar) |
| `d9795ce1-a84d-4198-b1bf-6065174debfe` | Anaokulları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/anaokullari) | fetch_raw (HTTP response bytes); egitim.get_anaokullar_list (src/izmir_open_data/endpoints/egitim.py:17; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/anaokullari) |
| `126e2e65-4f87-4a20-bdb6-267a30961f08` | Sanat Okulları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/sanatokullari) | fetch_raw (HTTP response bytes); egitim.get_sanat_okullari_list (src/izmir_open_data/endpoints/egitim.py:73; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/sanatokullari) |
| `64233e66-4106-4b26-b8e1-48671fe9533e` | Engelli Okulları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/engelliokullari) | fetch_raw (HTTP response bytes); egitim.get_engelli_okullari_list (src/izmir_open_data/endpoints/egitim.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/engelliokullari) |
| `83e65567-0bc5-43c3-a797-38dc504d7c64` | Etüt Eğitim Merkezleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/etutmerkezleri) | fetch_raw (HTTP response bytes); egitim.get_etut_merkezleri_list (src/izmir_open_data/endpoints/egitim.py:24; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/etutmerkezleri) |
| `f2c17c89-4445-4edc-bd3d-847dd5c27aaa` | Halk Eğitim Merkezleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/halkegitim) | fetch_raw (HTTP response bytes); egitim.get_halk_egitim_list (src/izmir_open_data/endpoints/egitim.py:31; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/halkegitim) |

### 39. Harmandalı Elektrik Üretim Verileri

- CKAN package: [elektrik-uretim-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=6331e364-8128-4f40-b836-1cc57c80adfe) — `6331e364-8128-4f40-b836-1cc57c80adfe`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('6331e364-8128-4f40-b836-1cc57c80adfe'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/elektrik-uretim-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `5a23015b-a8fa-465a-ac75-082901e7c718` | Elektrik Üretim Verileri | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/6331e364-8128-4f40-b836-1cc57c80adfe/resource/5a23015b-a8fa-465a-ac75-082901e7c718/download/harmandal-elektrik-uretimi.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `ab179d93-9d2f-4fe1-af64-5c73851c99f6` | Elektrik Üretim Verileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/6331e364-8128-4f40-b836-1cc57c80adfe/resource/ab179d93-9d2f-4fe1-af64-5c73851c99f6/download/harmandali-elektrik-uretimi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 40. Engelli Şarj İstasyonları Konum Verisi

- CKAN package: [engelli-sarj-istasyonlari-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=50b83034-214c-4a17-a32d-327cb500c6fc) — `50b83034-214c-4a17-a32d-327cb500c6fc`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('50b83034-214c-4a17-a32d-327cb500c6fc'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/engelli-sarj-istasyonlari-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `028f2692-d930-481f-ab27-17a321bd1283` | Engelli Şarj İstasyonu Konum Verisi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/50b83034-214c-4a17-a32d-327cb500c6fc/resource/028f2692-d930-481f-ab27-17a321bd1283/download/engelli-arj-istasyonu-konum-verisi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 41. Otobüs Durakları

- CKAN package: [eshot-otobus-duraklari](https://acikveri.bizizmir.com/api/3/action/package_show?id=297ae894-3318-418b-ab1a-4825f959b72d) — `297ae894-3318-418b-ab1a-4825f959b72d`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('297ae894-3318-418b-ab1a-4825f959b72d'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (5395343 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: eshot.get_duraklar (src/izmir_open_data/endpoints/eshot.py:129; implemented targets: https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-duraklari.csv; no current resource URL/active UUID match)
- Published external link: https://acikveri.bizizmir.com/dataset/eshot-otobus-duraklari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `6c1bc17e-676b-4553-958f-d42cb27f6680` | Durak Listesi | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriEshot/Duraklar/DuraklariGetir) | fetch_raw (HTTP response bytes) |

### 42. Otobüs Hatları

- CKAN package: [eshot-otobus-hat-listesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=2849e560-affa-4e50-bf84-f3de5e65da83) — `2849e560-affa-4e50-bf84-f3de5e65da83`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('2849e560-affa-4e50-bf84-f3de5e65da83'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (255045 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: eshot.get_hatlar (src/izmir_open_data/endpoints/eshot.py:107; implemented targets: https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hatlari.csv; no current resource URL/active UUID match)
- Published external link: https://acikveri.bizizmir.com/dataset/eshot-otobus-hat-listesi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `bd6c84f8-49ba-4cf4-81f8-81a0fbb5caa3` | Otobüs Hatları | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriEshot/Hatlar/HatlariGetir) | fetch_raw (HTTP response bytes) |
| `b6805c88-d39b-4278-b5f5-1d81f9a56b48` | Baykuş Hatları | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriEshot/Hatlar/BaykusHatlariniGetir) | fetch_raw (HTTP response bytes) |

### 43. Eşrefpaşa Hastanesi Acil Başvuru Bilgileri

- CKAN package: [esrefpasa-hastanesi-acil-basvuru-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=7c49f9fb-95fd-406f-adac-bd0fb693461b) — `7c49f9fb-95fd-406f-adac-bd0fb693461b`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('7c49f9fb-95fd-406f-adac-bd0fb693461b'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/esrefpasa-hastanesi-acil-basvuru-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `e9b67276-a675-4726-93f2-d37d3741572f` | 2026 Yılı Acil Başvuru Bilgileri  | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-acil-basvuru-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `6c329464-7843-436c-b8cb-b02c72cc92db` | 2023 Yılı Acil Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-acil-analiz-2023.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `337e8e3b-e342-4636-bef7-d1770d53cd3d` | 2022 Yılı Acil Başvuru Bilgileri  | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-acil-analiz-2022.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `0f800a0b-9d71-4d9e-a562-9e4123bfc4a7` | 2017 ve 2022 Yılları Arası Acil Başvuru Bilgileri  | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-acil-analiz-2017-2021.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `8d7b4448-9281-4d69-bc3e-30b3d16ef536` | 2012 ve 2016 Yılları Arası Acil Başvuru Bilgileri  | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-acil-analiz-2012-2016.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `a2a63fb2-17dc-4a28-9b28-a553712d3809` | 2007 ve 2011 Yılları Arası Acil Başvuru Bilgileri  | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-acil-analiz-2007-2011.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `28163ae9-64e7-42c6-9f32-9552a882a818` | 2002 ve 2006 Yılları Arası Acil Başvuru Bilgileri  | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-acil-analiz-2002-2006.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 44. Eşrefpaşa Hastanesi Branş Bazlı Başvuru Bilgileri

- CKAN package: [esrefpasa-hastanesi-brans-bazli-basvuru-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=481ba796-ad77-4479-a20d-242de5e5ad10) — `481ba796-ad77-4479-a20d-242de5e5ad10`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('481ba796-ad77-4479-a20d-242de5e5ad10'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https:// acikveri.bizizmir.com/dataset/esrefpasa-hastanesi-brans-bazli-basvuru-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `58587b36-d48e-48e3-bfeb-65e284fe4485` | 2026 Yılı Branş Bazlı Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-poliklinik-analiz.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `3d3d7847-6fdf-4c07-bbac-531898349b11` | 2023 Yılı Branş Bazlı Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-poliklinik-analiz-2023.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `20aaa2ab-96c8-4628-a4ab-48a85dd03b77` | 2021-2022 Yılları Arası Branş Bazlı Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-poliklinik-analiz-2021-2022.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `e261d974-9fba-4222-a516-e2354d40db34` | 2018-2020 Yılları Arası Branş Bazlı Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-poliklinik-analiz-2018-2020.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `9f9bca21-e1b0-4b5e-8f53-00937e9ecd3b` | 2015-2017 Yılları Arası Branş Bazlı Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-poliklinik-analiz-2015-2017.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `ec04fb3e-0ac9-4246-b5c4-3b0d1bf008c0` | 2012-2014 Yılları Arası Branş Bazlı Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-poliklinik-analiz-2012-2014.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `1d39c436-57e5-4dda-bd93-aa26f7822a1d` | 2009-2011 Yılları Arası Branş Bazlı Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-poliklinik-analiz-2009-2011.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `71619e82-498b-4bba-acb9-99d7a920dd1a` | 2006-2008 Yılları Arası Branş Bazlı Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-poliklinik-analiz-2006-2008.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `886a3572-e162-456e-9a1b-79b9624b7342` | 2002-2005 Yılları Arası Branş Bazlı Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-poliklinik-analiz-2002-2005.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 45. Eşrefpaşa Hastanesi Radyoloji Birimi Başvuru Bilgileri

- CKAN package: [esrefpasa-hastanesi-radyoloji-birimi-basvuru-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=311d1872-ce87-4b21-96d6-e6536931a663) — `311d1872-ce87-4b21-96d6-e6536931a663`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('311d1872-ce87-4b21-96d6-e6536931a663'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/esrefpasa-hastanesi-radyoloji-birimi-basvuru-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `3bdf3c32-b4ad-444f-98fe-8beebc7cfe4b` | 2005 ve 2009 Yılları Arası Radyoloji Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-radyoloji-analiz-2005-2009.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `edc4ed68-d926-499a-90c3-1131affd0074` | 2010 ve 2014 Yılları Arası Radyoloji Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-radyoloji-analiz-2010-2014.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `7a720f22-c802-449b-923d-b9cc8eb62c3d` | 2015 ve 2019 Yılları Arası Radyoloji Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-radyoloji-analiz-2015-2019.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `8c4ab9f1-6f03-45ed-81d5-3c97e2223227` | 2020 ve 2022 Yılları Arası Radyoloji Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-radyoloji-analiz-2020-2022.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `03d1177f-20fa-4557-b653-0dd1f9cab1ef` | 2023 Yılı Radyoloji Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-radyoloji-analiz-2023.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `fa0a9fea-561c-455b-9af2-4b1562c1a446` | 2026 Yılı Radyoloji Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-radyoloji-analiz.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 46. Eşrefpaşa Hastanesi Randevu Bilgileri

- CKAN package: [esrefpasa-hastanesi-randevu-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=8fe58b32-7d9a-4d65-8485-bcaab820b7a9) — `8fe58b32-7d9a-4d65-8485-bcaab820b7a9`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('8fe58b32-7d9a-4d65-8485-bcaab820b7a9'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/esrefpasa-hastanesi-randevu-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `1f3e2c49-2fdd-4d39-a2ab-79813d2a2add` | Randevu Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-randevu-analiz.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 47. Eşrefpaşa Hastanesi Uyku Polikliniği Başvuru Bilgileri

- CKAN package: [esrefpasa-hastanesi-uyku-poliklinigi-basvuru-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=963d4108-69bb-447d-ab22-55a2efb61b78) — `963d4108-69bb-447d-ab22-55a2efb61b78`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('963d4108-69bb-447d-ab22-55a2efb61b78'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/esrefpasa-hastanesi-uyku-poliklinigi-basvuru-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a54753d4-fcae-4825-96ea-1b71b23989ff` | Uyku Polikliniği Başvuru Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-uyku-analiz.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 48. Eşrefpaşa Hastanesi Evde Bakım Muayene Bilgileri

- CKAN package: [evde-bakim-muayene-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=192b2089-fbf1-4019-92c4-4a3b9e51425b) — `192b2089-fbf1-4019-92c4-4a3b9e51425b`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('192b2089-fbf1-4019-92c4-4a3b9e51425b'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/evde-bakim-muayene-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `cd31d50f-42b9-41d2-8497-edf4b9ee4b84` | Evde Bakım Muayene Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/103960/docs/izbb-eph-evde-bakim-muayene-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 49. Eşrefpaşa Hastanesi Evde Bakım Hizmeti Talepleri

- CKAN package: [evde-saglik-ve-bakim-hizmeti-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=ba4845f8-0611-46de-83b4-f728e352406f) — `ba4845f8-0611-46de-83b4-f728e352406f`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('ba4845f8-0611-46de-83b4-f728e352406f'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/evde-saglik-ve-bakim-hizmeti-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `16a83c54-c513-47b3-93bb-c890d2244dd6` | Evde Bakım Hizmeti Talepleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/ba4845f8-0611-46de-83b4-f728e352406f/resource/16a83c54-c513-47b3-93bb-c890d2244dd6/download/acik-veri-tablo.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 50. Fuarlar Konum  Verisi

- CKAN package: [fuarlar-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=7da45d43-16b3-47eb-9ab6-b020ab9d08f1) — `7da45d43-16b3-47eb-9ab6-b020ab9d08f1`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: plaj.get_fuar_list
- Generic interfaces: ckan.get_package('7da45d43-16b3-47eb-9ab6-b020ab9d08f1'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: plaj.get_fuar_list success
- Evidence: plaj.get_fuar_list (src/izmir_open_data/endpoints/plaj.py:37; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/fuar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/fuarlar-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `52b3b2e1-fa12-4d04-b813-50c40422dae6` | Fuarlar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/fuar) | fetch_raw (HTTP response bytes); plaj.get_fuar_list (src/izmir_open_data/endpoints/plaj.py:37; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/fuar) |

### 51. Gezici Bakkal Konum Verisi

- CKAN package: [gezici-bakkal-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=9b01c8fc-8adb-4e89-9292-7cac8f86431e) — `9b01c8fc-8adb-4e89-9292-7cac8f86431e`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('9b01c8fc-8adb-4e89-9292-7cac8f86431e'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/gezici-bakkal-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `97bf68c7-ba48-49f3-a62c-686dfe3ee3f7` | Gezici Bakkal Konum | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/9b01c8fc-8adb-4e89-9292-7cac8f86431e/resource/97bf68c7-ba48-49f3-a62c-686dfe3ee3f7/download/gezici-bakkal-lokasyonlar-guncel.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 52. Güneş Enerjisi Santrali(GES) Projesi Kapsamında Elde Edilen Sonuçlar

- CKAN package: [gunes-enerjisi-santrali-ges-projesi-kapsaminda-elde-edilen-sonuclar](https://acikveri.bizizmir.com/api/3/action/package_show?id=53eb3531-225f-4740-aa99-de7081b346f4) — `53eb3531-225f-4740-aa99-de7081b346f4`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('53eb3531-225f-4740-aa99-de7081b346f4'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/gunes-enerjisi-santrali-ges-projesi-kapsaminda-elde-edilen-sonuclar

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `ae27659a-f858-4cc5-a4d2-03b5296aae82` | Güneş Enerjisi Santrali(GES) Projesi Kapsamında Elde Edilen Sonuçlar | CSV | True | [URL](https://openfiles.izmir.bel.tr/211488/docs/eshot-ges-degerleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 53. Günlük Su Üretimi

- CKAN package: [gunluk-su-uretimi](https://acikveri.bizizmir.com/api/3/action/package_show?id=0954a8b3-ee8e-4eef-b91a-eefe932f6245) — `0954a8b3-ee8e-4eef-b91a-eefe932f6245`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izsu.get_gunluk_su_uretimi
- Generic interfaces: ckan.get_package('0954a8b3-ee8e-4eef-b91a-eefe932f6245'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: izsu.get_gunluk_su_uretimi (src/izmir_open_data/endpoints/izsu.py:142; matching implemented URL https://openapi.izmir.bel.tr/api/izsu/gunluksuuretimi) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/gunluk-su-uretimi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `3478be7c-349c-42d9-8079-d386bca45d3f` | Günlük Üretilen Su Miktarları | API | False | [URL](https://openapi.izmir.bel.tr/api/izsu/gunluksuuretimi) | fetch_raw (HTTP response bytes); izsu.get_gunluk_su_uretimi (src/izmir_open_data/endpoints/izsu.py:142; matching implemented URL https://openapi.izmir.bel.tr/api/izsu/gunluksuuretimi) |
| `0eca9087-41de-4beb-93a2-d7129faede40` | Günlük Üretilen Su Miktarları  | CSV | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-gunluk-su-uretimi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 54. Günübirlik Gezi Tekneleri Bilgileri

- CKAN package: [gunubirlik-gezi-tekneleri-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=5a06c6f0-52d9-472e-a7af-2a9862841356) — `5a06c6f0-52d9-472e-a7af-2a9862841356`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('5a06c6f0-52d9-472e-a7af-2a9862841356'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/gunubirlik-gezi-tekneleri-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a5c44050-c894-4c48-9426-6d2ab1bd4108` | Günübirlik Gezi Tekneleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/5a06c6f0-52d9-472e-a7af-2a9862841356/resource/a5c44050-c894-4c48-9426-6d2ab1bd4108/download/gunubirlik-gezi-tekneleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `c9517949-9390-4f0c-9581-57fbf597c1de` | Günübirlik Gezi Tekneleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/5a06c6f0-52d9-472e-a7af-2a9862841356/resource/c9517949-9390-4f0c-9581-57fbf597c1de/download/gunubirlik-gezi-tekneleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 55. Haftalık Su Analiz Sonuçları

- CKAN package: [haftalik-analiz-sonuclari](https://acikveri.bizizmir.com/api/3/action/package_show?id=e0366572-064b-4d46-9117-b73bfc91e333) — `e0366572-064b-4d46-9117-b73bfc91e333`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e0366572-064b-4d46-9117-b73bfc91e333'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (9028 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: izsu.get_haftalik_su_analizi (src/izmir_open_data/endpoints/izsu.py:158; implemented targets: https://openapi.izmir.bel.tr/api/izsu/haftaliksuanalizleri; no current resource URL/active UUID match)
- Published external link: https://acikveri.bizizmir.com/dataset/haftalik-analiz-sonuclari/resource/50e6226c-7655-4e8f-84f8-7e004af7d64b

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `50e6226c-7655-4e8f-84f8-7e004af7d64b` | Haftalık Analiz Sonuçları | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsuApi/WaterQualityAnalysisReport/WithTypeList?damFellFacilityId={faciltyId}) | fetch_raw (HTTP response bytes) |

### 56. Halk Ekmek Büfeleri Satış Noktaları

- CKAN package: [halk-ekmek-bufeleri-satis-noktalari](https://acikveri.bizizmir.com/api/3/action/package_show?id=d5d7b9de-70af-442c-b5b2-e3a37b42c3d8) — `d5d7b9de-70af-442c-b5b2-e3a37b42c3d8`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('d5d7b9de-70af-442c-b5b2-e3a37b42c3d8'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/halk-ekmek-bufeleri-satis-noktalari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `ebeb3ad6-24a1-4b94-a3a3-25a5b4dec31f` | Halk Ekmek Büfeleri Satış Noktaları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/d5d7b9de-70af-442c-b5b2-e3a37b42c3d8/resource/ebeb3ad6-24a1-4b94-a3a3-25a5b4dec31f/download/grand-halkekmek-bufeleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `e85464e3-56ef-49f8-bec2-4d376dcf9593` | Halk Ekmek Büfeleri Satış Noktaları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/d5d7b9de-70af-442c-b5b2-e3a37b42c3d8/resource/e85464e3-56ef-49f8-bec2-4d376dcf9593/download/halk_ekmek_fabrikas_adres.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 57. Halk Ekmek Fabrikası Üretim Verileri

- CKAN package: [halk-ekmek-fabrikasi-uretim-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=161e0659-3798-46e1-9091-6a5e4b4b9d39) — `161e0659-3798-46e1-9091-6a5e4b4b9d39`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('161e0659-3798-46e1-9091-6a5e4b4b9d39'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/halk-ekmek-fabrikasi-uretim-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c045bdde-5911-43a6-ba3e-64aff1729211` | 2016-2021 Yılları Arası Halk Ekmek Fabrikası Aylık Ekmek Üretim Verileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/161e0659-3798-46e1-9091-6a5e4b4b9d39/resource/c045bdde-5911-43a6-ba3e-64aff1729211/download/grand-halkekmek-uretimi-2016-2011.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `c60103ab-7257-479a-aa33-a960f3accfd2` | Halk Ekmek Fabrikası Günlük Ekmek Üretim Verileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/161e0659-3798-46e1-9091-6a5e4b4b9d39/resource/c60103ab-7257-479a-aa33-a960f3accfd2/download/halk-ekmek.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 58. Halkın Bakkalı Siparişi Alınan Paket Tür ve Miktarları

- CKAN package: [halkin-bakkali-siparisi-alinan-paket-miktarlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=2b622de3-e560-4114-82c2-7f2f2b40ca58) — `2b622de3-e560-4114-82c2-7f2f2b40ca58`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('2b622de3-e560-4114-82c2-7f2f2b40ca58'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/halkin-bakkali-siparisi-alinan-paket-miktarlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a934941c-08eb-47ee-90dd-f71a8c526ca5` | Halkın Bakkalı Siparişi Alınan Paket Miktarları | CSV | True | [URL](https://openfiles.izmir.bel.tr/470301/docs/halkin_bakkali_bagis_listesi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 59. Halkın Bakkalı Ürünler ve Fiyat Bilgileri

- CKAN package: [halkin-bakkali-urunleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=e55d2b2d-1798-45df-befb-47d8e508f55b) — `e55d2b2d-1798-45df-befb-47d8e508f55b`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e55d2b2d-1798-45df-befb-47d8e508f55b'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/halkin-bakkali-urunleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `44855909-9060-4e8b-8de2-a878697760a2` | Halkın Bakkalı Ürün ve Fiyatları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/e55d2b2d-1798-45df-befb-47d8e508f55b/resource/44855909-9060-4e8b-8de2-a878697760a2/download/halkin-bakkal-fiyat-listesi-1.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 60. Halkın Bakkalı Konum Verisi

- CKAN package: [halkin-kasabi-halkin-bakkali-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=bd72769e-22d9-4c6e-8a4e-45ba1a2abc4c) — `bd72769e-22d9-4c6e-8a4e-45ba1a2abc4c`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('bd72769e-22d9-4c6e-8a4e-45ba1a2abc4c'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/halkin-bakkali-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `b24f9c34-85cd-4d0f-aac1-cf2aa1e07dc5` | Halkın Bakkalı Konum Verisi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/bd72769e-22d9-4c6e-8a4e-45ba1a2abc4c/resource/b24f9c34-85cd-4d0f-aac1-cf2aa1e07dc5/download/halkin-kasabi-halkin-bakkaliii.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 61. Hamamlar Konum Verisi

- CKAN package: [hamamlar-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=152a73a9-8afd-4fc2-bf90-0a8fb87fa6b5) — `152a73a9-8afd-4fc2-bf90-0a8fb87fa6b5`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: plaj.get_hamamlar_list
- Generic interfaces: ckan.get_package('152a73a9-8afd-4fc2-bf90-0a8fb87fa6b5'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: plaj.get_hamamlar_list success
- Evidence: plaj.get_hamamlar_list (src/izmir_open_data/endpoints/plaj.py:19; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/hamamlar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/hamamlar-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `7ee37e7c-8f7f-4c70-a537-0eedd90ae1b4` | Hamamlar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/hamamlar) | fetch_raw (HTTP response bytes); plaj.get_hamamlar_list (src/izmir_open_data/endpoints/plaj.py:19; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/hamamlar) |

### 62. Hanehalkı Büyüklüğüne Göre Hanehalkı Sayıları

- CKAN package: [hanehalki-buyuklugune-gore-hanehalki-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=21eb7e59-be63-4cae-a74d-d9d39ea32eda) — `21eb7e59-be63-4cae-a74d-d9d39ea32eda`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('21eb7e59-be63-4cae-a74d-d9d39ea32eda'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/hanehalki-buyuklugune-gore-hanehalki-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `880fe3d1-e343-4241-aa5e-ee41aff72aa9` | Hanehalkı Büyüklükleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/21eb7e59-be63-4cae-a74d-d9d39ea32eda/resource/880fe3d1-e343-4241-aa5e-ee41aff72aa9/download/ilce-bazli-hane-halk-buyuklugu.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `c0caa21d-9150-4042-8359-1d936f7b3b27` | Hanehalkı Büyüklükleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/21eb7e59-be63-4cae-a74d-d9d39ea32eda/resource/c0caa21d-9150-4042-8359-1d936f7b3b27/download/ilce-bazli-hane-halk-buyuklugu.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 63. Hatta Ait Otobüslerin Anlık Konum Bilgileri

- CKAN package: [hatta-ait-otobuslerin-anlik-konum-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=ce585638-a074-4b96-93e6-c47cb3658398) — `ce585638-a074-4b96-93e6-c47cb3658398`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: eshot.get_hat_otobus_konumlari
- Generic interfaces: ckan.get_package('ce585638-a074-4b96-93e6-c47cb3658398'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: eshot.get_hat_otobus_konumlari success
- Evidence: eshot.get_hat_otobus_konumlari (src/izmir_open_data/endpoints/eshot.py:290; matching implemented URL https://openapi.izmir.bel.tr/api/iztek/hatotobuskonumlari/{}) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/hatta-ait-otobuslerin-anlik-konum-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `415c42c7-6db7-4336-a3aa-eb5a30a32146` | Hatta Ait Otobüslerin Anlık Konum Bilgileri | API | False | [URL](https://openapi.izmir.bel.tr/api/iztek/hatotobuskonumlari/{hatNo}) | fetch_raw (HTTP response bytes); eshot.get_hat_otobus_konumlari (src/izmir_open_data/endpoints/eshot.py:290; matching implemented URL https://openapi.izmir.bel.tr/api/iztek/hatotobuskonumlari/{}) |

### 64. Hattın Durağa Yaklaşan Otobüsleri

- CKAN package: [hattin-duraga-yaklasan-otobusleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=2025ccd6-e7da-4a35-a391-8d1492c331c9) — `2025ccd6-e7da-4a35-a391-8d1492c331c9`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: eshot.get_hattin_yaklasan_otobusleri
- Generic interfaces: ckan.get_package('2025ccd6-e7da-4a35-a391-8d1492c331c9'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: eshot.get_hattin_yaklasan_otobusleri success
- Evidence: eshot.get_hattin_yaklasan_otobusleri (src/izmir_open_data/endpoints/eshot.py:272; matching implemented URL https://openapi.izmir.bel.tr/api/iztek/hattinyaklasanotobusleri/{}/{}) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/hattin-duraga-yaklasan-otobusleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `bf197dda-636e-4c3b-a392-98eba72dd2af` | Hattın Durağa Yaklaşan Otobüsleri | API | False | [URL](https://openapi.izmir.bel.tr/api/iztek/hattinyaklasanotobusleri/{hatNo}/{durakId}) | fetch_raw (HTTP response bytes); eshot.get_hattin_yaklasan_otobusleri (src/izmir_open_data/endpoints/eshot.py:272; matching implemented URL https://openapi.izmir.bel.tr/api/iztek/hattinyaklasanotobusleri/{}/{}) |

### 65. Hava Kalitesi Ölçüm Değerleri

- CKAN package: [hava-kalitesi-olcum-degerleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=9e4105fa-858f-4435-ae1f-fedca6be07dc) — `9e4105fa-858f-4435-ae1f-fedca6be07dc`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: iklim.get_gunluk_hava_kalitesi_olcumleri
- Generic interfaces: ckan.get_package('9e4105fa-858f-4435-ae1f-fedca6be07dc'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: iklim.get_gunluk_hava_kalitesi_olcumleri (src/izmir_open_data/endpoints/iklim.py:31; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cevre/havadegerleri/{}) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/hava-kalitesi-olcum-degerleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `6504d871-441f-4402-9279-975fe87fe5dc` | Tarihe Göre Hava Kalitesi Ölçüm Değerleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cevre/havadegerleri/{yyyy-MM-dd}) | fetch_raw (HTTP response bytes); iklim.get_gunluk_hava_kalitesi_olcumleri (src/izmir_open_data/endpoints/iklim.py:31; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cevre/havadegerleri/{}) |
| `fd7dbd83-9142-476e-9c07-0347b97c6271` | Hava Kalitesi Ölçüm Değerleri | CSV | True | [URL](https://openfiles.izmir.bel.tr/100187/docs/izbb-hava-kalitesi-olcum-degerleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `5bf29b2d-06ca-4fa1-95a9-5fdd3bd81ffb` | 1996 - 2005 Hava Kalitesi Ölçüm Değerleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9e4105fa-858f-4435-ae1f-fedca6be07dc/resource/5bf29b2d-06ca-4fa1-95a9-5fdd3bd81ffb/download/hava-kalitesi-olcum-degerleri_1996-2005.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `76e68790-d650-4928-9d33-a01eb6525d83` | 2006 - 2015 Hava Kalitesi Ölçüm Değerleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9e4105fa-858f-4435-ae1f-fedca6be07dc/resource/76e68790-d650-4928-9d33-a01eb6525d83/download/hava-kalitesi-olcum-degerleri_2006-2015.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 66. Hava Kalitesi Ölçüm İstasyonları Konum Verisi

- CKAN package: [hava-kalitesi-olcum-istasyonlari-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=3712094a-ded4-40cf-ac94-2102eeb73cbc) — `3712094a-ded4-40cf-ac94-2102eeb73cbc`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: iklim.get_hava_kalitesi_istasyonlari
- Generic interfaces: ckan.get_package('3712094a-ded4-40cf-ac94-2102eeb73cbc'); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: iklim.get_hava_kalitesi_istasyonlari success
- Evidence: iklim.get_hava_kalitesi_istasyonlari (src/izmir_open_data/endpoints/iklim.py:42; matching resource UUID; implemented URL https://acikveri.bizizmir.com/dataset/3712094a-ded4-40cf-ac94-2102eeb73cbc/resource/7b0edbda-350a-4240-b2c5-a4deb1b4bdfc/download/hava-kalitesi-olcum-istasyonlari.csv; compare current URL) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/hava-kalitesi-olcum-istasyonlari-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `7b0edbda-350a-4240-b2c5-a4deb1b4bdfc` | Hava Kalitesi Ölçüm İstasyonları Konum Verisi | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/3712094a-ded4-40cf-ac94-2102eeb73cbc/resource/7b0edbda-350a-4240-b2c5-a4deb1b4bdfc/download/hava-olcum-istasyonlar-konum-verisi.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); iklim.get_hava_kalitesi_istasyonlari (src/izmir_open_data/endpoints/iklim.py:42; matching resource UUID; implemented URL https://acikveri.bizizmir.com/dataset/3712094a-ded4-40cf-ac94-2102eeb73cbc/resource/7b0edbda-350a-4240-b2c5-a4deb1b4bdfc/download/hava-kalitesi-olcum-istasyonlari.csv; compare current URL) |

### 67. Havaalanları (İç ve Dış Hat)

- CKAN package: [havaalanlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=85f55730-0371-4389-a43a-383b55fd32a7) — `85f55730-0371-4389-a43a-383b55fd32a7`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tren.get_havaalani_list
- Generic interfaces: ckan.get_package('85f55730-0371-4389-a43a-383b55fd32a7'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: tren.get_havaalani_list success
- Evidence: tren.get_havaalani_list (src/izmir_open_data/endpoints/tren.py:19; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/havaalani) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/havaalanlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `59e60154-9b1c-4bfb-9626-2cc96f12e095` | havaalanları iç ve dış hat bilgisi | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/havaalani) | fetch_raw (HTTP response bytes); tren.get_havaalani_list (src/izmir_open_data/endpoints/tren.py:19; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/havaalani) |

### 68. Hayvan İçme Suyu (HİS) Göletleri

- CKAN package: [hayvan-icme-suyu-his-goletleri-calismalari-ve-projeleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=b4597b61-abba-4c5f-9314-30284305d746) — `b4597b61-abba-4c5f-9314-30284305d746`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('b4597b61-abba-4c5f-9314-30284305d746'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/hayvan-icme-suyu-his-goletleri-calismalari-ve-projeleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `277a1881-1af9-4cc0-a2ca-b809e8c2d6bb` | Yeni Hayvan İçme Suyu (HİS) Göletleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b4597b61-abba-4c5f-9314-30284305d746/resource/277a1881-1af9-4cc0-a2ca-b809e8c2d6bb/download/hisgoleti-yeni.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `61c9e052-5210-452f-82a0-03c05feb08d1` | Bakım,Onarım ve Temizlik Yapılan HİS Göletleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b4597b61-abba-4c5f-9314-30284305d746/resource/61c9e052-5210-452f-82a0-03c05feb08d1/download/bakm_onarm-temizlik-his.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 69. Hoş Geldin Bebek

- CKAN package: [hos-geldin-bebek-basvuru-listesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=0f05ed54-3430-4c07-808b-842b42100a46) — `0f05ed54-3430-4c07-808b-842b42100a46`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('0f05ed54-3430-4c07-808b-842b42100a46'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/hos-geldin-bebek-basvuru-listesi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d4391b3e-5f37-469e-8520-a5f5b9924451` | Hoş Geldin Bebek Başvuru Listesi | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/0f05ed54-3430-4c07-808b-842b42100a46/resource/d4391b3e-5f37-469e-8520-a5f5b9924451/download/hosgeldinbebek.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 70. İhtiyaç Sahiplerine Günlük Sıcak Yemek, Çorba, Pide, Kumanya ve İkramlık-Kahvaltılık Desteği

- CKAN package: [ihtiyac-sahiplerine-gunluk-sicak-yemek-corba-pide-kumanya-ve-ikramlik-kahvaltilik-destegi](https://acikveri.bizizmir.com/api/3/action/package_show?id=b62fedd8-61ce-42f4-b909-bf0d8f3b7e87) — `b62fedd8-61ce-42f4-b909-bf0d8f3b7e87`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('b62fedd8-61ce-42f4-b909-bf0d8f3b7e87'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/ihtiyac-sahiplerine-gunluk-sicak-yemek-corba-pide-kumanya-ve-ikramlik-kahvaltilik-destegi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `139e7761-e9e0-4400-b866-8185d07316c7` | Aşevleri Günlük Yardımları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b62fedd8-61ce-42f4-b909-bf0d8f3b7e87/resource/139e7761-e9e0-4400-b866-8185d07316c7/download/asevi-gunluk-yardm-.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 71. İlçe Ve Mahallelere Ait Yol Sayıları

- CKAN package: [ilce-ve-mahallelere-ait-yol-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=e90ad12e-53f5-4c56-b219-89ea43fe1144) — `e90ad12e-53f5-4c56-b219-89ea43fe1144`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e90ad12e-53f5-4c56-b219-89ea43fe1144'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/ilce-ve-mahallelere-ait-yol-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `9bfbf3cd-ab9d-4fdc-8da8-3537467138ae` | İlçe Ve Mahallelere Ait Yol Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/e90ad12e-53f5-4c56-b219-89ea43fe1144/resource/9bfbf3cd-ab9d-4fdc-8da8-3537467138ae/download/yol-bilgileri-mahalle-bazli.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 72. İlçelerde Yaşayan T.C. Vatandaşı ve Yabancı Uyruklu Nüfus  Bilgileri

- CKAN package: [ilcelerde-yasayan-t-c-vatandasi-ve-yabanci-uyruklu-nufus-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=d21d1fea-8094-43dd-9a96-c0ad2da58a37) — `d21d1fea-8094-43dd-9a96-c0ad2da58a37`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('d21d1fea-8094-43dd-9a96-c0ad2da58a37'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/ilcelerde-yasayan-t-c-vatandasi-ve-yabanci-uyruklu-nufus-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c6fb61b5-7a71-4157-b769-be7efa0f4f2f` | İzmir İlçeleri Yerli ve Yabancı Nüfus Bilgileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/d21d1fea-8094-43dd-9a96-c0ad2da58a37/resource/c6fb61b5-7a71-4157-b769-be7efa0f4f2f/download/ilceler-yerli-yabanci-nufus.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `0b62e11b-e6d7-4963-b3d7-9cd415c4b448` | İzmir İlçeleri Yerli ve Yabancı Nüfus Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/d21d1fea-8094-43dd-9a96-c0ad2da58a37/resource/0b62e11b-e6d7-4963-b3d7-9cd415c4b448/download/ilceler-yerli-yabanci-nufus.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 73. İlçelere ait Bina Kat Sayıları

- CKAN package: [ilcelere-ait-bina-kat-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=92eab20d-234a-4aba-aec6-f8f6925568d9) — `92eab20d-234a-4aba-aec6-f8f6925568d9`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('92eab20d-234a-4aba-aec6-f8f6925568d9'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `add93bea-aa93-4f95-8e0f-2428efea5196` | İlcelere ait Bina Bazlı Kat Sayıları Verisi | XLS | True | [URL](https://acikveri.bizizmir.com/dataset/92eab20d-234a-4aba-aec6-f8f6925568d9/resource/add93bea-aa93-4f95-8e0f-2428efea5196/download/ilcelere-ait-bina-bazl-kat-saylar-verisi.xls) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 74. İlçelere Ait Mahalle Bazlı Bina Sayıları

- CKAN package: [ilcelere-ait-mahalle-bazli-bina-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=0b01d2a8-47de-40bf-8a48-17d33adbe2a6) — `0b01d2a8-47de-40bf-8a48-17d33adbe2a6`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('0b01d2a8-47de-40bf-8a48-17d33adbe2a6'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/ilcelere-ait-mahalle-bazli-bina-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `54af6862-2d36-48d0-838f-a42133e8b943` | İlçelere Ait Mahalle Bazlı Bina Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/0b01d2a8-47de-40bf-8a48-17d33adbe2a6/resource/54af6862-2d36-48d0-838f-a42133e8b943/download/bina-sayilari-mahalle-bazli.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 75. İlçelere Göre Okuma Yazma Oranları

- CKAN package: [ilcelere-gore-okuma-yazma-oranlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=2f47cc3d-fd05-404f-86d0-806d1ac1ec78) — `2f47cc3d-fd05-404f-86d0-806d1ac1ec78`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('2f47cc3d-fd05-404f-86d0-806d1ac1ec78'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/ilcelere-gore-okuma-yazma-oranlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d488da91-de98-4497-8dde-65e351178c89` | İlçelerin Okuma Yazma Durumları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/2f47cc3d-fd05-404f-86d0-806d1ac1ec78/resource/d488da91-de98-4497-8dde-65e351178c89/download/ilceler-okuma-yazma-durumlari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `311f5197-bb50-4cf0-bcc9-c5e15b1d776e` | İlçelerin Okuma Yazma Durumları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/2f47cc3d-fd05-404f-86d0-806d1ac1ec78/resource/311f5197-bb50-4cf0-bcc9-c5e15b1d776e/download/ilceler-okuma-yazma-durumlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 76. İlk Abonelik Gerçekleşme Süreleri

- CKAN package: [ilk-abonelik-gerceklesme-sureleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=52e081e2-1f25-461c-b958-06d5fc0f93aa) — `52e081e2-1f25-461c-b958-06d5fc0f93aa`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('52e081e2-1f25-461c-b958-06d5fc0f93aa'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (35132 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `da962f89-0ce3-4527-af1b-e99cf56b2826` | İlk Abonelik Gerçekleşme Süreleri | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsu/ilk-abonelik-listesi) | fetch_raw (HTTP response bytes) |

### 77. İlk Abonelik Su ve Kanal Bağlama Gerçekleşme Süreleri

- CKAN package: [ilk-abonelik-su-ve-kanal-baglama-gerceklesme-sureleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=b49057a0-92ea-445f-8013-280ee86c218a) — `b49057a0-92ea-445f-8013-280ee86c218a`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('b49057a0-92ea-445f-8013-280ee86c218a'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/ilk-abonelik-su-ve-kanal-baglama-gerceklesme-sureleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `56ff9ac3-cddd-407c-8794-bb0c541bfdf4` | İlk Abonelik Su Bağlama Gerçekleşme Süreleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/b49057a0-92ea-445f-8013-280ee86c218a/resource/56ff9ac3-cddd-407c-8794-bb0c541bfdf4/download/su-baglama-sureleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `9d20e2da-ec83-4156-9a76-275447b803c5` | İlk Abonelik Su Bağlama Gerçekleşme Süreleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b49057a0-92ea-445f-8013-280ee86c218a/resource/9d20e2da-ec83-4156-9a76-275447b803c5/download/su-baglama-sureleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `03e0e689-e9c0-4c7f-a42a-a95f38941741` | İlk Abonelik Kanal Bağlama Gerçekleşme Süreleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/b49057a0-92ea-445f-8013-280ee86c218a/resource/03e0e689-e9c0-4c7f-a42a-a95f38941741/download/kanal-baglama-sureleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `2801d8d7-cf42-43bb-b1b5-7727b700ef8d` | İlk Abonelik Kanal Bağlama Gerçekleşme Süreleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b49057a0-92ea-445f-8013-280ee86c218a/resource/2801d8d7-cf42-43bb-b1b5-7727b700ef8d/download/kanal-baglama-sureleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 78. İlk Kanal Abonelik Gerçekleşme Süreleri

- CKAN package: [ilk-kanal-abonelik-gerceklesme-sureleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=087d1ef3-b330-4052-9ab9-ed71c49349b9) — `087d1ef3-b330-4052-9ab9-ed71c49349b9`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('087d1ef3-b330-4052-9ab9-ed71c49349b9'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (35117 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `4716be63-88e9-4511-983d-2c966d389b1f` | İlk Kanal Abonelik Gerçekleşme Süreleri | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsu/kanal-abonelik-listesi) | fetch_raw (HTTP response bytes) |

### 79. İlköğretim Öğrencilerine Yapılan Yardımlar

- CKAN package: [ilkogretim-ogrencilerine-yapilan-yardimlar](https://acikveri.bizizmir.com/api/3/action/package_show?id=8623df3c-cf50-4d19-8c49-8e2a9d031ee8) — `8623df3c-cf50-4d19-8c49-8e2a9d031ee8`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('8623df3c-cf50-4d19-8c49-8e2a9d031ee8'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/ilkogretim-ogrencilerine-yapilan-yardimlar

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c375393e-9504-4548-b6f8-7f8b2eed4a53` | Okullara Yapılan Yardımlar | CSV | True | [URL](https://openfiles.izmir.bel.tr/100452/docs/izbb-sosyal-yardim-okul.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `30038079-383d-485f-9bdc-2a154b90e105` | Okullara Yapılan Yardımlar | XLSX | True | [URL](https://openfiles.izmir.bel.tr/100452/docs/izbb-sosyal-yardim-okul.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 80. İmalat Sanayi İhracatı

- CKAN package: [imalat-sanayi-ihracati](https://acikveri.bizizmir.com/api/3/action/package_show?id=d5d70f9e-6866-492f-a30d-ebf74b2fea91) — `d5d70f9e-6866-492f-a30d-ebf74b2fea91`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('d5d70f9e-6866-492f-a30d-ebf74b2fea91'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/imalat-sanayi-ihracati

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `6b004db6-62d9-41f9-b51d-6f0d961e80a2` | İmalat Sanayi İhracatı Dağılımları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/d5d70f9e-6866-492f-a30d-ebf74b2fea91/resource/6b004db6-62d9-41f9-b51d-6f0d961e80a2/download/yillara-gore-imalat-sanayi-ihracati.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `70e6a720-6467-42c6-bd6e-5b558f4f21e2` | İmalat Sanayi İhracatı Dağılımları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/d5d70f9e-6866-492f-a30d-ebf74b2fea91/resource/70e6a720-6467-42c6-bd6e-5b558f4f21e2/download/yillara-gore-imalat-sanayi-ihracati.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 81. İmalat Sanayi İthalatı

- CKAN package: [imalat-sanayi-ithalati](https://acikveri.bizizmir.com/api/3/action/package_show?id=f508ace1-0dc6-4077-bcf5-f62ec5f619bd) — `f508ace1-0dc6-4077-bcf5-f62ec5f619bd`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f508ace1-0dc6-4077-bcf5-f62ec5f619bd'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/imalat-sanayi-ithalati

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `76ee91fb-3f3a-4a83-b24a-6c41a7fbeb56` | İmalat Sanayi İthalatı Dağılımları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/f508ace1-0dc6-4077-bcf5-f62ec5f619bd/resource/76ee91fb-3f3a-4a83-b24a-6c41a7fbeb56/download/yillara-gore-imalatsanayi-ithalati.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `245c1516-c342-4e75-a199-cd0624f10cdd` | İmalat Sanayi İthalatı Dağılımları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f508ace1-0dc6-4077-bcf5-f62ec5f619bd/resource/245c1516-c342-4e75-a199-cd0624f10cdd/download/yillara-gore-imalatsanayi-ithalati.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 82. İnşaat Atıkları Depolama Tesisleri

- CKAN package: [insaat-atiklari-depolama-tesisleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=5d01cce3-548d-4e6a-bbee-21dbd11fdfd7) — `5d01cce3-548d-4e6a-bbee-21dbd11fdfd7`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('5d01cce3-548d-4e6a-bbee-21dbd11fdfd7'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/insaat-atiklari-depolama-tesisleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a9c299dd-1cea-4ef4-ae49-4d5c18ad357a` | İnşaat Atıkları Depolama Tesisleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/5d01cce3-548d-4e6a-bbee-21dbd11fdfd7/resource/a9c299dd-1cea-4ef4-ae49-4d5c18ad357a/download/insaat-atikleri-depolama-tesisleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 83. Işıklı Şehir Yönlendirme Panoları

- CKAN package: [isikli-sehir-yonlendirme-panolari](https://acikveri.bizizmir.com/api/3/action/package_show?id=79742f01-18dc-451e-bfdf-c82cc2bb3cc0) — `79742f01-18dc-451e-bfdf-c82cc2bb3cc0`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izum.get_vms_panolari
- Generic interfaces: ckan.get_package('79742f01-18dc-451e-bfdf-c82cc2bb3cc0'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: izum.get_vms_panolari (src/izmir_open_data/endpoints/izum.py:37; matching active CKAN resource UUID) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/isikli-sehir-yonlendirme-panolari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c1bcea54-bdf6-417f-b807-6d695afed56f` | VMS Bilgileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/79742f01-18dc-451e-bfdf-c82cc2bb3cc0/resource/c1bcea54-bdf6-417f-b807-6d695afed56f/download/vms-bilgileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes); izum.get_vms_panolari (src/izmir_open_data/endpoints/izum.py:37; matching active CKAN resource UUID) |
| `418cb635-7f6b-4718-8143-8e26865634b0` | VMS Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/79742f01-18dc-451e-bfdf-c82cc2bb3cc0/resource/418cb635-7f6b-4718-8143-8e26865634b0/download/vms-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 84. İstihdam Edilenlerin Sektörel Dağılımları

- CKAN package: [istihdam-edilenlerin-sektorel-dagilimlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=cc6bfbc6-e749-46e6-bb69-24b894a5e457) — `cc6bfbc6-e749-46e6-bb69-24b894a5e457`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('cc6bfbc6-e749-46e6-bb69-24b894a5e457'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/istihdam-edilenlerin-sektorel-dagilimlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c286644c-914c-4438-a449-ff60823383b0` | İstihdam'ın Sektörel Dağılımı | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/cc6bfbc6-e749-46e6-bb69-24b894a5e457/resource/c286644c-914c-4438-a449-ff60823383b0/download/istihdam-edilenlerin-sektorel-dagilimlari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `63520d08-9ac4-409c-8e39-5282d060aa30` | İstihdam'ın Sektörel Dağılımı | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/cc6bfbc6-e749-46e6-bb69-24b894a5e457/resource/63520d08-9ac4-409c-8e39-5282d060aa30/download/istihdam-edilenlerin-sektorel-dagilimlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 85. İtfaiye Acil Müdahale Sayıları

- CKAN package: [itfaiye-acil-mudahale-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=aefc92b5-53b1-4013-97ba-6714886a31d0) — `aefc92b5-53b1-4013-97ba-6714886a31d0`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: itfaiye.dump_acil_mudahale; itfaiye.get_acil_mudahale_istatistigi
- Generic interfaces: ckan.get_package('aefc92b5-53b1-4013-97ba-6714886a31d0'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: itfaiye.get_acil_mudahale_istatistigi (src/izmir_open_data/endpoints/itfaiye.py:18; matching active CKAN resource UUID) | itfaiye.dump_acil_mudahale (src/izmir_open_data/endpoints/itfaiye.py:62; matching active CKAN resource UUID) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/itfaiye-acil-mudahale-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `4b7a8da1-94ed-487f-8b7a-e13d40a5cd33` | İtfaiye Acil Müdahale İstatistiği | CSV | True | [URL](https://openfiles.izmir.bel.tr/100334/docs/izbb-itfaiye-acil-mudahale-sayilari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); itfaiye.get_acil_mudahale_istatistigi (src/izmir_open_data/endpoints/itfaiye.py:18; matching active CKAN resource UUID); itfaiye.dump_acil_mudahale (src/izmir_open_data/endpoints/itfaiye.py:62; matching active CKAN resource UUID) |
| `9bead673-1c1d-458a-b099-347e32e0c12b` | İtfaiye Acil Müdahale İstatistiği | XLSX | True | [URL](https://openfiles.izmir.bel.tr/100334/docs/izbb-itfaiye-acil-mudahale-sayilari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 86. İtfaiye Eğitim Hizmetleri

- CKAN package: [itfaiye-egitim-hizmetleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=b828ec1e-c8c8-4746-aa6d-3b960c3be7f5) — `b828ec1e-c8c8-4746-aa6d-3b960c3be7f5`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: itfaiye.dump_egitim_hizmetleri; itfaiye.get_egitim_hizmetleri
- Generic interfaces: ckan.get_package('b828ec1e-c8c8-4746-aa6d-3b960c3be7f5'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: itfaiye.get_egitim_hizmetleri (src/izmir_open_data/endpoints/itfaiye.py:40; matching active CKAN resource UUID) | itfaiye.dump_egitim_hizmetleri (src/izmir_open_data/endpoints/itfaiye.py:66; matching active CKAN resource UUID) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/itfaiye-egitim-hizmetleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `db592f6e-4694-470f-be03-64444fc0bb88` | Eğitim Hizmet Sayıları | CSV | True | [URL](https://openfiles.izmir.bel.tr/103959/docs/izbb-itfaiye-egitim-sayilari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); itfaiye.get_egitim_hizmetleri (src/izmir_open_data/endpoints/itfaiye.py:40; matching active CKAN resource UUID); itfaiye.dump_egitim_hizmetleri (src/izmir_open_data/endpoints/itfaiye.py:66; matching active CKAN resource UUID) |
| `673be4f1-0f7c-4083-9616-1b14bf52bd71` | Eğitim Hizmet Sayıları | XLSX | False | [URL](https://openfiles.izmir.bel.tr/103959/docs/izbb-itfaiye-egitim-sayilari.xlsx) | fetch_raw (HTTP response bytes) |

### 87. İtfaiye Grupları

- CKAN package: [itfaiye-gruplari](https://acikveri.bizizmir.com/api/3/action/package_show?id=39367d8b-eaf7-46cb-a507-58e2c566aa4b) — `39367d8b-eaf7-46cb-a507-58e2c566aa4b`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: itfaiye.get_gruplar; kamu.get_itfaiye_gruplari_list
- Generic interfaces: ckan.get_package('39367d8b-eaf7-46cb-a507-58e2c566aa4b'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: itfaiye.get_gruplar success
- Evidence: itfaiye.get_gruplar (src/izmir_open_data/endpoints/itfaiye.py:14; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/itfaiyegruplari) | kamu.get_itfaiye_gruplari_list (src/izmir_open_data/endpoints/kamu.py:66; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/itfaiyegruplari) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/itfaiye-gruplari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c2962e72-cb64-45e9-8ca2-7d753dc64f8f` | İtfaiye Grupları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/itfaiyegruplari) | fetch_raw (HTTP response bytes); itfaiye.get_gruplar (src/izmir_open_data/endpoints/itfaiye.py:14; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/itfaiyegruplari); kamu.get_itfaiye_gruplari_list (src/izmir_open_data/endpoints/kamu.py:66; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/itfaiyegruplari) |

### 88. İZBAN(Banliyö) Fiyat Tarifesi

- CKAN package: [izban-banliyo-fiyat-tarifesi-servisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=7067da5c-54cf-4c42-857d-9f9597508085) — `7067da5c-54cf-4c42-857d-9f9597508085`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izban.get_tarife
- Generic interfaces: ckan.get_package('7067da5c-54cf-4c42-857d-9f9597508085'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: izban.get_tarife success; raw: GET 200 (356 response bytes)
- Evidence: izban.get_tarife (src/izmir_open_data/endpoints/izban.py:53; matching implemented URL https://openapi.izmir.bel.tr/api/izban/tutarhesaplama/{}/{}/{}/{}) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izban-banliyo-fiyat-tarifesi-servisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `401e785e-2220-4e5e-9a82-2a11818d93d0` | Banliyö Fiyat Tarifesi | API | False | [URL](https://openapi.izmir.bel.tr/api/izban/tutarhesaplama/{BinisIstasyonuId}/{InisIstasyonuId}/{Aktarma}/{httMi}) | fetch_raw (HTTP response bytes); izban.get_tarife (src/izmir_open_data/endpoints/izban.py:53; matching implemented URL https://openapi.izmir.bel.tr/api/izban/tutarhesaplama/{}/{}/{}/{}) |

### 89. İZBAN(Banliyö) Hareket Saatleri

- CKAN package: [izban-banliyo-hareket-saatleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=6c584d21-b813-43f5-a6a6-9872b754ca5e) — `6c584d21-b813-43f5-a6a6-9872b754ca5e`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('6c584d21-b813-43f5-a6a6-9872b754ca5e'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (7021 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: izban.get_hareket_saatleri (src/izmir_open_data/endpoints/izban.py:79; implemented targets: https://openapi.izmir.bel.tr/api/sefersaatleri/{}/{}; no current resource URL/active UUID match)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/izban-banliyo-hareket-saatleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `b27fa22f-4d67-407e-81b2-6e1e96baf2a0` | Banliyö Hareket Saatleri | API | False | [URL](https://openapi.izmir.bel.tr/api/izban/sefersaatleri/{kalkisIstasyonId}/{varisIstasyonId}) | fetch_raw (HTTP response bytes) |

### 90. İZBAN(Banliyö) Elektrik Tüketimi

- CKAN package: [izban-elektrik-tuketimi](https://acikveri.bizizmir.com/api/3/action/package_show?id=363505bb-59cf-402c-b075-ed4fff917994) — `363505bb-59cf-402c-b075-ed4fff917994`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('363505bb-59cf-402c-b075-ed4fff917994'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izban-elektrik-tuketimi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c948716e-368a-4c68-a325-d59c13c74e8e` | İzban Elektrik Tüketimi | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/363505bb-59cf-402c-b075-ed4fff917994/resource/c948716e-368a-4c68-a325-d59c13c74e8e/download/izban_elektrik_tuketimi.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `699d5c26-93e7-499f-b528-3da630a3965b` | İzban Elektrik Tüketimi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/363505bb-59cf-402c-b075-ed4fff917994/resource/699d5c26-93e7-499f-b528-3da630a3965b/download/izban-elektrik-tuketimi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 91. İZBAN (Banliyö) İstasyonları

- CKAN package: [izban-istasyonlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=e3854620-a776-47d4-a63c-9180fc1d4e9e) — `e3854620-a776-47d4-a63c-9180fc1d4e9e`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izban.get_istasyon_list
- Generic interfaces: ckan.get_package('e3854620-a776-47d4-a63c-9180fc1d4e9e'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: izban.get_istasyon_list (src/izmir_open_data/endpoints/izban.py:71; matching implemented URL https://openapi.izmir.bel.tr/api/izban/istasyonlar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izban-istasyonlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `5f16bc81-972c-4be3-ae8f-1c5e95834c8d` | Banliyö İstasyonları | API | False | [URL](https://openapi.izmir.bel.tr/api/izban/istasyonlar) | fetch_raw (HTTP response bytes); izban.get_istasyon_list (src/izmir_open_data/endpoints/izban.py:71; matching implemented URL https://openapi.izmir.bel.tr/api/izban/istasyonlar) |
| `0187172e-45e1-465f-bb0c-1c4f2c75eed3` | Banliyö İstasyonları | JSON | False | [URL](https://acikveri.bizizmir.com/dataset/e3854620-a776-47d4-a63c-9180fc1d4e9e/resource/0187172e-45e1-465f-bb0c-1c4f2c75eed3/download/izban-istasyonlar.json) | fetch_raw (HTTP response bytes) |
| `5d8f0495-e7ff-42cd-91bd-ff127c980bd0` | Banliyö İstasyonları | GeoJSON | False | [URL](https://acikveri.bizizmir.com/dataset/e3854620-a776-47d4-a63c-9180fc1d4e9e/resource/5d8f0495-e7ff-42cd-91bd-ff127c980bd0/download/izban.geojson) | fetch_raw (HTTP response bytes) |
| `df6ec7bf-5e75-4f89-9d60-e8da7319517c` | Banliyö İstasyonları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/e3854620-a776-47d4-a63c-9180fc1d4e9e/resource/df6ec7bf-5e75-4f89-9d60-e8da7319517c/download/izban-istasyonlar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 92. İzmir Büyükşehir Belediyesi Hizmet Noktaları

- CKAN package: [izbb-hizmet-noktalari](https://acikveri.bizizmir.com/api/3/action/package_show?id=101cfd8c-1ec4-41e8-9791-eb9c9c4520cb) — `101cfd8c-1ec4-41e8-9791-eb9c9c4520cb`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: hizmet.get_hizmet_nokta_list
- Generic interfaces: ckan.get_package('101cfd8c-1ec4-41e8-9791-eb9c9c4520cb'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: hizmet.get_hizmet_nokta_list success
- Evidence: hizmet.get_hizmet_nokta_list (src/izmir_open_data/endpoints/hizmet.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/izbbhizmetnoktalari) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izbb-hizmet-noktalari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `bd105d40-b960-4795-8d66-5a06a849308a` | İzBB Hizmet Noktaları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/izbbhizmetnoktalari) | fetch_raw (HTTP response bytes); hizmet.get_hizmet_nokta_list (src/izmir_open_data/endpoints/hizmet.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/izbbhizmetnoktalari) |

### 93. Vapur İskeleleri

- CKAN package: [izdeniz-vapur-iskeleleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=4eefe2dd-2d67-4e78-889e-61b4d6258e9f) — `4eefe2dd-2d67-4e78-889e-61b4d6258e9f`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: vapur.get_iskele_list
- Generic interfaces: ckan.get_package('4eefe2dd-2d67-4e78-889e-61b4d6258e9f'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: vapur.get_iskele_list (src/izmir_open_data/endpoints/vapur.py:117; matching implemented URL https://openapi.izmir.bel.tr/api/izdeniz/iskeleler) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/izdeniz-vapur-iskeleleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `3d6a72b9-0053-4049-9630-f5acf64f1fbb` | Vapur İskeleleri | API | False | [URL](https://openapi.izmir.bel.tr/api/izdeniz/iskeleler) | fetch_raw (HTTP response bytes); vapur.get_iskele_list (src/izmir_open_data/endpoints/vapur.py:117; matching implemented URL https://openapi.izmir.bel.tr/api/izdeniz/iskeleler) |
| `9e4097db-40a3-434f-adb3-ddbba72a931c` | Vapur İskeleleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/4eefe2dd-2d67-4e78-889e-61b4d6258e9f/resource/9e4097db-40a3-434f-adb3-ddbba72a931c/download/izdeniz-vapur-iskeleleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `ca8667cb-3d73-4a7f-bbbc-3da1ad47419a` | Ayrıntılı İskele Bilgileri | XLS | True | [URL](https://acikveri.bizizmir.com/dataset/4eefe2dd-2d67-4e78-889e-61b4d6258e9f/resource/ca8667cb-3d73-4a7f-bbbc-3da1ad47419a/download/iskele-detay.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `0bacfaae-6ce7-4055-a48a-adcbc37cfaf8` |  Ayrıntılı İskele Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/4eefe2dd-2d67-4e78-889e-61b4d6258e9f/resource/0bacfaae-6ce7-4055-a48a-adcbc37cfaf8/download/iskele-detay.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 94. Vapur Teknik ve Kullanım Özellikleri

- CKAN package: [izdeniz-vapurlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=87b38b23-4f73-4650-9d96-c72ad6ee73e3) — `87b38b23-4f73-4650-9d96-c72ad6ee73e3`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: vapur.get_detay_list
- Generic interfaces: ckan.get_package('87b38b23-4f73-4650-9d96-c72ad6ee73e3'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: vapur.get_detay_list (src/izmir_open_data/endpoints/vapur.py:124; matching implemented URL https://acikveri.bizizmir.com/dataset/87b38b23-4f73-4650-9d96-c72ad6ee73e3/resource/e6d7425a-694c-4f39-b452-4aade132635c/download/vapurdetay.csv) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/izdeniz-vapurlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `e6d7425a-694c-4f39-b452-4aade132635c` |  Vapur Özellikleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/87b38b23-4f73-4650-9d96-c72ad6ee73e3/resource/e6d7425a-694c-4f39-b452-4aade132635c/download/vapurdetay.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); vapur.get_detay_list (src/izmir_open_data/endpoints/vapur.py:124; matching implemented URL https://acikveri.bizizmir.com/dataset/87b38b23-4f73-4650-9d96-c72ad6ee73e3/resource/e6d7425a-694c-4f39-b452-4aade132635c/download/vapurdetay.csv) |
| `646fb9ea-3e34-40b8-bbef-fa727b527960` | Vapur Özellikleri | XLS | True | [URL](https://acikveri.bizizmir.com/dataset/87b38b23-4f73-4650-9d96-c72ad6ee73e3/resource/646fb9ea-3e34-40b8-bbef-fa727b527960/download/vapurdetay.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 95. İzelman Anaokulları Konum Verisi

- CKAN package: [izelman-anaokullari-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=4e1cc3b7-03f8-4c7c-a09b-6e6e4633c78e) — `4e1cc3b7-03f8-4c7c-a09b-6e6e4633c78e`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('4e1cc3b7-03f8-4c7c-a09b-6e6e4633c78e'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izelman-anaokullari-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `e4662b9c-f530-43f9-a239-e9d40bf3c560` | İzelman Anaokulları Konum Verisi | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/4e1cc3b7-03f8-4c7c-a09b-6e6e4633c78e/resource/e4662b9c-f530-43f9-a239-e9d40bf3c560/download/izelman-anaokullari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `7819245d-13b4-4b7d-bf36-43c0d37a9942` | İzelman Anaokulları Konum Verisi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/4e1cc3b7-03f8-4c7c-a09b-6e6e4633c78e/resource/7819245d-13b4-4b7d-bf36-43c0d37a9942/download/izelman-anaokullari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 96. İzelman Kitap Kafe Konum Verisi

- CKAN package: [izelman-kitap-kafe-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=f6392878-b63a-40b3-849c-8ca6895eb3ac) — `f6392878-b63a-40b3-849c-8ca6895eb3ac`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f6392878-b63a-40b3-849c-8ca6895eb3ac'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: http://acikveri.bizizmir.com/dataset/izelman-kitap-kafe-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `2dab4500-fa5f-4f51-bc06-0968c12daeec` | İzelman Kitap Kafe Konum Verisi | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f6392878-b63a-40b3-849c-8ca6895eb3ac/resource/2dab4500-fa5f-4f51-bc06-0968c12daeec/download/izelman-kitap-kafe.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `abdba65e-b858-469f-91ea-6ecfc567e1a1` | İzelman Kitap Kafe Konum Verisi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/f6392878-b63a-40b3-849c-8ca6895eb3ac/resource/abdba65e-b858-469f-91ea-6ecfc567e1a1/download/izelman-kitap-kafe-konum-verisi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 97. İzelman Otoparkları Lokasyon, Kapasite ve Çalışma Saati Verisi

- CKAN package: [izelman-otopark-lokasyon-kapasite-ve-calisma-saati-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=bbd99177-529e-401a-85b1-9d369dae0148) — `bbd99177-529e-401a-85b1-9d369dae0148`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('bbd99177-529e-401a-85b1-9d369dae0148'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izelman-otopark-lokasyon-kapasite-ve-calisma-saati-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a982c5d9-931d-4a75-a61d-23127d8ddad2` | Yol Kenarı Otoparklar | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/bbd99177-529e-401a-85b1-9d369dae0148/resource/a982c5d9-931d-4a75-a61d-23127d8ddad2/download/izelman-yol-kenari-otoparklar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `6ad4ad67-5923-49ec-8725-3f44f6f72aec` | Kapalı Alan Otoparklar | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/bbd99177-529e-401a-85b1-9d369dae0148/resource/6ad4ad67-5923-49ec-8725-3f44f6f72aec/download/izelman-kapalialan-otoparklar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `959c08c4-3e62-4e20-9e45-c334b0df31b1` | Yol Kenarı Dışındaki Açık Alan Otoparklar | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/bbd99177-529e-401a-85b1-9d369dae0148/resource/959c08c4-3e62-4e20-9e45-c334b0df31b1/download/izelman-yolkenari-disinda-acikalan-otoparklar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `22cf1829-b59b-4366-9169-8542f39de992` | Mustafa Kemal Sahil Bulvarı Bariyerli Abone Otoparkları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/bbd99177-529e-401a-85b1-9d369dae0148/resource/22cf1829-b59b-4366-9169-8542f39de992/download/izelman-aboneli-otopark.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 98. İZMAR Ürünler ve Fiyat Bilgileri

- CKAN package: [izmar-urunler-ve-fiyat-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=e30e6587-6abf-4275-a3d8-a5e1e32275be) — `e30e6587-6abf-4275-a3d8-a5e1e32275be`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e30e6587-6abf-4275-a3d8-a5e1e32275be'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: izmar Ürünler ve Fiyat Listesi.xlsx

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d243f67a-73bb-4915-a6a4-355c294fc38d` | izmar-urunler-ve-fiyat-listesi.xlsx | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/e30e6587-6abf-4275-a3d8-a5e1e32275be/resource/d243f67a-73bb-4915-a6a4-355c294fc38d/download/fiyat-listesi-06.04.2026-2-2-1-1-1-3.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 99. İzmir Akıllı Ulaşım Rehberi Mobil Uygulaması

- CKAN package: [izmir-akilli-ulasim-rehberi-mobil-uygulamasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=fba9c5f4-cf10-412d-af2d-84dfa1b7d8d7) — `fba9c5f4-cf10-412d-af2d-84dfa1b7d8d7`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('fba9c5f4-cf10-412d-af2d-84dfa1b7d8d7'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://play.google.com/store/apps/details?id=com.mertadsay.izmirulasim

### 100. İZBAN(Banliyö) Duraklar Arası Mesafeler

- CKAN package: [izmir-banliyo-izban-duraklar-arasi-mesafeler](https://acikveri.bizizmir.com/api/3/action/package_show?id=c40b5759-9394-41b0-a479-0e7c53e18072) — `c40b5759-9394-41b0-a479-0e7c53e18072`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izban.get_durak_mesafeleri
- Generic interfaces: ckan.get_package('c40b5759-9394-41b0-a479-0e7c53e18072'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: izban.get_durak_mesafeleri (src/izmir_open_data/endpoints/izban.py:102; matching implemented URL https://acikveri.bizizmir.com/dataset/c40b5759-9394-41b0-a479-0e7c53e18072/resource/53ff5f4b-c514-43aa-a4cd-4a12e03976e1/download/izban-duraklar-arasi-mesafe.csv) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-banliyo-izban-duraklar-arasi-mesafeler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `53ff5f4b-c514-43aa-a4cd-4a12e03976e1` | İzmir Banliyö(İzban) Durak Mesafeleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/c40b5759-9394-41b0-a479-0e7c53e18072/resource/53ff5f4b-c514-43aa-a4cd-4a12e03976e1/download/izban-duraklar-arasi-mesafe.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); izban.get_durak_mesafeleri (src/izmir_open_data/endpoints/izban.py:102; matching implemented URL https://acikveri.bizizmir.com/dataset/c40b5759-9394-41b0-a479-0e7c53e18072/resource/53ff5f4b-c514-43aa-a4cd-4a12e03976e1/download/izban-duraklar-arasi-mesafe.csv) |

### 101. İzmir Büyükşehir Belediye Başkanlığının Hissedarı Olduğu Şirketlerin Bilgileri

- CKAN package: [izmir-buyuksehir-belediye-baskanliginin-hissedari-oldugu-sirketlerin-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=5e29bc9b-cd3c-4e86-b2f7-b90a766b4b6f) — `5e29bc9b-cd3c-4e86-b2f7-b90a766b4b6f`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('5e29bc9b-cd3c-4e86-b2f7-b90a766b4b6f'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: http://acikveri.bizizmir.com/dataset/izmir-buyuksehir-belediye-baskanliginin-hissedari-oldugu-sirketlerin-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `8b334946-7fcd-4950-9b7a-c84feb87c96b` | Şirket Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/5e29bc9b-cd3c-4e86-b2f7-b90a766b4b6f/resource/8b334946-7fcd-4950-9b7a-c84feb87c96b/download/izbb-sirket-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 102. İzmir Büyükşehir Belediyesi Kütüphaneleri Bilgileri

- CKAN package: [izmir-buyuksehir-belediyesi-kutuphaneleri-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=bae6c5ba-1112-470b-9bd5-b3f0eb623b38) — `bae6c5ba-1112-470b-9bd5-b3f0eb623b38`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('bae6c5ba-1112-470b-9bd5-b3f0eb623b38'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/izmir-buyuksehir-belediyesi-kutuphaneleri-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `0c1b15b9-3f52-4437-bc16-56d366045ef5` | Kütüphanelerin Adres, Çalışma Gün ve Saatleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/bae6c5ba-1112-470b-9bd5-b3f0eb623b38/resource/0c1b15b9-3f52-4437-bc16-56d366045ef5/download/kutuphane-lokasyon-calsmagun-saatler-guncel.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `f0099729-b16d-486a-ab82-024b6832a808` | Kütüphanelerin Adres, Çalışma Gün ve Saatleri | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/bae6c5ba-1112-470b-9bd5-b3f0eb623b38/resource/f0099729-b16d-486a-ab82-024b6832a808/download/kutuphanaler_adres_bilgileri.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 103. İzmir Büyükşehir Belediyesi Mali Yılı Bütçeleri

- CKAN package: [izmir-buyuksehir-belediyesi-mali-yili-butceleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=b80a9859-fbcd-4f08-905a-712c47f6e1d7) — `b80a9859-fbcd-4f08-905a-712c47f6e1d7`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('b80a9859-fbcd-4f08-905a-712c47f6e1d7'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: HEAD 200 (HEAD response only)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-buyuksehir-belediyesi-butce-raporlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `4637a8cb-385e-478c-936d-42036166de51` | İzmir Büyükşehir Belediyesi 2010 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_09022018_024016_2010-mali-yili-butcesi.pdf) | fetch_raw (HTTP response bytes) |
| `47e6a903-27f9-46f9-a12b-0bb69b820bb4` | İzmir Büyükşehir Belediyesi 2011 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_09022018_023743_2011-yili-mali-butcesi.pdf) | fetch_raw (HTTP response bytes) |
| `d4769071-339b-4185-a895-60ee0c79f660` | İzmir Büyükşehir Belediyesi 2012 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_09022018_023506_2012-mali-yili-butcesi.pdf) | fetch_raw (HTTP response bytes) |
| `323009a2-ec7a-4a45-953d-1ef5fe6e46fa` | İzmir Büyükşehir Belediyesi 2013 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_09022018_023236_2013-mali-yili-butcesi.pdf) | fetch_raw (HTTP response bytes) |
| `dfa3afb1-1382-463e-80c2-771508da9cdf` | İzmir Büyükşehir Belediyesi 2014 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/7.4.2014%2017_02_11_2014_MaliYil_Butce.pdf) | fetch_raw (HTTP response bytes) |
| `f8e9a644-8c27-40d1-b628-250639178a16` | İzmir Büyükşehir Belediyesi 2015 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/5.1.2015%2017_42_42_ibb_2015_b%C3%BCt%C3%A7e.pdf) | fetch_raw (HTTP response bytes) |
| `7daef455-2d50-4fdc-acde-0156df8b20eb` | İzmir Büyükşehir Belediyesi 2016 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/28.12.2015%2018_02_55_2016_MaliYil_Butce.pdf) | fetch_raw (HTTP response bytes) |
| `4ad439ab-f0a0-4407-b8b6-41b7ef46455c` | İzmir Büyükşehir Belediyesi 2017 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/butce_2017_mali_yil.pdf) | fetch_raw (HTTP response bytes) |
| `c7c20679-824c-4a26-865e-4173b466cb2f` | İzmir Büyükşehir Belediyesi 2018 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_06022018_051613_2018-mali-yili-butcesi.pdf) | fetch_raw (HTTP response bytes) |
| `030708b3-0153-4585-a1c5-8224629e5425` | İzmir Büyükşehir Belediyesi 2019 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_04012019_102217_2019-mali-yili-butcesi.pdf) | fetch_raw (HTTP response bytes) |
| `e71fe878-f4fd-418c-86ff-c0c188514cf5` | İzmir Büyükşehir Belediyesi 2020 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_0122019_110212_2020-yili-mali-butcesi.pdf) | fetch_raw (HTTP response bytes) |
| `e4adbefe-78d6-427e-81f4-c4545d697d2a` | İzmir Büyükşehir Belediyesi 2021 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_24122020_112730_2021-mali-yili-butcesi_v3.pdf) | fetch_raw (HTTP response bytes) |
| `d0e4a533-982e-4863-901e-3adec584cabc` | İzmir Büyükşehir Belediyesi 2022 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_16122021_012006_2022-mali-yili-butcesi.pdf) | fetch_raw (HTTP response bytes) |
| `6a48cef7-5dbc-415e-a26e-f31ef615c3c4` | İzmir Büyükşehir Belediyesi 2023 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_28122022_030243_2023-mali-yili-butcesi-1.pdf) | fetch_raw (HTTP response bytes) |
| `43a1ab62-fe5c-4821-9276-9b7764008987` | İzmir Büyükşehir Belediyesi 2024 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_04012024_033133_2024-kitapbaski-2024_butce.pdf) | fetch_raw (HTTP response bytes) |
| `9cb391a8-89cb-4900-b626-8d4903649a00` | İzmir Büyükşehir Belediyesi 2025 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_24122024_023623_.pdf) | fetch_raw (HTTP response bytes) |
| `c64cfd5a-ea7e-4136-958f-28d048ee438c` | İzmir Büyükşehir Belediyesi 2026 Mali Yılı Bütçesi | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/9_10122025_020022_.pdf) | fetch_raw (HTTP response bytes) |

### 104. İzmir Büyükşehir Belediyesi Mali Yılı Kesin Hesapları

- CKAN package: [izmir-buyuksehir-belediyesi-mali-yili-kesin-hesaplari](https://acikveri.bizizmir.com/api/3/action/package_show?id=21777d99-ad60-4088-a59a-ed1b3e119e1c) — `21777d99-ad60-4088-a59a-ed1b3e119e1c`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('21777d99-ad60-4088-a59a-ed1b3e119e1c'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: HEAD 200 (HEAD response only)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-buyuksehir-belediyesi-mali-yili-kesin-hesaplari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `63b7aa82-4849-483c-932e-96c4ee470908` | İzmir Büyükşehir Belediyesi 2010 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/24.12.2013%2013_57_09_kesinhesap2010.pdf) | fetch_raw (HTTP response bytes) |
| `b5acfd46-32d9-45a9-bd8f-150b72f8e75c` | İzmir Büyükşehir Belediyesi 2011 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/24.12.2013%2013_58_09_2011%20KESIN%20HESAP%20TR_WEB.pdf) | fetch_raw (HTTP response bytes) |
| `991830f5-33fc-4fde-a6ff-113bd59e1140` | İzmir Büyükşehir Belediyesi 2012 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/10_22012020_043420_2012-mali-yili-kesin-hesabi.pdf) | fetch_raw (HTTP response bytes) |
| `d17cfd03-c21f-49f2-af99-9eef6bf03f2d` | İzmir Büyükşehir Belediyesi 2013 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/23.9.2014%2018_04_49_2013_KesinHesabi.pdf) | fetch_raw (HTTP response bytes) |
| `5d654203-5bf2-4903-9922-738a6a11695b` | İzmir Büyükşehir Belediyesi 2014 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/19.6.2015%2014_34_59_2014MaliYilKesinHesap.pdf) | fetch_raw (HTTP response bytes) |
| `2abeaa4c-97b2-4e9c-a52e-6d3041ce5b55` | İzmir Büyükşehir Belediyesi 2015 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/2015_MaliYilKesinHesap.pdf) | fetch_raw (HTTP response bytes) |
| `64fc06bd-960d-4bcc-b357-21545ec7e7fa` | İzmir Büyükşehir Belediyesi 2016 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/2016_MaliYilKesinHesap.pdf) | fetch_raw (HTTP response bytes) |
| `4c76d6ce-1c2a-40f6-9584-e88982961d58` | İzmir Büyükşehir Belediyesi 2017 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/10_11062018_035228_2017_mali_kesinhesap.pdf) | fetch_raw (HTTP response bytes) |
| `daba9db9-b250-4154-a219-f50968dffd16` | İzmir Büyükşehir Belediyesi 2018 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/10_25062018_104053_2018-mali-hesap-kesim.pdf) | fetch_raw (HTTP response bytes) |
| `cf71f274-7ea0-4f74-914e-0d5f3216be8e` | İzmir Büyükşehir Belediyesi 2019 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/10_21082020_110746_2019-mali-yili-kesin-hesap.pdf) | fetch_raw (HTTP response bytes) |
| `05acb246-dcbc-4b2e-b610-5dca9fe354a2` | İzmir Büyükşehir Belediyesi 2020 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/10_27072021_024031_2020-mali-yil-kesin-hesap.pdf) | fetch_raw (HTTP response bytes) |
| `36cbeaa1-0da7-4e1d-8b2e-cc1d12a39d6e` | İzmir Büyükşehir Belediyesi 2021 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/2021MaliYiliKesinHesabi_MeclisKararli.pdf) | fetch_raw (HTTP response bytes) |
| `cd4e6d0f-9815-497d-8a39-d822849cad33` | İzmir Büyükşehir Belediyesi 2022 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/2022MaliY%C4%B1l%C4%B1KesinHesab%C4%B1-T%C3%BCrk%C3%A7e.pdf) | fetch_raw (HTTP response bytes) |
| `e018f596-69eb-4f60-8bb9-c71941ba4e6a` | İzmir Büyükşehir Belediyesi 2023 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/10_10062024_015120_.pdf) | fetch_raw (HTTP response bytes) |
| `77796093-aaa7-4ff2-a61f-070bdef0e43e` | İzmir Büyükşehir Belediyesi 2024 Mali Yılı Kesin Hesap | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Dokumanlar/10_16072025_051807_.pdf) | fetch_raw (HTTP response bytes) |
| `f0cc2631-4132-4a4a-b1af-d28090a186ee` | İzmir Büyükşehir Belediyesi 2025 Mali Yılı Kesin Hesap | PDF | False | [URL](https://acikveri.bizizmir.com/dataset/21777d99-ad60-4088-a59a-ed1b3e119e1c/resource/f0cc2631-4132-4a4a-b1af-d28090a186ee/download/izmir-buyukehir-belediyesi-2025-mali-yl-kesin-hesap.pdf) | fetch_raw (HTTP response bytes) |

### 105. İzmir Büyükşehir Belediyesi Yetki Alanı Nüfusu

- CKAN package: [izmir-buyuksehir-belediyesi-yetki-alani-nufusu](https://acikveri.bizizmir.com/api/3/action/package_show?id=77526825-0479-46be-92de-098d7e370e1d) — `77526825-0479-46be-92de-098d7e370e1d`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('77526825-0479-46be-92de-098d7e370e1d'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-buyuksehir-belediyesi-yetki-alani-nufusu

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d1fca272-1bdd-43ee-a50d-27b73cca966d` | İzBB Yetki Alanı Nüfusu | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/77526825-0479-46be-92de-098d7e370e1d/resource/d1fca272-1bdd-43ee-a50d-27b73cca966d/download/buyuk-sehir-yetki-alani-nufusu.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `84dbb4e0-68e2-4ff1-a9cf-2a24edd196cc` | İzBB Yetki Alanı Nüfusu | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/77526825-0479-46be-92de-098d7e370e1d/resource/84dbb4e0-68e2-4ff1-a9cf-2a24edd196cc/download/buyuk-sehir-yetki-alani-nufusu.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 106. İzmir Büyükşehir Belediyesi Yıllık Resmi Gün Ve  Haftalık Kutlama Programları

- CKAN package: [izmir-buyuksehir-belediyesi-yillik-resmi-gun-ve-haftalik-kutlama-programlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=6cd985cb-742d-40e2-aac4-e2b5e5a67e90) — `6cd985cb-742d-40e2-aac4-e2b5e5a67e90`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('6cd985cb-742d-40e2-aac4-e2b5e5a67e90'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-buyuksehir-belediyesi-yillik-resmi-gun-ve-haftalik-kutlama-programlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `0c9f8ee6-97f8-471b-9bc4-746f976dbbdd` | Yıllık Resmi Gün Ve  Haftalık Kutlama Programları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/6cd985cb-742d-40e2-aac4-e2b5e5a67e90/resource/0c9f8ee6-97f8-471b-9bc4-746f976dbbdd/download/etkinlik-programi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `41cf0699-3413-47e1-8ea0-dc14c9d8613f` | Yıllık Resmi Gün Ve  Haftalık Kutlama Programları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/6cd985cb-742d-40e2-aac4-e2b5e5a67e90/resource/41cf0699-3413-47e1-8ea0-dc14c9d8613f/download/etkinlik-programi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 107. İzmir Büyükşehir Belediyesine Sosyal Yardım Başvuruları

- CKAN package: [izmir-buyuksehir-belediyesine-sosyal-yardim-basvurulari](https://acikveri.bizizmir.com/api/3/action/package_show?id=9e5a897e-3988-4cc1-9f16-de35adc97431) — `9e5a897e-3988-4cc1-9f16-de35adc97431`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('9e5a897e-3988-4cc1-9f16-de35adc97431'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-buyuksehir-belediyesine-sosyal-yardim-basvurulari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `04ad0a96-4931-4491-ba85-a700ac50a7df` | Sosyal Yardım Başvuruları | CSV | True | [URL](https://openfiles.izmir.bel.tr/111349/docs/izbb-sosyal-yardim-basvurulari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `f02ebd31-de8d-407f-a99b-6c3ddcbb0ada` | Sosyal Yardım Başvuruları | XLSX | True | [URL](https://openfiles.izmir.bel.tr/111349/docs/izbb-sosyal-yardim-basvurulari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `f76cd608-5bfe-4bed-8365-d998536ed260` | Başvuruların Yaş Aralığına Göre Dağılımı | CSV | False | [URL](https://openfiles.izmir.bel.tr/111349/docs/izbb-sosyal-yardim-basvurulari-yasa-gore.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `a4caa45c-a062-4d77-a74b-0bf0e7cb9b5a` | Başvuruların Yaş Aralığına Göre Dağılımı | XLSX | True | [URL](https://openfiles.izmir.bel.tr/111349/docs/sizbb-sosyal-yardim-basvurulari-yasa-gore.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 108. İzmir Büyükşehir Belediyesine Yapılan Staj Başvuruları

- CKAN package: [izmir-buyuksehir-belediyesine-yapilan-staj-basvurulari](https://acikveri.bizizmir.com/api/3/action/package_show?id=c3ef8e1c-09b1-43cf-a789-7783d44f6e18) — `c3ef8e1c-09b1-43cf-a789-7783d44f6e18`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('c3ef8e1c-09b1-43cf-a789-7783d44f6e18'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-buyuksehir-belediyesine-yapilan-staj-basvurulari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `08d598bc-0ca1-42be-bbc3-be5a816528a7` | Staj Başvuruları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/c3ef8e1c-09b1-43cf-a789-7783d44f6e18/resource/08d598bc-0ca1-42be-bbc3-be5a816528a7/download/izbb-staj-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `6bf258e9-6a65-4a0e-b954-f202e3570ee4` | Staj Başvuruları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/c3ef8e1c-09b1-43cf-a789-7783d44f6e18/resource/6bf258e9-6a65-4a0e-b954-f202e3570ee4/download/izbb-staj-bilgileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `95e60343-a4ec-47ce-b474-7d932660107a` | Staj Başvurları | api | False | [URL](https://acikveriwapi.izmir.bel.tr/IzBel/StajBasvuruIstatistikleriniGetir) | fetch_raw (HTTP response bytes) |

### 109. İzmir Cinsiyete Göre Eğitim Düzeyleri

- CKAN package: [izmir-cinsiyete-gore-egitim-duzeyleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=85205a0a-17e6-4d10-bdee-d318da7994f4) — `85205a0a-17e6-4d10-bdee-d318da7994f4`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('85205a0a-17e6-4d10-bdee-d318da7994f4'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-cinsiyete-gore-egitim-duzeyleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `4c4ecf6a-126f-46e5-95f6-0a5ef3c56e40` | Cinsiyete Göre Eğitim Düzeyleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/85205a0a-17e6-4d10-bdee-d318da7994f4/resource/4c4ecf6a-126f-46e5-95f6-0a5ef3c56e40/download/cinsiyete_gore_egitim_duzeyi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `cba952ee-0c26-4c4b-b832-7eaf71b34ab5` | Cinsiyete Göre Eğitim Düzeyleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/85205a0a-17e6-4d10-bdee-d318da7994f4/resource/cba952ee-0c26-4c4b-b832-7eaf71b34ab5/download/cinsiyete_gore_egitim_duzeyi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 110. İzmir Deprem Senaryosu Ve Deprem Master Planı

- CKAN package: [izmir-deprem-senaryosu-ve-deprem-master-plani](https://acikveri.bizizmir.com/api/3/action/package_show?id=d64bd7bb-7334-44c5-856b-6705b75e81ad) — `d64bd7bb-7334-44c5-856b-6705b75e81ad`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('d64bd7bb-7334-44c5-856b-6705b75e81ad'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (638814 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-deprem-senaryosu-ve-deprem-master-plani

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `55e1be70-6dea-495b-89e9-c56190e44f77` | İzmir Deprem Senaryosu Ve Deprem Master Planı | HTML | False | [URL](http://www.izmir.bel.tr/izmirdeprem/index.html) | fetch_raw (HTTP response bytes) |

### 111. İzmir Depremi Ortak Akıl Buluşması

- CKAN package: [izmir-depremi-ortak-akil-bulusmasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=dff6c2ac-8ac9-4609-9dde-a30ec012acd4) — `dff6c2ac-8ac9-4609-9dde-a30ec012acd4`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('dff6c2ac-8ac9-4609-9dde-a30ec012acd4'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: HEAD 200 (HEAD response only)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: http://acikveri.bizizmir.com/dataset/izmir-depremi-ortak-akil-bulusmasi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `075eb45a-5829-4bc9-bcfb-9abe5bbc8c5f` | İzmir Depremi Ortak Akıl Buluşması | PDF | False | [URL](https://www.izmir.bel.tr/YuklenenDosyalar/Yayinlar/0_14012021_030434_30-ekim-izmir-depremi-ortak-akil-bulusmalari-dokumani.pdf) | fetch_raw (HTTP response bytes) |

### 112. İzmir Dış Ticaret Hacmi

- CKAN package: [izmir-dis-ticaret-hacmi](https://acikveri.bizizmir.com/api/3/action/package_show?id=fd34872e-1819-4018-92a2-0fa680d66121) — `fd34872e-1819-4018-92a2-0fa680d66121`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('fd34872e-1819-4018-92a2-0fa680d66121'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-dis-ticaret-hacmi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `4d800926-a238-4cdd-b4b7-80fe78eb96f1` | Dış Ticaret hacmi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/fd34872e-1819-4018-92a2-0fa680d66121/resource/4d800926-a238-4cdd-b4b7-80fe78eb96f1/download/yillara-gore-dis-ticaret-hacmi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `d2e97280-5120-420a-a114-b38d3bbe1f8f` | Dış Ticaret hacmi | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/fd34872e-1819-4018-92a2-0fa680d66121/resource/d2e97280-5120-420a-a114-b38d3bbe1f8f/download/yillara-gore-dis-ticaret-hacmi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 113. İzmir Elektrikli Otobüs Projesinin Ürettiği Çevresel Değerler

- CKAN package: [izmir-elektrikli-otobus-projesinin-urettigi-cevresel-degerler](https://acikveri.bizizmir.com/api/3/action/package_show?id=b9eae795-92b6-48ae-8448-32303847bf7c) — `b9eae795-92b6-48ae-8448-32303847bf7c`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('b9eae795-92b6-48ae-8448-32303847bf7c'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-elektrikli-otobus-projesinin-urettigi-cevresel-degerler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c57403dd-adba-4b2a-8573-cfb63f09946b` | İzmir Elektrikli Otobüs Projesinin Ürettiği Çevresel Değerler | CSV | True | [URL](https://openfiles.izmir.bel.tr/211488/docs/eshot-eop-degerleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 114. İzmir İlçeleri Geniş Yaş Grubu Yabancı Nüfus Bilgileri

- CKAN package: [izmir-ilceleri-genis-yas-grubu-yabanci-nufus-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=1a9e8b90-7885-4e9f-9350-b1c9364c50d2) — `1a9e8b90-7885-4e9f-9350-b1c9364c50d2`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('1a9e8b90-7885-4e9f-9350-b1c9364c50d2'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-ilceleri-genis-yas-grubu-yabanci-nufus-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `526bc912-3cb0-4b98-81be-68a929a660f7` | İlçeler Geniş Yaş Grubuna Göre Yabancı Nüfus | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/1a9e8b90-7885-4e9f-9350-b1c9364c50d2/resource/526bc912-3cb0-4b98-81be-68a929a660f7/download/ilce-genisyas-grubu-nufus-bilgileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `4e53a36c-5541-47cb-b3ad-a04536e60d83` | İlçeler Geniş Yaş Grubuna Göre Yabancı Nüfus | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/1a9e8b90-7885-4e9f-9350-b1c9364c50d2/resource/4e53a36c-5541-47cb-b3ad-a04536e60d83/download/ilce-genisyas-grubu-nufus-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 115. İzmir İlçeleri Yaş Grubuna Göre Nüfus Bilgileri

- CKAN package: [izmir-ilceleri-yas-grubuna-gore-nufus-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=6014c8d3-1b53-47f0-b3bd-eeaf7d4949e5) — `6014c8d3-1b53-47f0-b3bd-eeaf7d4949e5`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('6014c8d3-1b53-47f0-b3bd-eeaf7d4949e5'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-ilceleri-yas-grubuna-gore-nufus-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `f64e6b3c-beb4-4139-aefb-16971ea11b75` | İlçelerin Yaş Grubuna Göre Cinsiyet Dağılımı | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/6014c8d3-1b53-47f0-b3bd-eeaf7d4949e5/resource/f64e6b3c-beb4-4139-aefb-16971ea11b75/download/ilceler-yas-grubu-sayilari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `4997334a-7f03-42c4-b924-a4607a05ee98` | İlçelerin Yaş Grubuna Göre Cinsiyet Dağılımı | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/6014c8d3-1b53-47f0-b3bd-eeaf7d4949e5/resource/4997334a-7f03-42c4-b924-a4607a05ee98/download/ilceler-yas-grubu-sayilari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 116. İzmir İlçeleri Yaş Gruplarına Göre Yabancı Nüfus Bilgileri

- CKAN package: [izmir-ilceleri-yas-gruplarina-gore-yabanci-nufus-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=73d99f81-857b-4269-83b0-7ac021edcdb5) — `73d99f81-857b-4269-83b0-7ac021edcdb5`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('73d99f81-857b-4269-83b0-7ac021edcdb5'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-ilceleri-yas-gruplarina-gore-yabanci-nufus-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `5782e1ae-9aba-4a85-9ffc-3c92e6e0e37d` | İlçelerin Yaş Grubuna Göre Yabancı Nüfusları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/73d99f81-857b-4269-83b0-7ac021edcdb5/resource/5782e1ae-9aba-4a85-9ffc-3c92e6e0e37d/download/ilceler-yas-grubuna-gore-yabanci-nufus.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `d4ff7474-4ae4-4c68-a436-a35da2742781` | İlçelerin Yaş Grubuna Göre Yabancı Nüfusları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/73d99f81-857b-4269-83b0-7ac021edcdb5/resource/d4ff7474-4ae4-4c68-a436-a35da2742781/download/ilceler-yas-grubuna-gore-yabanci-nufus.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 117. İzmir İlçelerine Ait Konut ve Özel İş Yeri İstatistikleri

- CKAN package: [izmir-ilcelerine-ait-konut-ve-ozel-is-yeri-istatistikleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=0dd78f1a-091a-4711-b393-90a50a7ae4e2) — `0dd78f1a-091a-4711-b393-90a50a7ae4e2`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('0dd78f1a-091a-4711-b393-90a50a7ae4e2'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-ilcelerine-ait-konut-ve-ozel-is-yeri-istatistikleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `ab009a57-0fdd-40cd-8cd3-7cdd3e23aaaa` | Konut ve Özel İşyeri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/0dd78f1a-091a-4711-b393-90a50a7ae4e2/resource/ab009a57-0fdd-40cd-8cd3-7cdd3e23aaaa/download/konut-sayisina-gore-mahalleler.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `03a8c6be-b9c6-4cf8-944f-db46711ef220` | Konut ve Özel İşyeri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/0dd78f1a-091a-4711-b393-90a50a7ae4e2/resource/03a8c6be-b9c6-4cf8-944f-db46711ef220/download/konut-sayisina-gore-mahalleler.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 118. İzmir İlçelerine Göre Ortalama Hane Büyüklüğü Sayıları

- CKAN package: [izmir-ilcelerine-gore-ortalama-hane-buyuklugu-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=0bc20c07-7863-4828-84ed-fc2686703e07) — `0bc20c07-7863-4828-84ed-fc2686703e07`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('0bc20c07-7863-4828-84ed-fc2686703e07'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/izmir-ilcelerine-gore-ortalama-hane-buyuklugu-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `48889fc5-312b-464b-a97a-4124979880b8` | İlçelerin Ortalama Hane Büyüklükleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/0bc20c07-7863-4828-84ed-fc2686703e07/resource/48889fc5-312b-464b-a97a-4124979880b8/download/ilcelere-gore-ortalama-hane-buyuklugu.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `b249a4d8-8d94-484e-8b7b-6bf0c682d769` | İlçelerin Ortalama Hane Büyüklükleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/0bc20c07-7863-4828-84ed-fc2686703e07/resource/b249a4d8-8d94-484e-8b7b-6bf0c682d769/download/ilcelere-gore-ortalama-hane-buyuklugu.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 119. İzmir İlçelerinin Cinsiyet ve Medeni Durumuna Göre Nüfus Bilgileri

- CKAN package: [izmir-ilcelerinin-cinsiyet-ve-medeni-durumuna-gore-nufus-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=71d17a18-5aa2-4d70-9ba2-1edaf8c29379) — `71d17a18-5aa2-4d70-9ba2-1edaf8c29379`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('71d17a18-5aa2-4d70-9ba2-1edaf8c29379'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-ilcelerinin-cinsiyet-ve-medeni-durumuna-gore-nufus-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c5cd6402-d931-453c-9d61-df87d2123d20` | Cinsiyet ve Medeni Duruma Göre İlçe Nüfusları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/71d17a18-5aa2-4d70-9ba2-1edaf8c29379/resource/c5cd6402-d931-453c-9d61-df87d2123d20/download/cinsiyet-ve-medeni-duruma-gore-ilce-nufuslari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `7239010d-3f46-497d-bb4c-b27a01a66e18` | Cinsiyet ve Medeni Duruma Göre İlçe Nüfusları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/71d17a18-5aa2-4d70-9ba2-1edaf8c29379/resource/7239010d-3f46-497d-bb4c-b27a01a66e18/download/cinsiyet-ve-medeni-duruma-gore-ilce-nufuslari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 120. İzmir İlçelerinin Cinsiyete Göre Nüfus Bilgileri

- CKAN package: [izmir-ilcelerinin-cinsiyete-gore-nufus-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=3496ba77-614c-4688-b2f9-b0cbfe0e2801) — `3496ba77-614c-4688-b2f9-b0cbfe0e2801`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('3496ba77-614c-4688-b2f9-b0cbfe0e2801'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/izmir-ilcelerinin-cinsiyete-gore-nufus-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `cceff462-2b95-41cb-b5ac-9bc4f7a441b5` | İlçelerin Cinsiyete Göre Nüfus Sayıları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/3496ba77-614c-4688-b2f9-b0cbfe0e2801/resource/cceff462-2b95-41cb-b5ac-9bc4f7a441b5/download/ilcelerin-cinsiyet-dagilimi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `262b8404-3401-4fbb-8438-4a6323976aa7` | İlçelerin Cinsiyete Göre Nüfus Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/3496ba77-614c-4688-b2f9-b0cbfe0e2801/resource/262b8404-3401-4fbb-8438-4a6323976aa7/download/ilcelerin-cinsiyet-dagilimi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 121. İzmir İlçelerinin Hanehalkı Sayıları

- CKAN package: [izmir-ilcelerinin-hanehalki-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=c3496c23-ddb8-4b4a-bcb3-1d7c0cadc91c) — `c3496c23-ddb8-4b4a-bcb3-1d7c0cadc91c`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('c3496c23-ddb8-4b4a-bcb3-1d7c0cadc91c'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/izmir-ilcelerinin-hanehalki-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `6f71b560-98f9-4715-93f4-3633eeabf8f2` | İlçelerin Hanehalk Sayıları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/c3496c23-ddb8-4b4a-bcb3-1d7c0cadc91c/resource/6f71b560-98f9-4715-93f4-3633eeabf8f2/download/ilcelere-gore-hane-halk-sayisi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `c6555ea7-1b14-4b09-b7d7-befb331bef58` | İlçelerin Hanehalk Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/c3496c23-ddb8-4b4a-bcb3-1d7c0cadc91c/resource/c6555ea7-1b14-4b09-b7d7-befb331bef58/download/ilcelere-gore-hane-halk-sayisi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 122. İzmir İlçelerinin Nüfus Artış Hızları

- CKAN package: [izmir-ilcelerinin-nufus-artis-hizlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=036f4103-cb8e-4ca5-9879-dc2545156ce6) — `036f4103-cb8e-4ca5-9879-dc2545156ce6`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('036f4103-cb8e-4ca5-9879-dc2545156ce6'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/izmir-ilcelerinin-nufus-artis-hizlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `994ef35f-d59d-422a-a943-876d2e04836b` | İlçelere Göre Nüfus Artış Hızları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/036f4103-cb8e-4ca5-9879-dc2545156ce6/resource/994ef35f-d59d-422a-a943-876d2e04836b/download/ilcelere-gore-nufus-artis-hizlari-1.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `972002fa-8720-4c73-bd38-50119932d15e` | İlçelere Göre Nüfus Artış Hızları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/036f4103-cb8e-4ca5-9879-dc2545156ce6/resource/972002fa-8720-4c73-bd38-50119932d15e/download/ilcelere-gore-nufus-artis-hizlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `649a3742-0005-42fa-ad46-e7dd560dee63` | İlçelere Göre Nüfus Artış Hızları | API | False | [URL](https://acikveriwapi.izmir.bel.tr/Tuik/IlceNufusArtisHizlariniGetir) | fetch_raw (HTTP response bytes) |

### 123. İzmir İli Araç Sayım Verileri

- CKAN package: [izmir-ili-arac-sayim-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=7c914c70-d2e7-4d03-b937-8b531134588a) — `7c914c70-d2e7-4d03-b937-8b531134588a`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izum.dump_arac_sayim_verileri; izum.get_arac_sayim_verileri
- Generic interfaces: ckan.get_package('7c914c70-d2e7-4d03-b937-8b531134588a'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: izum.get_arac_sayim_verileri (src/izmir_open_data/endpoints/izum.py:59; matching active CKAN resource UUID) | izum.dump_arac_sayim_verileri (src/izmir_open_data/endpoints/izum.py:95; matching active CKAN resource UUID) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: http://acikveri.bizizmir.com/dataset/izmir-ili-arac-sayim-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `25866cc4-298a-4ee7-bfd3-719ea7f530b2` | İzmir İli Araç Sayım Verileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/7c914c70-d2e7-4d03-b937-8b531134588a/resource/25866cc4-298a-4ee7-bfd3-719ea7f530b2/download/izbb-izum-anaarter-arac-sayim-guncel.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes); izum.get_arac_sayim_verileri (src/izmir_open_data/endpoints/izum.py:59; matching active CKAN resource UUID); izum.dump_arac_sayim_verileri (src/izmir_open_data/endpoints/izum.py:95; matching active CKAN resource UUID) |

### 124. İzmir İli Arızalı, Kazalı Araç Verileri

- CKAN package: [izmir-ili-arizali-kazali-arac-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=7373e9b2-bdbe-4957-b980-b81329974bb2) — `7373e9b2-bdbe-4957-b980-b81329974bb2`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('7373e9b2-bdbe-4957-b980-b81329974bb2'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-ili-arizali-kazali-arac-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `e4832801-ccfe-4e29-8a14-5c7d63545984` | Kazalı ve Arızalı Araçlar | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/7373e9b2-bdbe-4957-b980-b81329974bb2/resource/e4832801-ccfe-4e29-8a14-5c7d63545984/download/izbb-kaza-ariza-verileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 125. İzmir İli İkamet Durumuna Göre Nüfus Bilgileri

- CKAN package: [izmir-ili-ikamet-durumuna-gore-nufus-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=36b3de4e-7af2-4eae-a355-604af717c340) — `36b3de4e-7af2-4eae-a355-604af717c340`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('36b3de4e-7af2-4eae-a355-604af717c340'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-ili-ikamet-durumuna-gore-nufus-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `44cad87e-018a-4306-99c8-7b6c21be300d` | 2023 İlçelere Göre Nüfusa Kayıtlı Olunan Yer | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/36b3de4e-7af2-4eae-a355-604af717c340/resource/44cad87e-018a-4306-99c8-7b6c21be300d/download/ikamet-edilen-ilceye-gore-nufusa-kayitli-olunan-il2023.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `e6c9c7dd-8396-4d28-8278-9e24917dade7` | 2023 İlçelere Göre Nüfusa Kayıtlı Olunan Yer | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/36b3de4e-7af2-4eae-a355-604af717c340/resource/e6c9c7dd-8396-4d28-8278-9e24917dade7/download/ikamet-edilen-ilceye-gore-nufusa-kayitli-olunan-il2023.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `079e57c1-bbb0-459c-8e12-e7e4b576e8b9` | 2021 İlçelere Göre Nüfusa Kayıtlı Olunan Yer | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/36b3de4e-7af2-4eae-a355-604af717c340/resource/079e57c1-bbb0-459c-8e12-e7e4b576e8b9/download/ikamet-edilen-ilceye-gore-nufusa-kayitli-olunan-il2021.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `ab011bd4-3918-479c-bd3d-c274609f2915` | 2022 İlçelere Göre Nüfusa Kayıtlı Olunan Yer | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/36b3de4e-7af2-4eae-a355-604af717c340/resource/ab011bd4-3918-479c-bd3d-c274609f2915/download/ikamet-edilen-ilceye-gore-nufusa-kayitli-olunan-il2022.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `c61423f2-78dc-4057-b2bb-48e1d6de6e3c` | 2022 İlçelere Göre Nüfusa Kayıtlı Olunan Yer | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/36b3de4e-7af2-4eae-a355-604af717c340/resource/c61423f2-78dc-4057-b2bb-48e1d6de6e3c/download/ikamet-edilen-ilceye-gore-nufusa-kayitli-olunan-il2022.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `0fc0180c-4cb1-48c4-ab32-1c60063be75d` | 2021 İlçelere Göre Nüfusa Kayıtlı Olunan Yer | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/36b3de4e-7af2-4eae-a355-604af717c340/resource/0fc0180c-4cb1-48c4-ab32-1c60063be75d/download/ikamet-edilen-ilceye-gore-nufusa-kayitli-olunan-il2021.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 126. İzmir İli Müze ve Ören Yerleri Ziyaret Saatleri

- CKAN package: [izmir-ili-muze-ve-oren-yerleri-ziyaret-saatleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=48db5edc-5712-40e4-a8b8-f4868ec28d14) — `48db5edc-5712-40e4-a8b8-f4868ec28d14`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('48db5edc-5712-40e4-a8b8-f4868ec28d14'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-ili-muze-ve-oren-yerleri-ziyaret-saatleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `85876579-cb57-4739-8ccf-72dd9c36a145` | Müzeler Ve Ören Yerleri  | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/48db5edc-5712-40e4-a8b8-f4868ec28d14/resource/85876579-cb57-4739-8ccf-72dd9c36a145/download/muzeler_ve_oren_yerleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `466df7f9-45f7-4a82-9f00-111693d5f06a` | Müzeler Ve Ören Yerleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/48db5edc-5712-40e4-a8b8-f4868ec28d14/resource/466df7f9-45f7-4a82-9f00-111693d5f06a/download/muzeler_ve_oren_yerleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 127. İzmir İtfaiyesi AKS112 Arama Kurtarma Vakaları Müdahale İstatistiği

- CKAN package: [izmir-itfaiyesi-aks112-arama-kurtarma-vakalari-mudahale-istatistigi](https://acikveri.bizizmir.com/api/3/action/package_show?id=aadaf0b9-7354-491c-b9a0-5747910c4812) — `aadaf0b9-7354-491c-b9a0-5747910c4812`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('aadaf0b9-7354-491c-b9a0-5747910c4812'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-itfaiyesi-aks112-arama-kurtarma-vakalari-mudahale-istatistigi 

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `fce52f2f-bf20-460c-b09d-ce373d966716` | 2019 Yılı Arama-Kurtarma İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/aadaf0b9-7354-491c-b9a0-5747910c4812/resource/fce52f2f-bf20-460c-b09d-ce373d966716/download/2019-yl-arama-kurtarma-istatistii.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `73cc2266-30f5-48d9-b34b-cb90cf75bfc3` | 2020 Yılı Arama-Kurtarma İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/aadaf0b9-7354-491c-b9a0-5747910c4812/resource/73cc2266-30f5-48d9-b34b-cb90cf75bfc3/download/2020-yl-arama-kurtarma-istatistii.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `45501f80-5f8f-49ca-bd4b-169c0dabbd9d` | 2021 Yılı Arama-Kurtarma İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/aadaf0b9-7354-491c-b9a0-5747910c4812/resource/45501f80-5f8f-49ca-bd4b-169c0dabbd9d/download/2021-yl-arama-kurtarma-istatistii.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `8a148b69-f8ce-44ce-aa93-80400eea244d` | 2022 Yılı Arama-Kurtarma İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/aadaf0b9-7354-491c-b9a0-5747910c4812/resource/8a148b69-f8ce-44ce-aa93-80400eea244d/download/2022-yl-arama-kurtarma-istatistii.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `f38a8f36-5e6a-488b-85f5-7c20ae44f53c` | 2023 Yılı Arama-Kurtarma İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/aadaf0b9-7354-491c-b9a0-5747910c4812/resource/f38a8f36-5e6a-488b-85f5-7c20ae44f53c/download/2023-yili-arama-kurtarma-istatistigi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `cc618ede-40eb-4a79-b7e6-91020757926c` | 2024 Yılı Arama Kurtarma İstatistikleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/aadaf0b9-7354-491c-b9a0-5747910c4812/resource/cc618ede-40eb-4a79-b7e6-91020757926c/download/2024-yili-arama-kurtarma-cizelgesi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `82fecb79-a244-4f73-80b3-6b5f4dec3d5d` | 2025 Yılı Arama Kurtarma İstatistikleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/aadaf0b9-7354-491c-b9a0-5747910c4812/resource/82fecb79-a244-4f73-80b3-6b5f4dec3d5d/download/2025-yili-arama-kurtarma-cizelgesi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `ae8feb0e-0e41-4939-b9e8-529253762023` | 2026 Yılı Arama Kurtarma İstatistikleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/aadaf0b9-7354-491c-b9a0-5747910c4812/resource/ae8feb0e-0e41-4939-b9e8-529253762023/download/2026-yili-arama-kurtarma-cizelgesi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 128. İzmir İtfaiyesi Kontrol, Emniyet, Tedbir ve Vatandaşa Verilen Hizmetlerin İstatistiği

- CKAN package: [izmir-itfaiyesi-kontrol-emniyet-tedbir-ve-vatandasa-verilen-hizmetlerin-istatistigi](https://acikveri.bizizmir.com/api/3/action/package_show?id=b27e43d0-f044-4980-8ea1-f11d7cc40e77) — `b27e43d0-f044-4980-8ea1-f11d7cc40e77`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('b27e43d0-f044-4980-8ea1-f11d7cc40e77'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-itfaiyesi-kontrol-emniyet-tedbir-ve-vatandasa-verilen-hizmetlerin-istatistigi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `ca5b1ccc-c846-46f0-b0ed-d3b91ac24c9f` | 2019 Yılı Hizmet İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b27e43d0-f044-4980-8ea1-f11d7cc40e77/resource/ca5b1ccc-c846-46f0-b0ed-d3b91ac24c9f/download/2019-yl-hizmet-istatistii.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `6e388658-987d-4cd7-9a29-52dbdb43715f` | 2020 Yılı Hizmet İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b27e43d0-f044-4980-8ea1-f11d7cc40e77/resource/6e388658-987d-4cd7-9a29-52dbdb43715f/download/2020-yili-hizmet-istatistigi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `cd433878-2a6e-45b3-ac9c-4219267b305a` | 2021 Yılı Hizmet İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b27e43d0-f044-4980-8ea1-f11d7cc40e77/resource/cd433878-2a6e-45b3-ac9c-4219267b305a/download/2021-yili-hizmet-istatistigi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `baa812e1-45d6-4e35-9f64-0e2c1481678e` | 2022 Yılı Hizmet İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b27e43d0-f044-4980-8ea1-f11d7cc40e77/resource/baa812e1-45d6-4e35-9f64-0e2c1481678e/download/2022-yl-hizmet-istatistii.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `a57863ff-8bad-43bc-8151-0d6c5305fb06` | 2023 Yılı Hizmet İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b27e43d0-f044-4980-8ea1-f11d7cc40e77/resource/a57863ff-8bad-43bc-8151-0d6c5305fb06/download/2023-yili-itfaiye-hizmetleri-istatistigi.xls) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `5c1008fe-9b74-4628-a25f-ac53bbb06bf2` | 2024 Yılı Hizmet İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b27e43d0-f044-4980-8ea1-f11d7cc40e77/resource/5c1008fe-9b74-4628-a25f-ac53bbb06bf2/download/2024-yili-itfaiye-hizmetleri-cizelgesi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `65c6c00d-fa64-4735-b17e-aebc200b32e7` | 2025 Yılı Hizmet İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b27e43d0-f044-4980-8ea1-f11d7cc40e77/resource/65c6c00d-fa64-4735-b17e-aebc200b32e7/download/2025-yili-itfaiye-hizmetleri-cizelgesi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `e7b837ba-9435-4de9-8f6e-3b37807a9743` | 2026 Yılı İtfaiye Hizmet İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b27e43d0-f044-4980-8ea1-f11d7cc40e77/resource/e7b837ba-9435-4de9-8f6e-3b37807a9743/download/2026-yili-itfaiye-hizmetleri-cizelgesi1.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 129. İzmir İtfaiyesi Yangın Müdahale İstatistiği

- CKAN package: [izmir-itfaiyesi-yangin-mudahale-istatistigi](https://acikveri.bizizmir.com/api/3/action/package_show?id=95bec47b-a29c-4ab0-a070-434334588da8) — `95bec47b-a29c-4ab0-a070-434334588da8`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('95bec47b-a29c-4ab0-a070-434334588da8'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-itfaiyesi-yangin-mudahale-istatistigi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `394ae1fb-44ef-4dad-b6c2-f5cb33bbaafd` | 2019 Yılı Yangın Müdahale İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/95bec47b-a29c-4ab0-a070-434334588da8/resource/394ae1fb-44ef-4dad-b6c2-f5cb33bbaafd/download/2019-yl-yangn-mudahale-istatistii.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `224e722f-d8ef-4452-9f03-abc7135e23c1` | 2020 Yılı Yangın Müdahale İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/95bec47b-a29c-4ab0-a070-434334588da8/resource/224e722f-d8ef-4452-9f03-abc7135e23c1/download/2020-yl-yangn-mudahale-istatistii.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `bb53e102-882c-4231-a8d0-2910b9c7882d` | 2021 Yılı Yangın Müdahale İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/95bec47b-a29c-4ab0-a070-434334588da8/resource/bb53e102-882c-4231-a8d0-2910b9c7882d/download/2021-yl-yangn-mudahale-istatistii.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `1c2a8509-1072-4998-a3a2-ed288bff1e92` | 2022 Yılı Yangın Müdahale İstatistiği | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/95bec47b-a29c-4ab0-a070-434334588da8/resource/1c2a8509-1072-4998-a3a2-ed288bff1e92/download/2022-yl-yangn-mudahale-istatistii.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `f718e29e-0e3f-4b63-8019-e1920ca94330` | 2023 Yılı Yangın Mudahale İstatistigi | XLS | True | [URL](https://acikveri.bizizmir.com/dataset/95bec47b-a29c-4ab0-a070-434334588da8/resource/f718e29e-0e3f-4b63-8019-e1920ca94330/download/2023-yili-yangin-mudahale-istatistigi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `23bfeebe-1370-49da-aed0-5573cf3dd612` | 2024 Yılı Yangın Müdahale İstatistikleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/95bec47b-a29c-4ab0-a070-434334588da8/resource/23bfeebe-1370-49da-aed0-5573cf3dd612/download/2024-yili-yangin-mudahale-cizelgesi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `d9bfb046-f67b-4fb3-bc62-43068895c19f` | 2025 Yılı Yangın Müdahale İstatistikleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/95bec47b-a29c-4ab0-a070-434334588da8/resource/d9bfb046-f67b-4fb3-bc62-43068895c19f/download/2025-yili-yangin-mudahale-cizelgesi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `57258332-bb35-46fb-a34d-5e7f59054e3a` | 2026 Yılı Yangın Müdahale İstatistikleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/95bec47b-a29c-4ab0-a070-434334588da8/resource/57258332-bb35-46fb-a34d-5e7f59054e3a/download/2026-yili-yangin-mudahale-cizelgesi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 130. İzmir Konut Satış Sayılarına Göre Dağılımı

- CKAN package: [izmir-konut-satis-sayilarina-gore-dagilimi](https://acikveri.bizizmir.com/api/3/action/package_show?id=a17c779f-8e5b-40eb-8577-0ae26e2d609a) — `a17c779f-8e5b-40eb-8577-0ae26e2d609a`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('a17c779f-8e5b-40eb-8577-0ae26e2d609a'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-konut-satis-sayilarina-gore-dagilimi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `b660df10-ad8d-4713-a100-2d6ceb38b824` | İzmir Konut Satışı | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/a17c779f-8e5b-40eb-8577-0ae26e2d609a/resource/b660df10-ad8d-4713-a100-2d6ceb38b824/download/konut-satisi-izmir.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `9cf1ef86-1a63-4a72-b027-e9fa301144ee` | İzmir Konut Satışı | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/a17c779f-8e5b-40eb-8577-0ae26e2d609a/resource/9cf1ef86-1a63-4a72-b027-e9fa301144ee/download/konut-satisi-izmir.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 131. İzmir Metrosu ve İzmir Tramvayı Duraklar Arası Mesafeler

- CKAN package: [izmir-metro-tramvay-durak-mesafeleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=b43d973e-8b98-4572-a944-dc39373ab7cb) — `b43d973e-8b98-4572-a944-dc39373ab7cb`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: metro.get_durak_mesafeleri; tramvay.get_durak_mesafeleri
- Generic interfaces: ckan.get_package('b43d973e-8b98-4572-a944-dc39373ab7cb'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: metro.get_durak_mesafeleri (src/izmir_open_data/endpoints/metro.py:37; matching implemented URL https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/9a503344-25d5-4f34-8811-65e3108303ca/download/metro-durak-mesafeleri.csv) | tramvay.get_durak_mesafeleri (src/izmir_open_data/endpoints/tramvay.py:129; matching implemented URL https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/45d03ae3-f928-441f-bed3-e26c5edd9f42/download/tramvay-karsiyaka-durak-mesafeleri.csv) | tramvay.get_durak_mesafeleri (src/izmir_open_data/endpoints/tramvay.py:129; matching implemented URL https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/32930780-fd3a-4b9d-a1b5-a299440a1d6c/download/tramvay-konak-durak-mesafeleri-sag.csv) | tramvay.get_durak_mesafeleri (src/izmir_open_data/endpoints/tramvay.py:129; matching implemented URL https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/33480acc-873b-43e5-aa3d-2bd6d5fb2134/download/tramvay-konak-durak-mesafeleri-sol.csv) | tramvay.get_durak_mesafeleri (src/izmir_open_data/endpoints/tramvay.py:129; matching implemented URL https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/b29426e4-39ae-4b89-8bbd-be6104161fb7/download/tramvay-cigili-durak-mesafeleri.csv) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-metro-tramvay-durak-mesafeleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `9a503344-25d5-4f34-8811-65e3108303ca` | İzmir Metrosu Durak Mesafeleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/9a503344-25d5-4f34-8811-65e3108303ca/download/metro-durak-mesafeleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); metro.get_durak_mesafeleri (src/izmir_open_data/endpoints/metro.py:37; matching implemented URL https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/9a503344-25d5-4f34-8811-65e3108303ca/download/metro-durak-mesafeleri.csv) |
| `45d03ae3-f928-441f-bed3-e26c5edd9f42` | Karşıyaka Tramvayı Durak Mesafeleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/45d03ae3-f928-441f-bed3-e26c5edd9f42/download/tramvay-karsiyaka-durak-mesafeleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); tramvay.get_durak_mesafeleri (src/izmir_open_data/endpoints/tramvay.py:129; matching implemented URL https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/45d03ae3-f928-441f-bed3-e26c5edd9f42/download/tramvay-karsiyaka-durak-mesafeleri.csv) |
| `32930780-fd3a-4b9d-a1b5-a299440a1d6c` | Konak Tramvayı Durak Mesafeleri (Sağ) | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/32930780-fd3a-4b9d-a1b5-a299440a1d6c/download/tramvay-konak-durak-mesafeleri-sag.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); tramvay.get_durak_mesafeleri (src/izmir_open_data/endpoints/tramvay.py:129; matching implemented URL https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/32930780-fd3a-4b9d-a1b5-a299440a1d6c/download/tramvay-konak-durak-mesafeleri-sag.csv) |
| `33480acc-873b-43e5-aa3d-2bd6d5fb2134` | Konak Tramvayı Durak Mesafeleri (Sol) | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/33480acc-873b-43e5-aa3d-2bd6d5fb2134/download/tramvay-konak-durak-mesafeleri-sol.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); tramvay.get_durak_mesafeleri (src/izmir_open_data/endpoints/tramvay.py:129; matching implemented URL https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/33480acc-873b-43e5-aa3d-2bd6d5fb2134/download/tramvay-konak-durak-mesafeleri-sol.csv) |
| `b29426e4-39ae-4b89-8bbd-be6104161fb7` | Çiğili Tramvayı Durak Mesafeleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/b29426e4-39ae-4b89-8bbd-be6104161fb7/download/tramvay-cigili-durak-mesafeleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); tramvay.get_durak_mesafeleri (src/izmir_open_data/endpoints/tramvay.py:129; matching implemented URL https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/b29426e4-39ae-4b89-8bbd-be6104161fb7/download/tramvay-cigili-durak-mesafeleri.csv) |

### 132. İzmir Otobüsüm Nerede Uygulaması

- CKAN package: [izmir-otobusum-nerede-uygulamasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=ff521859-d29e-4a6b-9cd9-5a16e2aac748) — `ff521859-d29e-4a6b-9cd9-5a16e2aac748`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('ff521859-d29e-4a6b-9cd9-5a16e2aac748'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://otobusumnerede.vercel.app/

### 133. İzmir Şehir Haritası

- CKAN package: [izmir-sehir-haritasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=9292e9ab-3832-45a7-99e6-b1c5c6e35264) — `9292e9ab-3832-45a7-99e6-b1c5c6e35264`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('9292e9ab-3832-45a7-99e6-b1c5c6e35264'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: HEAD 200 (HEAD response only)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-sehir-haritasi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c4b1da96-c547-4cca-a9a7-4053d0fee54f` | İzmir Haritası | GeoJSON | False | [URL](https://acikveri.bizizmir.com/dataset/9292e9ab-3832-45a7-99e6-b1c5c6e35264/resource/c4b1da96-c547-4cca-a9a7-4053d0fee54f/download/ilceler.geojson) | fetch_raw (HTTP response bytes) |

### 134. İzmir Senin Uygulaması

- CKAN package: [izmir-senin-uygulamasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=7e315d1b-427e-4f3a-b486-6217c4455207) — `7e315d1b-427e-4f3a-b486-6217c4455207`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('7e315d1b-427e-4f3a-b486-6217c4455207'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://apps.apple.com/us/app/i-zmir-senin/id6443639534

### 135. İzmir ShinyMobile Ulaşım Uygulaması (ISMU App)

- CKAN package: [izmir-shinymobile-ulasim-uygulamasi-ismu-app](https://acikveri.bizizmir.com/api/3/action/package_show?id=307870ca-add2-4be7-bac4-2024d5730614) — `307870ca-add2-4be7-bac4-2024d5730614`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('307870ca-add2-4be7-bac4-2024d5730614'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://tolgakurtuluss.shinyapps.io/izbb/ 

### 136. İzmir Stratejik Gürültü Haritası

- CKAN package: [izmir-stratejik-gurultu-haritasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=11afe69f-fac1-4b92-b321-a1e448a285f8) — `11afe69f-fac1-4b92-b321-a1e448a285f8`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('11afe69f-fac1-4b92-b321-a1e448a285f8'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: HEAD 200 (HEAD response only)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-stratejik-gurultu-haritasi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `334f1211-7570-49ae-88f2-760ef32f026c` | İzmir Gürültü Eylem Planı | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/izbb-gutultu-eylem-plani-2023.pdf) | fetch_raw (HTTP response bytes) |
| `d07d2406-9405-4f64-aa17-5eb5a41ed5a8` | İzmir Birleştirilmiş Gündüz Haritası Kısım 1 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lday_Frame1of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `6e79ed31-b774-441a-8352-41a31857266d` |  İzmir Birleştirilmiş Gündüz Haritası Kısım 3 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lday_Frame3of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `f294786d-44c7-4bf5-ba9b-deb275beba9b` |  İzmir Birleştirilmiş Gündüz Haritası Kısım 4 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lday_Frame4of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `5853c691-2fec-47e8-80c0-bc71ce6ace27` | İzmir Birleştirilmiş Gündüz Akşam Gece Haritası Kısım 1 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lden_Frame1of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `d250ccc3-5127-47fa-96ac-d0911f2df8ef` | İzmir Birleştirilmiş Gündüz Akşam Gece Haritası Kısım 2 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lden_Frame2of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `cf3cc160-a4d1-49f2-8caa-b0788a049eae` | İzmir Birleştirilmiş Gündüz Akşam Gece Haritası Kısım 3 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lden_Frame3of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `f8df6d79-a68e-4768-a4c9-ec5e8b421339` | İzmir Birleştirilmiş Gündüz Akşam Gece Haritası Kısım 4 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lden_Frame4of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `2a510b80-10da-4a03-9d24-459c1030174d` | İzmir Birleştirilmiş Gündüz Akşam Gece Haritası Kısım 5 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lden_Frame5of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `51801635-3b56-4dcc-8f26-41bfd5de254a` | İzmir Birleştirilmiş Akşam Haritası Kısım 1 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Leve_Frame1of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `3d51e291-c76d-49dc-a080-cd9edd67fa25` | İzmir Birleştirilmiş Akşam Haritası Kısım 2 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Leve_Frame2of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `9573d059-324c-4c0d-868c-b89ef1b5c894` | İzmir Birleştirilmiş Akşam Haritası Kısım 3 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Leve_Frame3of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `07f37d60-379c-4797-ba7c-909c6b9ddc00` | İzmir Birleştirilmiş Akşam Haritası Kısım 4 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Leve_Frame4of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `50bb4776-d086-4d4a-8dae-7989c08ee6ee` | İzmir Birleştirilmiş Akşam Haritası Kısım 5 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Leve_Frame5of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `01521d3d-8bf4-46a1-b525-e6b7fe64b27c` | İzmir Birleştirilmiş Gece Haritası Kısım 1 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lnight_Frame1of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `9f3ac46a-42af-4240-9949-f92968a0d15e` | İzmir Birleştirilmiş Gece Haritası Kısım 2 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lnight_Frame2of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `73a48a76-6a6b-41c3-8c97-f5610869afb9` | İzmir Birleştirilmiş Gece Haritası Kısım 3 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lnight_Frame3of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `df1bcc92-39f3-4439-bd94-ece0aa9cdba3` | İzmir Birleştirilmiş Gece Haritası Kısım 4 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lnight_Frame4of6_v4.pdf) | fetch_raw (HTTP response bytes) |
| `59a562be-0964-41c8-b30c-9c8ca05240cf` | İzmir Birleştirilmiş Gece Haritası Kısım 5 | PDF | False | [URL](https://openfiles.izmir.bel.tr/100187/docs/A0_AG04_IZMIR_COMBINED_Lnight_Frame5of6_v4.pdf) | fetch_raw (HTTP response bytes) |

### 137. İzmir Su Fabrikası Üretim Verileri

- CKAN package: [izmir-su-fabrikasi-uretim-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=bb2443f2-3cf2-43eb-b40a-4cdc04858350) — `bb2443f2-3cf2-43eb-b40a-4cdc04858350`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('bb2443f2-3cf2-43eb-b40a-4cdc04858350'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-su-fabrikasi-uretim-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `dcf00984-e155-4aba-9b28-c5b1ca8273e9` | Su Üretim Miktarı | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/bb2443f2-3cf2-43eb-b40a-4cdc04858350/resource/dcf00984-e155-4aba-9b28-c5b1ca8273e9/download/izmir-su.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 138. İzmir Taze Piyasa Uygulaması

- CKAN package: [izmir-taze-piyasa-uygulamasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=778c8cd7-896d-4489-bcb7-83b3824a9635) — `778c8cd7-896d-4489-bcb7-83b3824a9635`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('778c8cd7-896d-4489-bcb7-83b3824a9635'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://taze-piyasa.vercel.app/

### 139. Tramvay Hatları ve Bağlı İstasyonların Bilgileri

- CKAN package: [izmir-tramvay-hatlari-ve-istasyonlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=9447be73-ecc1-4715-b6be-f0cbe915aed9) — `9447be73-ecc1-4715-b6be-f0cbe915aed9`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tramvay.get_hat_list; tramvay.get_istasyon_list
- Generic interfaces: ckan.get_package('9447be73-ecc1-4715-b6be-f0cbe915aed9'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: tramvay.get_hat_list (src/izmir_open_data/endpoints/tramvay.py:81; matching implemented URL https://openapi.izmir.bel.tr/api/tramvay/hatlar) | tramvay.get_istasyon_list (src/izmir_open_data/endpoints/tramvay.py:105; matching implemented URL https://openapi.izmir.bel.tr/api/tramvay/istasyonlar/{}) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/izmir-tramvay-hatlari-ve-istasyonlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `888bde9e-e576-4394-9fae-90e5a91af648` | Tramvay Hatları | API | False | [URL](https://openapi.izmir.bel.tr/api/tramvay/hatlar) | fetch_raw (HTTP response bytes); tramvay.get_hat_list (src/izmir_open_data/endpoints/tramvay.py:81; matching implemented URL https://openapi.izmir.bel.tr/api/tramvay/hatlar) |
| `ce9ae813-c07c-4d05-b6b6-25fe86327363` | Tramvay İstasyonları (Sefer numarasına göre) | API | False | [URL](https://openapi.izmir.bel.tr/api/tramvay/istasyonlar/{seferId}) | fetch_raw (HTTP response bytes); tramvay.get_istasyon_list (src/izmir_open_data/endpoints/tramvay.py:105; matching implemented URL https://openapi.izmir.bel.tr/api/tramvay/istasyonlar/{}) |
| `1fd616ba-24b5-48fc-8ff1-4dc8a2149c00` | Tramvay Hatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9447be73-ecc1-4715-b6be-f0cbe915aed9/resource/1fd616ba-24b5-48fc-8ff1-4dc8a2149c00/download/tramvay-hatlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `0ed1ecba-8d75-46b5-8cd8-cdd6e0aa91cd` | Karşıyaka Tramvayı İstasyon ve Konum Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9447be73-ecc1-4715-b6be-f0cbe915aed9/resource/0ed1ecba-8d75-46b5-8cd8-cdd6e0aa91cd/download/tramvay-karsiyaka-konumlar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `0385dc35-9b9f-4f95-9369-5e5af4cf83ed` | Konak Tramvayı İstasyon ve Konum Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9447be73-ecc1-4715-b6be-f0cbe915aed9/resource/0385dc35-9b9f-4f95-9369-5e5af4cf83ed/download/tramvay-konak-konumlar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `97905570-23b5-4066-80e1-37d611d2962c` | Tramvay Güzergahları | GeoJSON | False | [URL](https://acikveri.bizizmir.com/dataset/9447be73-ecc1-4715-b6be-f0cbe915aed9/resource/97905570-23b5-4066-80e1-37d611d2962c/download/tramvay.geojson) | fetch_raw (HTTP response bytes) |
| `3bb87281-7aa2-403d-8ca9-c9a61a717316` | Çiğili Tramvayı İstasyon ve Konum Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9447be73-ecc1-4715-b6be-f0cbe915aed9/resource/3bb87281-7aa2-403d-8ca9-c9a61a717316/download/tramvay-cigili-konumlar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 140. İzmir Ulaşım Merkezi Tarafından Gerçekleştirilen Çekici Hizmeti Verileri

- CKAN package: [izmir-ulasim-merkezi-tarafindan-gerceklestirilen-cekici-hizmeti-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=f35a9255-1018-45e9-ad95-2ad6ae439714) — `f35a9255-1018-45e9-ad95-2ad6ae439714`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f35a9255-1018-45e9-ad95-2ad6ae439714'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-ulasim-merkezi-tarafindan-gerceklestirilen-cekici-hizmeti-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `836b1bea-4315-4abf-8685-47ed6e020c68` | İzmir Ulaşım Merkezi Tarafından Gerçekleştirilen Çekici Hizmeti Verilerini  | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/f35a9255-1018-45e9-ad95-2ad6ae439714/resource/836b1bea-4315-4abf-8685-47ed6e020c68/download/izbb-cekici-hizmeti-verileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 141. İzmir Ulaşım Rehberi

- CKAN package: [izmir-ulasim-rehberi](https://acikveri.bizizmir.com/api/3/action/package_show?id=faaf4297-3b08-48d5-b4b3-76757f36010e) — `faaf4297-3b08-48d5-b4b3-76757f36010e`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('faaf4297-3b08-48d5-b4b3-76757f36010e'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: HEAD 200 (HEAD response only)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://www.izmir.bel.tr/tr/UlasimHizmetleri/18/81

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `ef6aefc7-b5ba-4d46-87f8-72d0c485d05f` | İzmir Ulaşım Rehberi | HTML | False | [URL](https://www.izmir.bel.tr/tr/UlasimHizmetleri/18/81) | fetch_raw (HTTP response bytes) |

### 142. Yıllara Göre İzmir Yabancı Nüfus Sayıları

- CKAN package: [izmir-yabanci-nufus-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=d4fe0072-f6fa-483d-bd04-0c18583c6781) — `d4fe0072-f6fa-483d-bd04-0c18583c6781`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('d4fe0072-f6fa-483d-bd04-0c18583c6781'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-yabanci-nufus-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `48a63f7c-b0fe-4d3e-b1f2-e7d2c919dbcf` | İzmir Yabancı Nüfus Bilgileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/d4fe0072-f6fa-483d-bd04-0c18583c6781/resource/48a63f7c-b0fe-4d3e-b1f2-e7d2c919dbcf/download/yillara-gore-yabanci-nufus.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `75d0f083-6610-4cb4-acc7-5c2f65fd933a` | İzmir Yabancı Nüfus Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/d4fe0072-f6fa-483d-bd04-0c18583c6781/resource/75d0f083-6610-4cb4-acc7-5c2f65fd933a/download/yillara-gore-yabanci-nufus.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 143. İzmir Yakınımda-15 Dakika İzmir

- CKAN package: [izmir-yakinimda-15-dakika-izmir](https://acikveri.bizizmir.com/api/3/action/package_show?id=e4f517b2-3a6d-44a8-9eda-ec380116d95f) — `e4f517b2-3a6d-44a8-9eda-ec380116d95f`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e4f517b2-3a6d-44a8-9eda-ec380116d95f'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://15-dakika-izmir.vercel.app

### 144. İzmir Yıllara Göre İşsizlik Oranı

- CKAN package: [izmir-yillara-gore-issizlik-orani](https://acikveri.bizizmir.com/api/3/action/package_show?id=7d503b72-92f9-407b-9fec-88ed99221a25) — `7d503b72-92f9-407b-9fec-88ed99221a25`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('7d503b72-92f9-407b-9fec-88ed99221a25'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir-yillara-gore-issizlik-orani

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `eee13f37-d4d2-4a0d-b380-0449dbfd26f6` | İşsizlik Oranı | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/7d503b72-92f9-407b-9fec-88ed99221a25/resource/eee13f37-d4d2-4a0d-b380-0449dbfd26f6/download/yillara-gore-issizlik-orani.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `ba115dd3-780f-41ed-8f9f-da5c4c8c4188` | İşsizlik Oranı | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/7d503b72-92f9-407b-9fec-88ed99221a25/resource/ba115dd3-780f-41ed-8f9f-da5c4c8c4188/download/yillara-gore-issizlik-orani.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 145. İzmir95 Erken Çocukluk Gelişim Programı

- CKAN package: [izmir95-erken-cocukluk-gelisim-programi](https://acikveri.bizizmir.com/api/3/action/package_show?id=54dee613-d93a-438b-93a1-dc04934910c4) — `54dee613-d93a-438b-93a1-dc04934910c4`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('54dee613-d93a-438b-93a1-dc04934910c4'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmir95-erken-cocukluk-gelisim-programi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `3071431d-d514-4cfb-b8c8-d8c31617c910` | Erken Gelişim Programı | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/54dee613-d93a-438b-93a1-dc04934910c4/resource/3071431d-d514-4cfb-b8c8-d8c31617c910/download/izmir95-erken-gelisim-programi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `40410c6a-93af-4e9c-9532-3ce6bc816b24` | Erken Gelişim Programı | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/54dee613-d93a-438b-93a1-dc04934910c4/resource/40410c6a-93af-4e9c-9532-3ce6bc816b24/download/izmir95-erken-gelisim-programi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 146. İzmirim Kart Aktarmalı Biniş Bilgileri

- CKAN package: [izmirim-kart-aktarmali-binis-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=47191df8-df07-4d05-b13c-47f3ee83927c) — `47191df8-df07-4d05-b13c-47f3ee83927c`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('47191df8-df07-4d05-b13c-47f3ee83927c'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: http://acikveri.bizizmir.com/dataset/izmirim-kart-aktarmali-binis-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `825141af-975f-499b-9540-f1cfb38346f2` | İzmirim Kart Aktarmalı Biniş Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/47191df8-df07-4d05-b13c-47f3ee83927c/resource/825141af-975f-499b-9540-f1cfb38346f2/download/izmirim-kart-aktarmal-binis-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 147. İzmirim Kart Başvuru Merkezleri

- CKAN package: [izmirim-kart-basvuru-merkezleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=50be79f3-d55a-49a2-9b61-ddf61f1eff0e) — `50be79f3-d55a-49a2-9b61-ddf61f1eff0e`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('50be79f3-d55a-49a2-9b61-ddf61f1eff0e'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmirim-kart-basvuru-merkezleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a8ba3700-92f6-4f8c-8931-41086ad6fa40` | İzmirim Kart Başvuru Merkezleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/50be79f3-d55a-49a2-9b61-ddf61f1eff0e/resource/a8ba3700-92f6-4f8c-8931-41086ad6fa40/download/izmirimkart-basvuru-merkezleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 148. İzmirim Kart Dolum Noktaları

- CKAN package: [izmirim-kart-dolum-noktalari](https://acikveri.bizizmir.com/api/3/action/package_show?id=a0bb148a-f1f0-4a68-a534-4a273573d132) — `a0bb148a-f1f0-4a68-a534-4a273573d132`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izmirimkart.get_dolum_noktalari
- Generic interfaces: ckan.get_package('a0bb148a-f1f0-4a68-a534-4a273573d132'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: izmirimkart.get_dolum_noktalari (src/izmir_open_data/endpoints/izmirimkart.py:18; matching implemented URL https://acikveri.bizizmir.com/dataset/a0bb148a-f1f0-4a68-a534-4a273573d132/resource/7a3efbec-fa4f-4b1e-9f9a-ac28f3608b40/download/izmirimkart-dolum-noktalari.csv) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmirim-kart-dolum-noktalari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `7a3efbec-fa4f-4b1e-9f9a-ac28f3608b40` | İzmirim Kart Dolum Noktaları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/a0bb148a-f1f0-4a68-a534-4a273573d132/resource/7a3efbec-fa4f-4b1e-9f9a-ac28f3608b40/download/izmirimkart-dolum-noktalari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); izmirimkart.get_dolum_noktalari (src/izmir_open_data/endpoints/izmirimkart.py:18; matching implemented URL https://acikveri.bizizmir.com/dataset/a0bb148a-f1f0-4a68-a534-4a273573d132/resource/7a3efbec-fa4f-4b1e-9f9a-ac28f3608b40/download/izmirimkart-dolum-noktalari.csv) |

### 149. İzmirim Kart Kullanım İstatistikleri

- CKAN package: [izmirim-kart-kullanim-istatistikleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=e47fc1d2-4aa0-4bae-a69e-7a8de1cd9430) — `e47fc1d2-4aa0-4bae-a69e-7a8de1cd9430`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e47fc1d2-4aa0-4bae-a69e-7a8de1cd9430'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: http://acikveri.bizizmir.com/dataset/izmirim-kart-kullanim-istatistikleri 

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `fb89e667-e5a3-4be2-8ab2-cce4abfbdbe5` | İzmirim Kart Kullanım İstatistikleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/e47fc1d2-4aa0-4bae-a69e-7a8de1cd9430/resource/fb89e667-e5a3-4be2-8ab2-cce4abfbdbe5/download/izmirim-kart-ulasim-istatistikleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 150. İzmirin Göç Aldığı İllere Göre Nüfus Dağılımı

- CKAN package: [izmirin-goc-aldigi-illere-gore-nufus-dagilimi](https://acikveri.bizizmir.com/api/3/action/package_show?id=2eff267f-809b-462e-92c3-9ead3cbddee6) — `2eff267f-809b-462e-92c3-9ead3cbddee6`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('2eff267f-809b-462e-92c3-9ead3cbddee6'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmirin-goc-aldigi-illere-gore-nufus-dagilimi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a2d8e398-a77c-47ce-8b85-913c942b7867` | Alınan Göç | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/2eff267f-809b-462e-92c3-9ead3cbddee6/resource/a2d8e398-a77c-47ce-8b85-913c942b7867/download/izmirin-goc-aldigi-iller.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `2821befc-ee8b-43d3-acba-eb702aecf18d` | Alınan Göç | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/2eff267f-809b-462e-92c3-9ead3cbddee6/resource/2821befc-ee8b-43d3-acba-eb702aecf18d/download/izmirin-goc-aldigi-iller.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 151. İzmirin Göç Verdiği İllere Göre Nüfus Dağılımı

- CKAN package: [izmirin-goc-verdigi-illere-gore-nufus-dagilimi](https://acikveri.bizizmir.com/api/3/action/package_show?id=93c9248f-000f-4539-b79e-d775ed50d7fc) — `93c9248f-000f-4539-b79e-d775ed50d7fc`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('93c9248f-000f-4539-b79e-d775ed50d7fc'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izmirin-goc-verdigi-illere-gore-nufus-dagilimi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `e84ce896-0f58-4de8-b7a6-6468b9bd9e9c` | Verilen Göç | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/93c9248f-000f-4539-b79e-d775ed50d7fc/resource/e84ce896-0f58-4de8-b7a6-6468b9bd9e9c/download/izmirin-goc-veridigi-iller.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `27a097b3-bd19-4f50-b2ab-628d14576870` | Verilen Göç | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/93c9248f-000f-4539-b79e-d775ed50d7fc/resource/27a097b3-bd19-4f50-b2ab-628d14576870/download/izmirin-goc-veridigi-iller.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 152. İZSU Şube ve Vezne Bilgileri

- CKAN package: [izsu-sube-ve-vezne-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=80b9b0cc-10ce-456d-8630-b2a9512b92f7) — `80b9b0cc-10ce-456d-8630-b2a9512b92f7`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izsu.get_izsu_sube_list; izsu.get_izsu_vezne_list
- Generic interfaces: ckan.get_package('80b9b0cc-10ce-456d-8630-b2a9512b92f7'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: izsu.get_izsu_sube_list (src/izmir_open_data/endpoints/izsu.py:190; matching implemented URL https://openapi.izmir.bel.tr/api/izsu/subeler) | izsu.get_izsu_vezne_list (src/izmir_open_data/endpoints/izsu.py:198; matching implemented URL https://openapi.izmir.bel.tr/api/izsu/vezneler) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/izsu-sube-ve-vezne-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `2bd9d58d-1106-49e2-b45b-b619fb202df4` | Şubeler | API | False | [URL](https://openapi.izmir.bel.tr/api/izsu/subeler) | fetch_raw (HTTP response bytes); izsu.get_izsu_sube_list (src/izmir_open_data/endpoints/izsu.py:190; matching implemented URL https://openapi.izmir.bel.tr/api/izsu/subeler) |
| `1691b759-60b2-4f20-a74b-4e7b54426e88` | Vezneler | API | False | [URL](https://openapi.izmir.bel.tr/api/izsu/vezneler) | fetch_raw (HTTP response bytes); izsu.get_izsu_vezne_list (src/izmir_open_data/endpoints/izsu.py:198; matching implemented URL https://openapi.izmir.bel.tr/api/izsu/vezneler) |
| `ab24a4aa-203f-49fc-9ee6-6f08ae51ed23` | Şubeler | CSV | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-sube-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `fb9b9f66-69b3-4fb1-abcf-0c2e2ce2fc43` | Şubeler | XLSX | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-sube-bilgileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `ea75864e-6179-426f-a490-3763fc1a13a5` | Vezneler | CSV | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-vezne-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `fc0bc0e7-2684-48a4-970d-18bbf11ebbcd` | Vezneler | XLSX | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-vezne-bilgileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 153. İzsu Tarife Listesi

- CKAN package: [izsu-tarife-listesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=f1fb8079-e628-482e-b1ef-fdfcea5af542) — `f1fb8079-e628-482e-b1ef-fdfcea5af542`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f1fb8079-e628-482e-b1ef-fdfcea5af542'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (344042 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `0620b2ba-baf2-4431-a4dc-93a6d79d6832` | İzsu Tarife Listesi | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsu/tarife-listesi) | fetch_raw (HTTP response bytes) |

### 154. Ücretsiz-Kablosuz İnternet (WizmirNET) Bağlantı Noktaları

- CKAN package: [kablosuz-internet-baglanti-noktalari](https://acikveri.bizizmir.com/api/3/action/package_show?id=f91f98bd-bbd0-4333-85d3-9de8beb4f09c) — `f91f98bd-bbd0-4333-85d3-9de8beb4f09c`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: wizmirnet.get_list
- Generic interfaces: ckan.get_package('f91f98bd-bbd0-4333-85d3-9de8beb4f09c'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: wizmirnet.get_list (src/izmir_open_data/endpoints/wizmirnet.py:12; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/wizmirnetnoktalari) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/kablosuz-internet-baglanti-noktalari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `982875a4-2bb6-4178-8ee2-3f07641156bb` | Ücretsiz-kablosuz internet hizmet noktaları ve lokasyon bilgileri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/wizmirnetnoktalari) | fetch_raw (HTTP response bytes); wizmirnet.get_list (src/izmir_open_data/endpoints/wizmirnet.py:12; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/wizmirnetnoktalari) |
| `60ca8451-d6d2-419f-b533-ab92bd5955b2` | Kablosuz İnternet (WizmirNET) Noktaları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f91f98bd-bbd0-4333-85d3-9de8beb4f09c/resource/60ca8451-d6d2-419f-b533-ab92bd5955b2/download/izbb-wizmirnet-noktalari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `a095c3ef-9e91-43b5-9c79-b9cc4937051e` | Kablosuz İnternet (WizmirNET) Noktaları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/f91f98bd-bbd0-4333-85d3-9de8beb4f09c/resource/a095c3ef-9e91-43b5-9c79-b9cc4937051e/download/izbb-wizmirnet-noktalari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 155. Kablosuz İnternet (WizmirNet) Lokasyon Bazlı Günlük Oturum Sayısı

- CKAN package: [kablosuz-internet-wizmirnet](https://acikveri.bizizmir.com/api/3/action/package_show?id=9d1878e2-1dfd-4a32-8de2-210b056a0647) — `9d1878e2-1dfd-4a32-8de2-210b056a0647`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('9d1878e2-1dfd-4a32-8de2-210b056a0647'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/kablosuz-internet-wizmirnet

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a75de1ca-296c-454f-baa6-7aa5f7bd0f0b` | 2021 Yılı Açılan Oturum Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9d1878e2-1dfd-4a32-8de2-210b056a0647/resource/a75de1ca-296c-454f-baa6-7aa5f7bd0f0b/download/2021-wizmirnet-oturum-bilgilri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `68a5da19-edd6-4e55-835b-018af41f2918` | 2020 Yılı Açılan Oturum Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9d1878e2-1dfd-4a32-8de2-210b056a0647/resource/68a5da19-edd6-4e55-835b-018af41f2918/download/2020-wizmirnet-oturum-bilgilri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `b534fbfd-39ab-4cce-aba2-e1dd60238681` | 2019 Yılı Açılan Oturum Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9d1878e2-1dfd-4a32-8de2-210b056a0647/resource/b534fbfd-39ab-4cce-aba2-e1dd60238681/download/2019-yl-wizmirnet-oturum-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `1667beee-6516-4b67-aa1e-d8b2e8755a52` | 2018 Yılı Açılan Oturum Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9d1878e2-1dfd-4a32-8de2-210b056a0647/resource/1667beee-6516-4b67-aa1e-d8b2e8755a52/download/2018-yl-wizmirnet-oturum-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `07f70db0-0852-4d1b-b858-8c34611b9559` | 2022 Yılı Açılan Oturum Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9d1878e2-1dfd-4a32-8de2-210b056a0647/resource/07f70db0-0852-4d1b-b858-8c34611b9559/download/2022-wizmirnet-oturum-bilgilri.csv.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `571eba4d-fb8a-436f-9209-9d07831f5146` | 2023 Yılı Açılan Oturum Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9d1878e2-1dfd-4a32-8de2-210b056a0647/resource/571eba4d-fb8a-436f-9209-9d07831f5146/download/2023-wizmirnet-oturum-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `f883883b-b646-429e-b0d4-96d89a79e12d` | 2024 Yılı Açılan Oturum Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9d1878e2-1dfd-4a32-8de2-210b056a0647/resource/f883883b-b646-429e-b0d4-96d89a79e12d/download/wizmirnet-oturum-bilgileri-2024.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 156. Kaç Durak Uygulaması

- CKAN package: [kac-durak-uygulamasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=4e7b5f5f-5352-4f9b-8f68-657c9842aeef) — `4e7b5f5f-5352-4f9b-8f68-657c9842aeef`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('4e7b5f5f-5352-4f9b-8f68-657c9842aeef'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://www.kacdurak.com/izmir/

### 157. Kadın Dayanışma Merkezi

- CKAN package: [kadin-danisma-merkezi-verilen-hizmet-detay-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=8cd992d5-1aed-4cdf-8c56-a163347b7aa8) — `8cd992d5-1aed-4cdf-8c56-a163347b7aa8`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('8cd992d5-1aed-4cdf-8c56-a163347b7aa8'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/kadin-danisma-merkezi-verilen-hizmet-detay-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `67027a58-9563-4dff-bd3f-e12a1104e04f` | Kadın Dayanışma Merkezi Hizmet Verileri | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/8cd992d5-1aed-4cdf-8c56-a163347b7aa8/resource/67027a58-9563-4dff-bd3f-e12a1104e04f/download/kadn_dayansma_hizmet_verileri.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `b7c6062b-27e5-44e1-89f2-121628748311` | Kadın Dayanışma Merkezi Hizmet Verileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/8cd992d5-1aed-4cdf-8c56-a163347b7aa8/resource/b7c6062b-27e5-44e1-89f2-121628748311/download/kadn_dayansma_merkezi_hizmet_verileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 158. Kadın Dayanışma Merkezinde Verilen Destek Hizmetleri

- CKAN package: [kadin-danisma-merkezinde-verilen-destekler](https://acikveri.bizizmir.com/api/3/action/package_show?id=5d9f1fd3-264d-45c2-aaaa-c11928544084) — `5d9f1fd3-264d-45c2-aaaa-c11928544084`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('5d9f1fd3-264d-45c2-aaaa-c11928544084'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/kadin-danisma-merkezinde-verilen-destekler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `5104632a-f3ae-450e-8082-59b4916a8a95` | KDM Hizmet Verileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/5d9f1fd3-264d-45c2-aaaa-c11928544084/resource/5104632a-f3ae-450e-8082-59b4916a8a95/download/kdm-destek-hizmeleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 159. Kadın Sığınmaevi

- CKAN package: [kadin-siginmaevi-istatistikleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=22292ed1-7eeb-47d6-9136-8f4321b438c2) — `22292ed1-7eeb-47d6-9136-8f4321b438c2`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('22292ed1-7eeb-47d6-9136-8f4321b438c2'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/kadin-siginmaevi-istatistikleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d0b83fe2-fa1e-497d-9257-0c628ca52c7d` | Kadın Sığınmaevi İstatistikleri | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/22292ed1-7eeb-47d6-9136-8f4321b438c2/resource/d0b83fe2-fa1e-497d-9257-0c628ca52c7d/download/kadn_sgnmaevi_istatsikleri.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `efe5b775-2e36-4995-9a27-e79ecce110d4` | Kadın Sığınmaevi İstatistikleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/22292ed1-7eeb-47d6-9136-8f4321b438c2/resource/efe5b775-2e36-4995-9a27-e79ecce110d4/download/kadn_sgnma_evi_istatistikler.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 160. Kamu Kurum ve Kuruluşları

- CKAN package: [kamu-kurum-ve-kuruluslari](https://acikveri.bizizmir.com/api/3/action/package_show?id=d6323c0a-5427-4680-ac33-3e53e4db0c06) — `d6323c0a-5427-4680-ac33-3e53e4db0c06`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: egitim.get_halk_egitim_list; egitim.get_milli_egitim_list; kamu.get_bankalar_list; kamu.get_belediyeler_list; kamu.get_bolge_mudurlukleri_list; kamu.get_defterdarliklar_list; kamu.get_dernekler_list; kamu.get_evlendirme_daireleri_list; kamu.get_il_ilce_mudurlukleri_list; kamu.get_konsolosluklar_list; kamu.get_meslek_odalari_list; kamu.get_noterler_list; kamu.get_nufus_mudurlukleri_list; kamu.get_ptt_list; kamu.get_turizm_danisma_list; kamu.get_vergi_daireleri_list
- Generic interfaces: ckan.get_package('d6323c0a-5427-4680-ac33-3e53e4db0c06'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: egitim.get_halk_egitim_list success
- Evidence: egitim.get_halk_egitim_list (src/izmir_open_data/endpoints/egitim.py:31; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/halkegitim) | egitim.get_milli_egitim_list (src/izmir_open_data/endpoints/egitim.py:87; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/milliegitim) | kamu.get_bankalar_list (src/izmir_open_data/endpoints/kamu.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/bankalar) | kamu.get_belediyeler_list (src/izmir_open_data/endpoints/kamu.py:18; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/belediyeler) | kamu.get_bolge_mudurlukleri_list (src/izmir_open_data/endpoints/kamu.py:26; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/bolgemudurlukleri) | kamu.get_defterdarliklar_list (src/izmir_open_data/endpoints/kamu.py:34; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/defterdarliklar) | kamu.get_dernekler_list (src/izmir_open_data/endpoints/kamu.py:42; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/dernekler) | kamu.get_evlendirme_daireleri_list (src/izmir_open_data/endpoints/kamu.py:50; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/evlendirmedaireleri) | kamu.get_il_ilce_mudurlukleri_list (src/izmir_open_data/endpoints/kamu.py:58; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ilveilcemudurlukleri) | kamu.get_konsolosluklar_list (src/izmir_open_data/endpoints/kamu.py:74; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/konsolosluklar) | kamu.get_meslek_odalari_list (src/izmir_open_data/endpoints/kamu.py:82; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/meslekodalari) | kamu.get_noterler_list (src/izmir_open_data/endpoints/kamu.py:90; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/noterler) | kamu.get_nufus_mudurlukleri_list (src/izmir_open_data/endpoints/kamu.py:98; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/nufusmudurlukleri) | kamu.get_ptt_list (src/izmir_open_data/endpoints/kamu.py:106; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ptt) | kamu.get_turizm_danisma_list (src/izmir_open_data/endpoints/kamu.py:114; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/turizmdanisma) | kamu.get_vergi_daireleri_list (src/izmir_open_data/endpoints/kamu.py:122; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/vergidaireleri) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/kamu-kurum-ve-kuruluslari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `84b494fd-b056-49ea-b43d-e348de46d541` | Bankalar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/bankalar) | fetch_raw (HTTP response bytes); kamu.get_bankalar_list (src/izmir_open_data/endpoints/kamu.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/bankalar) |
| `9b8493b0-d0df-449e-8f4b-a11aaf537687` | Belediyeler ve Hizmet Noktaları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/belediyeler) | fetch_raw (HTTP response bytes); kamu.get_belediyeler_list (src/izmir_open_data/endpoints/kamu.py:18; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/belediyeler) |
| `98d32787-0e03-4867-943d-51a427f880d2` | Bölge Müdürlükleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/bolgemudurlukleri) | fetch_raw (HTTP response bytes); kamu.get_bolge_mudurlukleri_list (src/izmir_open_data/endpoints/kamu.py:26; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/bolgemudurlukleri) |
| `0c6ef50b-1fe6-4fc8-aede-036d77025edb` | Konsolosluklar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/konsolosluklar) | fetch_raw (HTTP response bytes); kamu.get_konsolosluklar_list (src/izmir_open_data/endpoints/kamu.py:74; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/konsolosluklar) |
| `460a7100-aa74-41ba-bbee-e1c122575f3b` | Evlendirme Daireleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/evlendirmedaireleri) | fetch_raw (HTTP response bytes); kamu.get_evlendirme_daireleri_list (src/izmir_open_data/endpoints/kamu.py:50; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/evlendirmedaireleri) |
| `f51a119f-b585-4260-b424-d63e6ec761c2` | Meslek Odaları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/meslekodalari) | fetch_raw (HTTP response bytes); kamu.get_meslek_odalari_list (src/izmir_open_data/endpoints/kamu.py:82; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/meslekodalari) |
| `ff5bac9e-cf0e-434f-b0fe-03094817a208` | Noterler | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/noterler) | fetch_raw (HTTP response bytes); kamu.get_noterler_list (src/izmir_open_data/endpoints/kamu.py:90; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/noterler) |
| `057b4c1a-0957-417a-b4b3-c7ba7842e55e` | Halk Eğitim Müdürlükleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/halkegitim) | fetch_raw (HTTP response bytes); egitim.get_halk_egitim_list (src/izmir_open_data/endpoints/egitim.py:31; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/halkegitim) |
| `a1fb2234-bb64-47af-a4d6-98149903e5b4` | Nüfus Müdürlükleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/nufusmudurlukleri) | fetch_raw (HTTP response bytes); kamu.get_nufus_mudurlukleri_list (src/izmir_open_data/endpoints/kamu.py:98; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/nufusmudurlukleri) |
| `39f8068f-f60b-440f-a6dd-231e01e8ef5d` | Turizm Danışma Müdürlükleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/turizmdanisma) | fetch_raw (HTTP response bytes); kamu.get_turizm_danisma_list (src/izmir_open_data/endpoints/kamu.py:114; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/turizmdanisma) |
| `9876511c-243c-49d9-9831-631ba15e3895` | Vergi Daireleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/vergidaireleri) | fetch_raw (HTTP response bytes); kamu.get_vergi_daireleri_list (src/izmir_open_data/endpoints/kamu.py:122; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/vergidaireleri) |
| `31c34527-1a4c-43d4-b0b4-14221cc2e109` | PTT (Posta ve Telgraf Teşkilatı) | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/ptt) | fetch_raw (HTTP response bytes); kamu.get_ptt_list (src/izmir_open_data/endpoints/kamu.py:106; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ptt) |
| `d6cdc359-d05e-4d4d-a922-5645e6264cf3` | Milli Eğitim Müdürlükleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/milliegitim) | fetch_raw (HTTP response bytes); egitim.get_milli_egitim_list (src/izmir_open_data/endpoints/egitim.py:87; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/milliegitim) |
| `e4d06dc6-a7d2-47e2-8d84-280d627018bf` | İl ve İlçe Müdürlükleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/ilveilcemudurlukleri) | fetch_raw (HTTP response bytes); kamu.get_il_ilce_mudurlukleri_list (src/izmir_open_data/endpoints/kamu.py:58; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ilveilcemudurlukleri) |
| `187c9a41-56cf-412d-a993-6671344236ab` | Defterdarlıklar ve Mal Müdürlükleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/defterdarliklar) | fetch_raw (HTTP response bytes); kamu.get_defterdarliklar_list (src/izmir_open_data/endpoints/kamu.py:34; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/defterdarliklar) |
| `febc9432-5f49-4317-ae4c-a182b895e767` | Dernekler | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/dernekler) | fetch_raw (HTTP response bytes); kamu.get_dernekler_list (src/izmir_open_data/endpoints/kamu.py:42; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/dernekler) |

### 161. Kaplıcalar Konum Verisi

- CKAN package: [kaplicalar-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=15701da8-fda9-43f8-95f4-f1dcbfff7879) — `15701da8-fda9-43f8-95f4-f1dcbfff7879`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: plaj.get_kaplicalar_list
- Generic interfaces: ckan.get_package('15701da8-fda9-43f8-95f4-f1dcbfff7879'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: plaj.get_kaplicalar_list success
- Evidence: plaj.get_kaplicalar_list (src/izmir_open_data/endpoints/plaj.py:28; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kaplicalar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/kaplicalar-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `9240e109-5805-44ed-b9ed-83269a9575f5` | Kaplıcalar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/kaplicalar) | fetch_raw (HTTP response bytes); plaj.get_kaplicalar_list (src/izmir_open_data/endpoints/plaj.py:28; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kaplicalar) |

### 162. Kardeş Kentler

- CKAN package: [kardes-kentler](https://acikveri.bizizmir.com/api/3/action/package_show?id=cce936fb-9746-4e06-92a7-68ac0c445128) — `cce936fb-9746-4e06-92a7-68ac0c445128`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('cce936fb-9746-4e06-92a7-68ac0c445128'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: http://acikveri.bizizmir.com/dataset/kardes-kentler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `165358a6-a4fe-48df-9e3b-e6a310329d96` | Kardeş Kentler  | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/cce936fb-9746-4e06-92a7-68ac0c445128/resource/165358a6-a4fe-48df-9e3b-e6a310329d96/download/kardes-kentler.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `c351510c-107c-4ab5-bc62-dc6b27834ca7` | Kardeş Kentler  | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/cce936fb-9746-4e06-92a7-68ac0c445128/resource/c351510c-107c-4ab5-bc62-dc6b27834ca7/download/kardes-kentler.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 163. Kestane Kanseri İle Mücadele Desteği

- CKAN package: [kestane-kanseri-ile-mucadele-destegi](https://acikveri.bizizmir.com/api/3/action/package_show?id=af143ed9-1f94-46e5-9060-4c30db27ed86) — `af143ed9-1f94-46e5-9060-4c30db27ed86`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('af143ed9-1f94-46e5-9060-4c30db27ed86'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/kestane-kanseri-ile-mucadele-destegi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `78a7e48a-18c2-4d0d-93e1-96d76c55433c` | Kestane Kanseri Malzeme Miktarı | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/af143ed9-1f94-46e5-9060-4c30db27ed86/resource/78a7e48a-18c2-4d0d-93e1-96d76c55433c/download/kestane_kanseri_malzeme_miktar.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `8c495959-c39a-4495-a7c3-20a7b7537af5` | Kestane Kanseri Malzeme Miktarı | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/af143ed9-1f94-46e5-9060-4c30db27ed86/resource/8c495959-c39a-4495-a7c3-20a7b7537af5/download/kestane_kanseri-veri_seti.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 164. Kısırlaştırılan Sahipsiz Hayvanlara Ait Veriler

- CKAN package: [kisirlastirilan-sokak-hayvanlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=a7120f64-e2d3-4a13-99d2-112ba4a70785) — `a7120f64-e2d3-4a13-99d2-112ba4a70785`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('a7120f64-e2d3-4a13-99d2-112ba4a70785'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/kisirlastirilan-sokak-hayvanlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `bcc9e289-1a47-4f2c-ad81-5d777eb82dd6` | Kısırlaştırılan Sahipsiz Hayvanlar Verisi | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/a7120f64-e2d3-4a13-99d2-112ba4a70785/resource/bcc9e289-1a47-4f2c-ad81-5d777eb82dd6/download/ksrlatrlan-sokak-hayvanlar-verisi.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `0c8b2359-b6dd-4f9d-b337-0b71becbd626` | Kısırlaştırılan Sahipsiz Hayvanlar Verisi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/a7120f64-e2d3-4a13-99d2-112ba4a70785/resource/0c8b2359-b6dd-4f9d-b337-0b71becbd626/download/kisirlastirilan-hayvan-sayisi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 165. Körfez Değerleri İzleme

- CKAN package: [korfez-degerleri-izleme](https://acikveri.bizizmir.com/api/3/action/package_show?id=f0d0fea4-6580-4b16-9aca-5875f4c6a0db) — `f0d0fea4-6580-4b16-9aca-5875f4c6a0db`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f0d0fea4-6580-4b16-9aca-5875f4c6a0db'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/korfez-degerleri-izleme

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c7edfdc6-3f0a-43f4-bdda-c136e32d3658` | Körfez Ölçüm Değerleri | CSV | True | [URL](https://openfiles.izmir.bel.tr/100187/docs/izbb-korfez-olcum-degerleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 166. Körfez Değerleri İzleme İstasyonları Konum Verisi

- CKAN package: [korfez-degerleri-izleme-istasyonlari-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=01f8b289-159f-4234-964e-cc483ff4c5ba) — `01f8b289-159f-4234-964e-cc483ff4c5ba`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('01f8b289-159f-4234-964e-cc483ff4c5ba'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/korfez-degerleri-izleme-istasyonlari-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `48025ac5-310c-49dc-aa5c-2a82ce26485e` | Körfez Değerleri İzleme Ölçüm İstasyonları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/01f8b289-159f-4234-964e-cc483ff4c5ba/resource/48025ac5-310c-49dc-aa5c-2a82ce26485e/download/korfez-olcum-istasyonlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 167. Köşk ve Konaklar Konum Verisi

- CKAN package: [kosk-ve-konaklar-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=48cc0e8d-0d08-47a6-a077-33d382355025) — `48cc0e8d-0d08-47a6-a077-33d382355025`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tarihi.get_kosk_ve_konaklar_list
- Generic interfaces: ckan.get_package('48cc0e8d-0d08-47a6-a077-33d382355025'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: tarihi.get_kosk_ve_konaklar_list success
- Evidence: tarihi.get_kosk_ve_konaklar_list (src/izmir_open_data/endpoints/tarihi.py:26; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/koskvekonaklar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/kosk-ve-konaklar-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `e14f35d5-38b9-4613-8098-c39193e52384` | Köşk ve Konaklar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/koskvekonaklar) | fetch_raw (HTTP response bytes); tarihi.get_kosk_ve_konaklar_list (src/izmir_open_data/endpoints/tarihi.py:26; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/koskvekonaklar) |

### 168. Kruvaziyer Gemi Bilgileri

- CKAN package: [kruvaziyer-gemi-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=f51fae86-2d9e-4279-acca-853b37e543a2) — `f51fae86-2d9e-4279-acca-853b37e543a2`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f51fae86-2d9e-4279-acca-853b37e543a2'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: http://acikveri.bizizmir.com/dataset/kruvaziyer-gemi-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `bc35acd2-1b20-4a76-81cd-6f29f1a01612` | Kruvaziyer Gemi Bilgileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/f51fae86-2d9e-4279-acca-853b37e543a2/resource/bc35acd2-1b20-4a76-81cd-6f29f1a01612/download/kruvaziyer-gemi-bilgileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `15a07113-80dd-4e28-9ff3-5284a1512a9e` | Kruvaziyer Gemi Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f51fae86-2d9e-4279-acca-853b37e543a2/resource/15a07113-80dd-4e28-9ff3-5284a1512a9e/download/kruvaziyer-gemi-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 169. Küçükbaş Hayvan Desteği

- CKAN package: [kucukbas-hayvan-dagitimi](https://acikveri.bizizmir.com/api/3/action/package_show?id=7de870af-81ff-4dd4-af68-2c41e0aeecf9) — `7de870af-81ff-4dd4-af68-2c41e0aeecf9`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('7de870af-81ff-4dd4-af68-2c41e0aeecf9'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/kucukbas-hayvan-dagitimi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `3a5e54ad-5b71-44e0-82de-1441ca4b94e0` | Küçükbaş Hayvan Dağıtımı | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/7de870af-81ff-4dd4-af68-2c41e0aeecf9/resource/3a5e54ad-5b71-44e0-82de-1441ca4b94e0/download/tarmsal-hizmetler-dairesi-bakanl-tarmsal-projeler-ube-mudurluu-kucukba-hayvan-destei-verileri.xlsx) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 170. Kule, Anıt ve Heykeller Konum Verisi

- CKAN package: [kule-anit-ve-heykeller-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=84313005-1576-432c-aa26-616e9f824dbc) — `84313005-1576-432c-aa26-616e9f824dbc`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tarihi.get_kule_anit_heykeller_list
- Generic interfaces: ckan.get_package('84313005-1576-432c-aa26-616e9f824dbc'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: tarihi.get_kule_anit_heykeller_list success
- Evidence: tarihi.get_kule_anit_heykeller_list (src/izmir_open_data/endpoints/tarihi.py:33; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kuleanitveheykeller) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/kule-anit-ve-heykeller-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `dd445a8c-fc52-4c67-8170-a3adeaa31c74` | Kule, Anıt ve Heykeller | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/kuleanitveheykeller) | fetch_raw (HTTP response bytes); tarihi.get_kule_anit_heykeller_list (src/izmir_open_data/endpoints/tarihi.py:33; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kuleanitveheykeller) |

### 171. Kültür Sanat Etkinlikleri

- CKAN package: [kultur-sanat-etkinlikleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=1674e5da-1ad1-47d4-80ef-cd3ac88cc697) — `1674e5da-1ad1-47d4-80ef-cd3ac88cc697`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('1674e5da-1ad1-47d4-80ef-cd3ac88cc697'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: etkinlikler.get_list (src/izmir_open_data/endpoints/etkinlikler.py:22; implemented targets: https://openapi.izmir.bel.tr/api/ibb/kultursanat/etkinlikler; no current resource URL/active UUID match) | etkinlikler.get_etkinlik_by_id (src/izmir_open_data/endpoints/etkinlikler.py:30; implemented targets: https://openapi.izmir.bel.tr/api/ibb/kultursanat/etkinlikler/{}; no current resource URL/active UUID match)
- Published external link: https://acikveri.bizizmir.com/dataset/kultur-sanat-etkinlikleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `dc8bb373-5154-444b-8289-e7d5f309672b` | Güncel Kültür Sanat Etkinlik Listesi | API | False | [URL](https://acikveriwapi.izmir.bel.tr/KulturSanat/EtkinlikleriGetir) | fetch_raw (HTTP response bytes) |
| `8029d138-1670-4f05-8f07-b2d13dc11eb5` | Kültür Sanat Etkinlik Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/109612/docs/izbb-kultursanat-etkinlikleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `6ab2ee1b-acac-498e-a053-d368edb1f51a` | Kültür Sanat Etkinlik Bilgileri | XLSX | True | [URL](https://openfiles.izmir.bel.tr/109612/docs/izbb-kultursanat-etkinlikleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 172. Kültür ve Sanat Merkezleri

- CKAN package: [kultur-ve-sanat-merkezleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=a650ab9d-089b-4e6d-955a-136f68241fb6) — `a650ab9d-089b-4e6d-955a-136f68241fb6`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: kutuphane.get_galeri_ve_salonlar_list; kutuphane.get_kultur_merkezleri_list; kutuphane.get_opera_ve_bale_list; kutuphane.get_senfoni_orkestrasi_list; kutuphane.get_sinemalar_list; kutuphane.get_tiyatrolar_list
- Generic interfaces: ckan.get_package('a650ab9d-089b-4e6d-955a-136f68241fb6'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: kutuphane.get_galeri_ve_salonlar_list success
- Evidence: kutuphane.get_kultur_merkezleri_list (src/izmir_open_data/endpoints/kutuphane.py:18; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kulturmerkezleri) | kutuphane.get_opera_ve_bale_list (src/izmir_open_data/endpoints/kutuphane.py:26; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/operavebale) | kutuphane.get_galeri_ve_salonlar_list (src/izmir_open_data/endpoints/kutuphane.py:34; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/galerivesalonlar) | kutuphane.get_senfoni_orkestrasi_list (src/izmir_open_data/endpoints/kutuphane.py:42; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/senfoniorkestrasi) | kutuphane.get_sinemalar_list (src/izmir_open_data/endpoints/kutuphane.py:50; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/sinemalar) | kutuphane.get_tiyatrolar_list (src/izmir_open_data/endpoints/kutuphane.py:58; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/tiyatrolar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/kultur-ve-sanat-merkezleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `40b92971-052d-4f9e-b456-6b0c88cfa695` | İzmir Devlet Senfoni Orkestrasının Coğrafi Konumu | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/senfoniorkestrasi) | fetch_raw (HTTP response bytes); kutuphane.get_senfoni_orkestrasi_list (src/izmir_open_data/endpoints/kutuphane.py:42; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/senfoniorkestrasi) |
| `d2e1bd4e-03f0-4073-bb26-9a987020c90f` | Sanat Galerisi, Sergi Salonları Hakkında Bilgi ve Coğrafi Konumları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/galerivesalonlar) | fetch_raw (HTTP response bytes); kutuphane.get_galeri_ve_salonlar_list (src/izmir_open_data/endpoints/kutuphane.py:34; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/galerivesalonlar) |
| `f72dc365-f397-4d49-9dd0-94607dddbe4e` | İzmir Devlet Opera ve Balesi Hakkında Bilgi ve Coğrafi Konumu | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/operavebale) | fetch_raw (HTTP response bytes); kutuphane.get_opera_ve_bale_list (src/izmir_open_data/endpoints/kutuphane.py:26; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/operavebale) |
| `25bfd614-0efa-47e9-b973-5b1f2b95cb40` | Kültür Merkezleri Hakkında Bilgi ve Coğrafi Konumları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/kulturmerkezleri) | fetch_raw (HTTP response bytes); kutuphane.get_kultur_merkezleri_list (src/izmir_open_data/endpoints/kutuphane.py:18; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kulturmerkezleri) |
| `cc2550be-a459-43df-8b7c-257b3749f572` | Sinemalar Hakkında Bilgi ve Coğrafi Konumları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/sinemalar) | fetch_raw (HTTP response bytes); kutuphane.get_sinemalar_list (src/izmir_open_data/endpoints/kutuphane.py:50; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/sinemalar) |
| `53a0c5fb-ee3c-4927-9f18-1767fb17d144` | Tiyatrolar Hakkında Bilgi ve Coğrafi Konumları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/tiyatrolar) | fetch_raw (HTTP response bytes); kutuphane.get_tiyatrolar_list (src/izmir_open_data/endpoints/kutuphane.py:58; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/tiyatrolar) |

### 173. Kütüphaneler

- CKAN package: [kutuphaneler](https://acikveri.bizizmir.com/api/3/action/package_show?id=81417b2d-1b43-42ee-9f3d-a49b5b7b28f9) — `81417b2d-1b43-42ee-9f3d-a49b5b7b28f9`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: kutuphane.get_kutuphaneler_list
- Generic interfaces: ckan.get_package('81417b2d-1b43-42ee-9f3d-a49b5b7b28f9'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: kutuphane.get_kutuphaneler_list success
- Evidence: kutuphane.get_kutuphaneler_list (src/izmir_open_data/endpoints/kutuphane.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kutuphaneler) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/kutuphaneler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `36ca40ea-e3af-4e77-8884-e97ab1a29016` | Kütüphaneler Hakkında Bilgi ve Coğrafi Konumları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/kutuphaneler) | fetch_raw (HTTP response bytes); kutuphane.get_kutuphaneler_list (src/izmir_open_data/endpoints/kutuphane.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kutuphaneler) |

### 174. Kuzey ve Güney Alanları Bakım Şube Müdürlükleri Sorumluluğunda Bulunan Park Sayısı

- CKAN package: [kuzey-guney-alani-park-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=72a1e584-ac48-41b1-b993-12c6f1cd1a63) — `72a1e584-ac48-41b1-b993-12c6f1cd1a63`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('72a1e584-ac48-41b1-b993-12c6f1cd1a63'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/kuzey-guney-alani-park-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `ab95e4b0-8db3-40b3-8de8-494d57a3135e` | Güney Alanları Bakım Şube Müdürlüğü Sorumluluğunda Bulunan Parklar | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/72a1e584-ac48-41b1-b993-12c6f1cd1a63/resource/ab95e4b0-8db3-40b3-8de8-494d57a3135e/download/guneyparklarr.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `63962b2c-b58a-4694-b289-76e0e9590472` | Güney Alanları Bakım Şube Müdürlüğü Sorumluluğunda Bulunan Parklar | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/72a1e584-ac48-41b1-b993-12c6f1cd1a63/resource/63962b2c-b58a-4694-b289-76e0e9590472/download/guneyparklar.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `ce856a4d-b898-4876-afe5-ecfaba74bdcf` | Kuzey Alanları Bakım Şube Müdürlüğü Sorumluluğunda Bulunan Parklar | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/72a1e584-ac48-41b1-b993-12c6f1cd1a63/resource/ce856a4d-b898-4876-afe5-ecfaba74bdcf/download/kuzeyparklar.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `8c923c96-d23f-46a9-b8c3-668150d993cd` | Kuzey Alanları Bakım Şube Müdürlüğü Sorumluluğunda Bulunan Parklar | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/72a1e584-ac48-41b1-b993-12c6f1cd1a63/resource/8c923c96-d23f-46a9-b8c3-668150d993cd/download/kuzeyparklar.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `af198e58-d147-4ad5-95e2-a5525006c7de` | Kültürpark Şube Müdürlüğü | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/72a1e584-ac48-41b1-b993-12c6f1cd1a63/resource/af198e58-d147-4ad5-95e2-a5525006c7de/download/kulturpark.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 175. Lisanssız Güneş Enerji Santralleri Listesi

- CKAN package: [lisanssiz-gunes-enerji-santralleri-listesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=82e1aa7d-19a3-4d8e-a657-3ecbef536b83) — `82e1aa7d-19a3-4d8e-a657-3ecbef536b83`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('82e1aa7d-19a3-4d8e-a657-3ecbef536b83'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/lisanssiz-gunes-enerji-santralleri-listesi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `7b32c697-d973-425d-8613-d675bafc99e7` | Lisanssız Güneş Enerji Santralleri Listesi | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/82e1aa7d-19a3-4d8e-a657-3ecbef536b83/resource/7b32c697-d973-425d-8613-d675bafc99e7/download/lisanssz-ges-santralleri2025.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `b7db1a8b-5731-460d-839d-92febd157b15` | Lisansız Güneş Enerjileri Santralleri Listesi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/82e1aa7d-19a3-4d8e-a657-3ecbef536b83/resource/b7db1a8b-5731-460d-839d-92febd157b15/download/lisanssz-gunes-enerji-santralleri-listesi.xls) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 176. Masalevleri

- CKAN package: [masalevleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=ab93c8bc-9e90-472c-bff0-724cc12c8dc6) — `ab93c8bc-9e90-472c-bff0-724cc12c8dc6`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('ab93c8bc-9e90-472c-bff0-724cc12c8dc6'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/masalevleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a59f40b6-e0db-495e-b7f6-db53e246e98a` | Masalevleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/ab93c8bc-9e90-472c-bff0-724cc12c8dc6/resource/a59f40b6-e0db-495e-b7f6-db53e246e98a/download/masal-evleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `72c93bd2-d0c6-4f1e-a90b-0412fca21f04` | Masalevleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/ab93c8bc-9e90-472c-bff0-724cc12c8dc6/resource/72c93bd2-d0c6-4f1e-a90b-0412fca21f04/download/masal-evleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 177. Maskematik Satış Adetleri

- CKAN package: [maskematik-satis-adetleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=ff8187a7-f855-42e6-91b9-0100cb6e93f3) — `ff8187a7-f855-42e6-91b9-0100cb6e93f3`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('ff8187a7-f855-42e6-91b9-0100cb6e93f3'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/maskematik-satis-adetleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `bafa3ad3-d466-49da-8e19-94b1466c679b` | Maskematik Satış Adetleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/ff8187a7-f855-42e6-91b9-0100cb6e93f3/resource/bafa3ad3-d466-49da-8e19-94b1466c679b/download/maskematik-satis-adetleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 178. Mavi Bayraklı Plajlar Konum Verisi

- CKAN package: [mavi-bayrakli-plajlar](https://acikveri.bizizmir.com/api/3/action/package_show?id=bfdb8be6-737c-4b07-a1d7-21f7f9cf3ee3) — `bfdb8be6-737c-4b07-a1d7-21f7f9cf3ee3`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('bfdb8be6-737c-4b07-a1d7-21f7f9cf3ee3'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (13936 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/mavi-bayrakli-plajlar

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `95815397-9cb1-4730-b5f3-0826db6fa38c` | Mavi Bayraklı Plajlar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/mavibayrakplajlar) | fetch_raw (HTTP response bytes) |

### 179. Meclis Üyeleri

- CKAN package: [meclis-uyeleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=c70ac921-230f-49f4-b39f-cc595f59701b) — `c70ac921-230f-49f4-b39f-cc595f59701b`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('c70ac921-230f-49f4-b39f-cc595f59701b'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (24512 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: http://acikveri.bizizmir.com/dataset/meclis-uyeleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `5ec4f015-d2ff-4fc7-a91d-dda03961c26b` | Meclis Üyeleri | API | False | [URL](https://acikveriwapi.izmir.bel.tr/IzBel/MeclisUyeleriniGetir) | fetch_raw (HTTP response bytes) |

### 180. Medeni Durum ve Cinsiyete Göre Mahalle Nüfusları

- CKAN package: [medeni-durum-ve-cinsiyete-gore-mahalle-nufuslari](https://acikveri.bizizmir.com/api/3/action/package_show?id=6a5d10cd-609e-4c68-8293-e9c0d8a1a126) — `6a5d10cd-609e-4c68-8293-e9c0d8a1a126`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('6a5d10cd-609e-4c68-8293-e9c0d8a1a126'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/medeni-durum-ve-cinsiyete-gore-mahalle-nufuslari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `61cf5be2-2ce9-41b4-9f07-b65db464f861` | 2023 Medeni Durum ve Cinsiyete Göre Mahalle Nüfusları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/6a5d10cd-609e-4c68-8293-e9c0d8a1a126/resource/61cf5be2-2ce9-41b4-9f07-b65db464f861/download/medeni-durum-cinsiyete-gore-mahalle-nufuslari-1.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `7d6bc208-1225-4816-a8ef-62d0f4475e48` | 2023 Medeni Durum ve Cinsiyete Göre Mahalle Nüfusları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/6a5d10cd-609e-4c68-8293-e9c0d8a1a126/resource/7d6bc208-1225-4816-a8ef-62d0f4475e48/download/medeni-durum-cinsiyete-gore-mahalle-nufuslari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `826a1022-0d62-40a4-a3f6-4ab1b5dac11b` | 2022 Medeni Durum ve Cinsiyete Göre Mahalle Nüfusları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/6a5d10cd-609e-4c68-8293-e9c0d8a1a126/resource/826a1022-0d62-40a4-a3f6-4ab1b5dac11b/download/medeni-durum-cinsiyete-gore-mahalle-nufuslari-2022.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `35d05a38-66fe-45f4-9c2d-4da1ca1b736c` | 2022 Medeni Durum ve Cinsiyete Göre Mahalle Nüfusları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/6a5d10cd-609e-4c68-8293-e9c0d8a1a126/resource/35d05a38-66fe-45f4-9c2d-4da1ca1b736c/download/medeni-durum-cinsiyete-gore-mahalle-nufuslari-2022.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 181. Meslek Fabrikası Kurs Merkezleri

- CKAN package: [meslek-fabrikasi-kurs-merkezleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=2dc6ce88-b13b-4fd2-b6ef-d840c40d7770) — `2dc6ce88-b13b-4fd2-b6ef-d840c40d7770`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('2dc6ce88-b13b-4fd2-b6ef-d840c40d7770'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/meslek-fabrikasi-kurs-merkezleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `2955ac59-aeac-425a-bb3e-b975cd5d3df1` | Meslek Fabrikası Kurs Merkezleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/2dc6ce88-b13b-4fd2-b6ef-d840c40d7770/resource/2955ac59-aeac-425a-bb3e-b975cd5d3df1/download/izbb-mfab-kurs-merkezleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `ad27f41e-6fc3-4d6c-b8ba-d8f47b9bae0f` | Meslek Fabrikası Kurs Merkezleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/2dc6ce88-b13b-4fd2-b6ef-d840c40d7770/resource/ad27f41e-6fc3-4d6c-b8ba-d8f47b9bae0f/download/izbb-mfab-kurs-merkezleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `53f0adee-89f7-43ba-ab84-b9087fc6a00a` | Meslek Fabrikası Kurs Merkezleri | api | False | [URL](https://acikveriwapi.izmir.bel.tr/IzBel/MeslekFabrikasiKursMerkezleriniGetir) | fetch_raw (HTTP response bytes) |

### 182. Metro Hareket Saatleri (Sefer Sıklıkları)

- CKAN package: [metro-hareket-saatleri-sefer-sikliklari](https://acikveri.bizizmir.com/api/3/action/package_show?id=6e1bb8bf-c59a-4b05-9c41-85f090ee4a45) — `6e1bb8bf-c59a-4b05-9c41-85f090ee4a45`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('6e1bb8bf-c59a-4b05-9c41-85f090ee4a45'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (1030 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/metro-hareket-saatleri-sefer-sikliklari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `f7bfa20d-3599-4e5c-976a-a24313416cc4` | Metro Sefer Sıklıkları | API | False | [URL](https://openapi.izmir.bel.tr/api/metro/sefersaatleri) | fetch_raw (HTTP response bytes) |

### 183. Metro İstasyonları

- CKAN package: [metro-istayonlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=d5c5522a-d6f6-4758-a2ec-0dd520e06f55) — `d5c5522a-d6f6-4758-a2ec-0dd520e06f55`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: metro.get_istasyon_list
- Generic interfaces: ckan.get_package('d5c5522a-d6f6-4758-a2ec-0dd520e06f55'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: metro.get_istasyon_list (src/izmir_open_data/endpoints/metro.py:28; matching implemented URL https://openapi.izmir.bel.tr/api/metro/istasyonlar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/metro-istayonlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `dde375c4-7b07-4339-a986-016b6f306faa` | Metro İstasyonları | API | False | [URL](https://openapi.izmir.bel.tr/api/metro/istasyonlar) | fetch_raw (HTTP response bytes); metro.get_istasyon_list (src/izmir_open_data/endpoints/metro.py:28; matching implemented URL https://openapi.izmir.bel.tr/api/metro/istasyonlar) |
| `e34f03e4-610e-4260-8e5b-8cffd2233310` | Metro İstasyonları  | JSON | False | [URL](https://acikveri.bizizmir.com/dataset/d5c5522a-d6f6-4758-a2ec-0dd520e06f55/resource/e34f03e4-610e-4260-8e5b-8cffd2233310/download/metroistasyonlar.json) | fetch_raw (HTTP response bytes) |
| `510311c8-4a0d-4f06-a6ac-e8a321298c66` | Metro İstasyonları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/d5c5522a-d6f6-4758-a2ec-0dd520e06f55/resource/510311c8-4a0d-4f06-a6ac-e8a321298c66/download/metro-istasyonlar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `7424cbc7-fa12-417f-9770-a0c104fc9475` | Metro Güzergahı | GeoJSON | True | [URL](https://acikveri.bizizmir.com/dataset/d5c5522a-d6f6-4758-a2ec-0dd520e06f55/resource/7424cbc7-fa12-417f-9770-a0c104fc9475/download/metro.geojson) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 184. Metro ve Tramvay Enerji Tüketimi

- CKAN package: [metro-ve-tramvay-enerji-tuketimi](https://acikveri.bizizmir.com/api/3/action/package_show?id=8c7e0e1a-c24c-4ec1-a723-379612facd22) — `8c7e0e1a-c24c-4ec1-a723-379612facd22`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('8c7e0e1a-c24c-4ec1-a723-379612facd22'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/metro-ve-tramvay-enerji-tuketimi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `45f1ad87-900b-4519-911d-5dc1cc4c917f` | km Başına CER Tüketimi (kWh/km) | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/8c7e0e1a-c24c-4ec1-a723-379612facd22/resource/45f1ad87-900b-4519-911d-5dc1cc4c917f/download/km_basina_cer_tuk.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `6332d638-2cfc-4968-84fe-76b101189493` | TEP Değerleri (Ton)(CER-AUX-W/S) | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/8c7e0e1a-c24c-4ec1-a723-379612facd22/resource/6332d638-2cfc-4968-84fe-76b101189493/download/tep_deg._toncer_aux_ws.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `3984882c-d611-4a4a-ad97-39ed2af52dcb` | Yolcu Başına Toplam Enerji Tüketimi (kWh) | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/8c7e0e1a-c24c-4ec1-a723-379612facd22/resource/3984882c-d611-4a4a-ad97-39ed2af52dcb/download/yolcu_bas._top.enerji_tuk.kwh.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 185. Metro ve Tramvay Sefer Planlama

- CKAN package: [metro-ve-tramvay-sefer-planlama](https://acikveri.bizizmir.com/api/3/action/package_show?id=ace45290-413e-4786-82e4-d23fd56591b1) — `ace45290-413e-4786-82e4-d23fd56591b1`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tramvay.get_planlanani_sefer_sayilari
- Generic interfaces: ckan.get_package('ace45290-413e-4786-82e4-d23fd56591b1'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: tramvay.get_planlanani_sefer_sayilari (src/izmir_open_data/endpoints/tramvay.py:119; matching implemented URL https://acikveri.bizizmir.com/dataset/ace45290-413e-4786-82e4-d23fd56591b1/resource/2fc4d0cf-9628-43b7-95d3-df5742a95f02/download/planlanan_sefer_sayilari.csv) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/metro-ve-tramvay-sefer-planlama

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `2fc4d0cf-9628-43b7-95d3-df5742a95f02` | Metro ve Tramvay Sefer Planlama | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/ace45290-413e-4786-82e4-d23fd56591b1/resource/2fc4d0cf-9628-43b7-95d3-df5742a95f02/download/planlanan_sefer_sayilari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); tramvay.get_planlanani_sefer_sayilari (src/izmir_open_data/endpoints/tramvay.py:119; matching implemented URL https://acikveri.bizizmir.com/dataset/ace45290-413e-4786-82e4-d23fd56591b1/resource/2fc4d0cf-9628-43b7-95d3-df5742a95f02/download/planlanan_sefer_sayilari.csv) |
| `b2d4e822-7f23-41f6-8b31-482e5073599e` | Tam Zamanlı Kalkış Oranları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/ace45290-413e-4786-82e4-d23fd56591b1/resource/b2d4e822-7f23-41f6-8b31-482e5073599e/download/tam_zamaninda_kalkis_oranlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `59037f9f-8f34-469a-bd3e-565e0cb87fe4` | Gerçekleşen Sefer Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/ace45290-413e-4786-82e4-d23fd56591b1/resource/59037f9f-8f34-469a-bd3e-565e0cb87fe4/download/gerceklesen_sefer_sayilari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `4333c8e7-ef97-48f8-977d-587fd9718b9b` | Eksik Sefer Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/ace45290-413e-4786-82e4-d23fd56591b1/resource/4333c8e7-ef97-48f8-977d-587fd9718b9b/download/eksik_sefer_sayilari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 186. Meydanlar Konum Verisi

- CKAN package: [meydanlar-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=ea475ad5-926b-4d58-9fc1-bbab573b5560) — `ea475ad5-926b-4d58-9fc1-bbab573b5560`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: cografi.get_meydanlar_list
- Generic interfaces: ckan.get_package('ea475ad5-926b-4d58-9fc1-bbab573b5560'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: cografi.get_meydanlar_list success
- Evidence: cografi.get_meydanlar_list (src/izmir_open_data/endpoints/cografi.py:59; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/meydanlar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/meydanlar-konum-verisi 

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `58641d5b-f2f2-48cd-b039-5388b8aa6dd1` | Meydanlar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/meydanlar) | fetch_raw (HTTP response bytes); cografi.get_meydanlar_list (src/izmir_open_data/endpoints/cografi.py:59; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/meydanlar) |

### 187. Mezbaha Adres, Konum Ve Kapasite Verileri

- CKAN package: [mezbaha-adres-ve-konum-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=c28997fa-72b0-457f-a3d9-10e51561c891) — `c28997fa-72b0-457f-a3d9-10e51561c891`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('c28997fa-72b0-457f-a3d9-10e51561c891'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/mezbaha-adres-ve-konum-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `59c5648c-c9d7-4b45-aeba-11ccda0441d1` | Mezbaha Adres Ve Konum Verileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/c28997fa-72b0-457f-a3d9-10e51561c891/resource/59c5648c-c9d7-4b45-aeba-11ccda0441d1/download/mezbaha-listesi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `d38d4a35-3007-4dba-9825-e8d9edd30fa8` | Mezbaha Adres ve Konum Verileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/c28997fa-72b0-457f-a3d9-10e51561c891/resource/d38d4a35-3007-4dba-9825-e8d9edd30fa8/download/mezbaha-listesi-1.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 188. Mezbaha Kesim Adetleri

- CKAN package: [mezbaha-kesim-adetleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=3adb0c0e-2132-4799-8c2d-9da04c33bae8) — `3adb0c0e-2132-4799-8c2d-9da04c33bae8`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('3adb0c0e-2132-4799-8c2d-9da04c33bae8'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/mezbaha-kesim-adetleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c4f2bf14-20b2-403c-b3fd-803bdfa4bda2` | Mezbaha Kesim Adetleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/3adb0c0e-2132-4799-8c2d-9da04c33bae8/resource/c4f2bf14-20b2-403c-b3fd-803bdfa4bda2/download/izbb-mezbaha-kesim-adetleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `36a20c09-e0fe-4459-aa44-2f0e6d6a8fbb` | Mezbaha Kesim Adetleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/3adb0c0e-2132-4799-8c2d-9da04c33bae8/resource/36a20c09-e0fe-4459-aa44-2f0e6d6a8fbb/download/izbb-mezbaha-kesim-adetleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 189. Modüler Tuvaletler

- CKAN package: [moduler-tuvaletler](https://acikveri.bizizmir.com/api/3/action/package_show?id=7e30e4b2-7d6f-4b07-b995-539b39b8e772) — `7e30e4b2-7d6f-4b07-b995-539b39b8e772`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tuvalet.dump_moduler_tuvaletler; tuvalet.get_moduler_tuvaletler
- Generic interfaces: ckan.get_package('7e30e4b2-7d6f-4b07-b995-539b39b8e772'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: tuvalet.get_moduler_tuvaletler (src/izmir_open_data/endpoints/tuvalet.py:36; matching active CKAN resource UUID) | tuvalet.dump_moduler_tuvaletler (src/izmir_open_data/endpoints/tuvalet.py:62; matching active CKAN resource UUID) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/moduler-tuvaletler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `8f6e905d-3f76-45e5-b52a-b89be7d4631b` | Modüler Tuvaletler | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/7e30e4b2-7d6f-4b07-b995-539b39b8e772/resource/8f6e905d-3f76-45e5-b52a-b89be7d4631b/download/moduler-tuvaletler.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); tuvalet.get_moduler_tuvaletler (src/izmir_open_data/endpoints/tuvalet.py:36; matching active CKAN resource UUID); tuvalet.dump_moduler_tuvaletler (src/izmir_open_data/endpoints/tuvalet.py:62; matching active CKAN resource UUID) |

### 190. Motorlu Kara Taşıt Sayıları

- CKAN package: [motolu-kara-tasit-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=3d8868ef-ad3d-4d76-826c-b62544bc74f4) — `3d8868ef-ad3d-4d76-826c-b62544bc74f4`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('3d8868ef-ad3d-4d76-826c-b62544bc74f4'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/motolu-kara-tasit-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `7f5b433c-a29e-41fd-9354-bcedaa36f57e` | Motorlu Kara Taşıt Sayıları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/3d8868ef-ad3d-4d76-826c-b62544bc74f4/resource/7f5b433c-a29e-41fd-9354-bcedaa36f57e/download/yillara-gore-motorlu-karatasit-sayisi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `f6288ba5-8641-4f75-a2ef-6408f6ff0b42` | Motorlu Kara Taşıt Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/3d8868ef-ad3d-4d76-826c-b62544bc74f4/resource/f6288ba5-8641-4f75-a2ef-6408f6ff0b42/download/yillara-gore-motorlu-karatasit-sayisi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 191. Muayene Edilen Sahipsiz Hayvanlara Ait Veriler

- CKAN package: [muayene-edilen-sokak-hayvanlarina-ait-veriler](https://acikveri.bizizmir.com/api/3/action/package_show?id=247a7944-2622-41d3-ba75-a7a63e7f25b8) — `247a7944-2622-41d3-ba75-a7a63e7f25b8`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('247a7944-2622-41d3-ba75-a7a63e7f25b8'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/muayene-edilen-sokak-hayvanlarina-ait-veriler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `1701922c-71cd-4a03-a5a2-463ce07fd90d` | Muayene Edilen Sahipsiz Hayvanlar Verisi | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/247a7944-2622-41d3-ba75-a7a63e7f25b8/resource/1701922c-71cd-4a03-a5a2-463ce07fd90d/download/muayene_edilen_sahipsiz_hayvanlar.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `61239c80-401a-49c2-8858-d43dcb84676a` | Muayene Edilen Sahipsiz Hayvanlar Verisi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/247a7944-2622-41d3-ba75-a7a63e7f25b8/resource/61239c80-401a-49c2-8858-d43dcb84676a/download/muayene-edilen-sokak-hayvanlari_ex.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 192. Müdahale Edilen Sokak Hayvanlarına Ait Veriler

- CKAN package: [mudahale-edilen-sokak-hayvanlarina-ait-veriler](https://acikveri.bizizmir.com/api/3/action/package_show?id=3edbc5e2-16cb-4683-945b-82937266c989) — `3edbc5e2-16cb-4683-945b-82937266c989`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('3edbc5e2-16cb-4683-945b-82937266c989'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/mudahale-edilen-sokak-hayvanlarina-ait-veriler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `1ee7a9cd-d58c-4246-bd65-7d352d97d6d4` | Müdahale Edilen Sahipsiz Hayvanlar Verisi | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/3edbc5e2-16cb-4683-945b-82937266c989/resource/1ee7a9cd-d58c-4246-bd65-7d352d97d6d4/download/mudahale_esilen_sahipsiz_hayvanlar_verisi.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `0992c360-1188-4135-a585-4f861727de40` | Müdahale Edilen Sahipsiz Hayvanlar Verisi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/3edbc5e2-16cb-4683-945b-82937266c989/resource/0992c360-1188-4135-a585-4f861727de40/download/mudahale-edilen-sokak-hayvanlari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 193. Muhtarlıklar

- CKAN package: [muhtarliklar](https://acikveri.bizizmir.com/api/3/action/package_show?id=e1616f3c-51c0-4176-ba40-d5d8647c094e) — `e1616f3c-51c0-4176-ba40-d5d8647c094e`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: muhtarliklar.get_list
- Generic interfaces: ckan.get_package('e1616f3c-51c0-4176-ba40-d5d8647c094e'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: muhtarliklar.get_list (src/izmir_open_data/endpoints/muhtarliklar.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/muhtarliklar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/muhtarliklar

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `7d3ad152-f896-4731-b8b2-f638ba37d29c` | Muhtarlıklar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/muhtarliklar) | fetch_raw (HTTP response bytes); muhtarliklar.get_list (src/izmir_open_data/endpoints/muhtarliklar.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/muhtarliklar) |
| `7d0b7f55-9ec2-4e35-91f8-0fd0aceefa18` | Muhtarlıklar listesi | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/e1616f3c-51c0-4176-ba40-d5d8647c094e/resource/7d0b7f55-9ec2-4e35-91f8-0fd0aceefa18/download/izbb-muhtarliklar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `16eb86c6-9ae0-43dd-9bc9-e7da6999e16f` | Muhtarlıklar listesi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/e1616f3c-51c0-4176-ba40-d5d8647c094e/resource/16eb86c6-9ae0-43dd-9bc9-e7da6999e16f/download/izbb-muhtarliklar.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 194. Müze Ziyaretçi İstatistikleri

- CKAN package: [muze-ziyaretci-istatistikleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=3694fd94-478d-4e1a-a6fd-55e59ad639c0) — `3694fd94-478d-4e1a-a6fd-55e59ad639c0`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('3694fd94-478d-4e1a-a6fd-55e59ad639c0'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/muze-ziyaretci-istatistikleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `7c2f6301-baef-422f-9f00-3fd950ba5bcc` | Yıllara Göre Ziyaretçi İstatistikleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/3694fd94-478d-4e1a-a6fd-55e59ad639c0/resource/7c2f6301-baef-422f-9f00-3fd950ba5bcc/download/muze-istatistikleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `c7bd571e-9b80-42bd-9013-41c99382f50e` | Yıllara Göre Ziyaretçi İstatistikleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/3694fd94-478d-4e1a-a6fd-55e59ad639c0/resource/c7bd571e-9b80-42bd-9013-41c99382f50e/download/muze-istatistikleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `3298b079-7f53-44ed-a420-8d0579863725` | Aylara Göre Müze Ziyaret İstatistikleri | XLSX | False | [URL](https://acikveri.bizizmir.com/dataset/3694fd94-478d-4e1a-a6fd-55e59ad639c0/resource/3298b079-7f53-44ed-a420-8d0579863725/download/aylara_gore_muze_ziyaret_sayilari.xlsx) | fetch_raw (HTTP response bytes) |

### 195. Müzeler Konum Verisi

- CKAN package: [muzeler-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=677ef9ad-ee2f-4f77-8853-eb8d9ce248ae) — `677ef9ad-ee2f-4f77-8853-eb8d9ce248ae`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: kutuphane.get_muzeler_list
- Generic interfaces: ckan.get_package('677ef9ad-ee2f-4f77-8853-eb8d9ce248ae'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: kutuphane.get_muzeler_list success
- Evidence: kutuphane.get_muzeler_list (src/izmir_open_data/endpoints/kutuphane.py:66; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/muzeler) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/muzeler-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c6e64e2c-1da1-4df9-9667-a16904c8efa9` | Müzeler | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/muzeler) | fetch_raw (HTTP response bytes); kutuphane.get_muzeler_list (src/izmir_open_data/endpoints/kutuphane.py:66; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/muzeler) |

### 196. Nöbetçi Eczaneler ve Eczane Listesi

- CKAN package: [nobetci-eczaneler-ve-eczane-listesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=1b9712e3-cfd2-45d4-b0f7-888438551327) — `1b9712e3-cfd2-45d4-b0f7-888438551327`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: eczaneler.get_list; eczaneler.get_nobetci_list
- Generic interfaces: ckan.get_package('1b9712e3-cfd2-45d4-b0f7-888438551327'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: eczaneler.get_nobetci_list (src/izmir_open_data/endpoints/eczaneler.py:18; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/nobetcieczaneler) | eczaneler.get_list (src/izmir_open_data/endpoints/eczaneler.py:26; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/eczaneler) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/nobetci-eczaneler-ve-eczane-listesi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `3eefbd54-b3c5-4a33-9dcc-52e9fc7d706e` | Nöbetçi Eczane Listesi | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/nobetcieczaneler) | fetch_raw (HTTP response bytes); eczaneler.get_nobetci_list (src/izmir_open_data/endpoints/eczaneler.py:18; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/nobetcieczaneler) |
| `1a210248-ec8c-4a2f-86dd-08026e13cee0` | Eczane Listesi | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/eczaneler) | fetch_raw (HTTP response bytes); eczaneler.get_list (src/izmir_open_data/endpoints/eczaneler.py:26; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/eczaneler) |
| `8953fea7-98f7-45f9-8f56-b858bd940447` | Eczane Listesi | CSV | True | [URL](https://openfiles.izmir.bel.tr/111324/docs/eczane-listesi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `b684edd1-f514-4c4d-af25-8062b6e00c31` | Eczane Listesi | XLSX | True | [URL](https://openfiles.izmir.bel.tr/111324/docs/eczane-listesi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 197. Noktaya Yakın Otobüs Durakları

- CKAN package: [noktaya-yakin-duraklar](https://acikveri.bizizmir.com/api/3/action/package_show?id=4974d3ca-cac3-4c14-85f1-8fc8fa900ce9) — `4974d3ca-cac3-4c14-85f1-8fc8fa900ce9`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: eshot.get_yakin_durak_list
- Generic interfaces: ckan.get_package('4974d3ca-cac3-4c14-85f1-8fc8fa900ce9'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: eshot.get_yakin_durak_list success
- Evidence: eshot.get_yakin_durak_list (src/izmir_open_data/endpoints/eshot.py:229; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/noktayayakinduraklar?{}) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/noktaya-yakin-duraklar

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c85730f0-b28b-4b59-a9c5-a4a30ae80b43` | Noktaya Yakın Otobüs Durakları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/noktayayakinduraklar?x=&y=&inCoordSys=&outCoordSys=) | fetch_raw (HTTP response bytes); eshot.get_yakin_durak_list (src/izmir_open_data/endpoints/eshot.py:229; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/noktayayakinduraklar?{}) |

### 198. NosyAPI-API Platformu

- CKAN package: [nosyapi-api-platformu](https://acikveri.bizizmir.com/api/3/action/package_show?id=f666c05d-2d47-4c47-ab16-a9b32ffc2468) — `f666c05d-2d47-4c47-ab16-a9b32ffc2468`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f666c05d-2d47-4c47-ab16-a9b32ffc2468'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://www.nosyapi.com/api/nobetci-eczane

### 199. Önemli Yerler Listesi

- CKAN package: [onemli-yerler-listesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=e216209d-84dd-44d5-a22b-f4e5d2b9546a) — `e216209d-84dd-44d5-a22b-f4e5d2b9546a`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e216209d-84dd-44d5-a22b-f4e5d2b9546a'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/onemli-yerler-listesi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d1484773-3538-4937-b033-7db46c062064` | Önemli Yer Kategorileri ve Alt Kategori Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/e216209d-84dd-44d5-a22b-f4e5d2b9546a/resource/d1484773-3538-4937-b033-7db46c062064/download/onemliyerkategorileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 200. Ören Yerleri İstatikleri

- CKAN package: [oren-yerleri-istatikleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=a1b9bb01-e2dd-43a1-b9a9-c83b75bc5364) — `a1b9bb01-e2dd-43a1-b9a9-c83b75bc5364`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('a1b9bb01-e2dd-43a1-b9a9-c83b75bc5364'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/oren-yerleri-istatikleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `6222ec2b-ff31-49b1-a8ab-773669819c1c` | Yıllara Göre Ziyaretçi İstatistikleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/a1b9bb01-e2dd-43a1-b9a9-c83b75bc5364/resource/6222ec2b-ff31-49b1-a8ab-773669819c1c/download/oren_yeri_istatistikleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `4893b177-8129-469e-a86c-0ec943f0d6cc` | Yıllara Göre Ziyaretçi İstatistikleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/a1b9bb01-e2dd-43a1-b9a9-c83b75bc5364/resource/4893b177-8129-469e-a86c-0ec943f0d6cc/download/oren_yeri_istatistikleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 201. Otobüs Hareket Saatleri

- CKAN package: [otobus-hareket-saatleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=80671270-ae57-4d7a-a148-c892bab5b34f) — `80671270-ae57-4d7a-a148-c892bab5b34f`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('80671270-ae57-4d7a-a148-c892bab5b34f'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (21530754 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: eshot.get_hareket_saatleri (src/izmir_open_data/endpoints/eshot.py:118; implemented targets: https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hareketsaatleri.csv; no current resource URL/active UUID match)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/otobus-hareket-saatleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d6a65288-9f9c-4fcd-98a1-9da2917188f4` | Hareket Saatleri | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriEshot/Seferler/HareketSaatleriniGetir) | fetch_raw (HTTP response bytes) |

### 202. Otobüs Hat Güzergahları

- CKAN package: [otobus-hat-guzergahlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=cca5ee5e-01c4-400e-8937-2f241214999f) — `cca5ee5e-01c4-400e-8937-2f241214999f`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: eshot.get_hat_guzergahlari
- Generic interfaces: ckan.get_package('cca5ee5e-01c4-400e-8937-2f241214999f'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: eshot.get_hat_guzergahlari (src/izmir_open_data/endpoints/eshot.py:142; matching implemented URL https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hat-guzergahlari.csv) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/otobus-hat-guzergahlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `543f2249-c734-48e4-8739-72efbbfc843c` |   Otobüs Hat Güzergahlarının Konum Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hat-guzergahlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); eshot.get_hat_guzergahlari (src/izmir_open_data/endpoints/eshot.py:142; matching implemented URL https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hat-guzergahlari.csv) |

### 203. Otobüs Hatlarının Bağlantı Tipleri

- CKAN package: [otobus-hatlarinin-diger-ulasim-araclari-ile-baglanti-tipleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=f0964595-53e0-4b94-bf11-9423f8bb595e) — `f0964595-53e0-4b94-bf11-9423f8bb595e`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: eshot.get_baglanti_tipleri
- Generic interfaces: ckan.get_package('f0964595-53e0-4b94-bf11-9423f8bb595e'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: eshot.get_baglanti_tipleri (src/izmir_open_data/endpoints/eshot.py:154; matching resource UUID; implemented URL https://acikveri.bizizmir.com/dataset/f0964595-53e0-4b94-bf11-9423f8bb595e/resource/c228da75-adfd-422a-a480-2a4c7ffa7586/download/eshot-otobus-baglanti-tipleri.csv; compare current URL) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/otobus-hatlarinin-diger-ulasim-araclari-ile-baglanti-tipleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c228da75-adfd-422a-a480-2a4c7ffa7586` | Otobüs Hatlarının Bağlantı Tipleri | API | True | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriEshot/Hatlar/BaglantiTipleriniGetir) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes); eshot.get_baglanti_tipleri (src/izmir_open_data/endpoints/eshot.py:154; matching resource UUID; implemented URL https://acikveri.bizizmir.com/dataset/f0964595-53e0-4b94-bf11-9423f8bb595e/resource/c228da75-adfd-422a-a480-2a4c7ffa7586/download/eshot-otobus-baglanti-tipleri.csv; compare current URL) |

### 204. Otobüs Hattına ait Duyurular

- CKAN package: [otobus-hattina-ait-duyurular](https://acikveri.bizizmir.com/api/3/action/package_show?id=e67c1c9b-d8bb-4311-9c5c-ec32ef828efa) — `e67c1c9b-d8bb-4311-9c5c-ec32ef828efa`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e67c1c9b-d8bb-4311-9c5c-ec32ef828efa'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/otobus-hattina-ait-duyurular

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `aeafda53-3db8-46fa-abe3-47b773fc8b90` | Otobüs Hattına Ait Duyurular | CSV | True | [URL](https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hat-duyurulari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 205. Otopark Doluluk ve Lokasyon Bilgileri

- CKAN package: [otopark-doluluk-ve-lokasyon-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=4416853d-8c36-4661-8fe4-e801c75fa6b1) — `4416853d-8c36-4661-8fe4-e801c75fa6b1`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izum.get_otoparklar; otopark.get_list
- Generic interfaces: ckan.get_package('4416853d-8c36-4661-8fe4-e801c75fa6b1'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: Trailing-slash variant returned HTTP 200 after 40.47 s: four JSON records with occupancy, openingHours, lat/lng and other published fields. No-slash route previously timed out repeatedly. Dedicated izum.get_otoparklar subsequently returned four records using a 120-second configured timeout (96.77 s elapsed); all four validated against OtoparkBilgisi. Generic client.get with slash later returned HTTP 500 after 60.22 s, demonstrating intermittent upstream behavior. Exact CKAN Datastore UUID returned 404. Response coverage is the four returned live records, not a guarantee of all city parking inventory.
- Evidence: izum.get_otoparklar (src/izmir_open_data/endpoints/izum.py:81; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/izum/otoparklar) | otopark.get_list (src/izmir_open_data/endpoints/otopark.py:100; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/izum/otoparklar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/otopark-doluluk-ve-lokasyon-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `273e5c89-9eca-4ba2-a267-c722e309b18d` | Otopark doluluk adetleri ve lokasyonları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/izum/otoparklar) | fetch_raw (HTTP response bytes); izum.get_otoparklar (src/izmir_open_data/endpoints/izum.py:81; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/izum/otoparklar); otopark.get_list (src/izmir_open_data/endpoints/otopark.py:100; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/izum/otoparklar) |

- Follow-up verified route or related fallback: https://openapi.izmir.bel.tr/api/ibb/izum/otoparklar/
- SDK interface: client.fetch_raw("https://openapi.izmir.bel.tr/api/ibb/izum/otoparklar/", timeout=120) and response.json(); client.get("ibb/izum/otoparklar/", timeout=120); client.izum.get_otoparklar()
- Source evidence: src/izmir_open_data/core/client.py:243-330,332-378; src/izmir_open_data/endpoints/izum.py:81-83; src/izmir_open_data/endpoints/otopark.py:100-107; official Bizİzmir parking page
- [Targeted follow-up probes](followup-probes.jsonl).


### 206. Otopark Ücretleri

- CKAN package: [otopark-ucretleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=8863674c-c082-4f55-ab1d-dc75219aca4f) — `8863674c-c082-4f55-ab1d-dc75219aca4f`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: otopark.get_ucretler
- Generic interfaces: ckan.get_package('8863674c-c082-4f55-ab1d-dc75219aca4f'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: otopark.get_ucretler (src/izmir_open_data/endpoints/otopark.py:109; matching active CKAN resource UUID) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/otopark-ucretleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `8dca3fb5-b7fe-4f16-91af-d8248da59f87` | Otopark Ücretleri  | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/8863674c-c082-4f55-ab1d-dc75219aca4f/resource/8dca3fb5-b7fe-4f16-91af-d8248da59f87/download/otopark-ucretleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `b45d2e9f-f258-476e-a12d-d0ff62471ee0` | Otopark Ücretleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/8863674c-c082-4f55-ab1d-dc75219aca4f/resource/b45d2e9f-f258-476e-a12d-d0ff62471ee0/download/izelman-otopark-ucretleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes); otopark.get_ucretler (src/izmir_open_data/endpoints/otopark.py:109; matching active CKAN resource UUID) |

### 207. Parkera - Yapay Zeka Tabanlı Otopark Mobil Uygulaması

- CKAN package: [parkera-yapay-zeka-tabanli-otopark-mobil-uygulamasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=601000c2-40f4-4c7a-8d18-8bec8ca7bbb5) — `601000c2-40f4-4c7a-8d18-8bec8ca7bbb5`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('601000c2-40f4-4c7a-8d18-8bec8ca7bbb5'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: https://parkera.org/otoparkbul

### 208. Plajlar Konum Verisi

- CKAN package: [plajlar-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=656bc4b7-20d7-404a-87ef-2e43c8c6f7c9) — `656bc4b7-20d7-404a-87ef-2e43c8c6f7c9`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: plaj.get_plajlar_list
- Generic interfaces: ckan.get_package('656bc4b7-20d7-404a-87ef-2e43c8c6f7c9'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: plaj.get_plajlar_list success
- Evidence: plaj.get_plajlar_list (src/izmir_open_data/endpoints/plaj.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/plajlar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/plajlar-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `fe04f530-7a54-4ec8-be47-8ed5f29943bf` | Plajlar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/plajlar) | fetch_raw (HTTP response bytes); plaj.get_plajlar_list (src/izmir_open_data/endpoints/plaj.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/plajlar) |

### 209. R Studio'da Leaflet kütüphanesi ile İzmir Metro Durakları Haritası

- CKAN package: [r-studio-da-leaflet-kutuphanesi-ile-izmir-metro-duraklari-haritasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=9f1c378c-882d-4389-b473-6645cfe75128) — `9f1c378c-882d-4389-b473-6645cfe75128`; type showcase.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('9f1c378c-882d-4389-b473-6645cfe75128'); package_show returns showcase metadata and external url; no dataset resources.
- Live result: Catalog metadata retrieved via package_show; showcase external link only.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata)
- Published external link: http://users.metu.edu.tr/ozancan/izmirmetro.html

### 210. Sağlık Kurumları

- CKAN package: [saglik-kurumlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=31d64240-1d80-4b19-802e-489ebbcf61f0) — `31d64240-1d80-4b19-802e-489ebbcf61f0`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: saglik.get_acil_yardim_istasyonlari_list; saglik.get_agiz_dis_sagligi_merkezleri_list; saglik.get_aile_sagligi_merkezleri_list; saglik.get_ana_cocuk_sagligi_merkezleri_list; saglik.get_dal_merkezleri_list; saglik.get_hastaneler_list; saglik.get_kan_merkezleri_list; saglik.get_laboratuvarlar_list; saglik.get_poliklinikler_list; saglik.get_tip_merkezleri_list; saglik.get_toplum_sagligi_merkezleri_list; saglik.get_verem_savas_dispanserleri_list; saglik.get_veterinerlikler_list
- Generic interfaces: ckan.get_package('31d64240-1d80-4b19-802e-489ebbcf61f0'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: saglik.get_acil_yardim_istasyonlari_list success
- Evidence: saglik.get_acil_yardim_istasyonlari_list (src/izmir_open_data/endpoints/saglik.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/acilyardimistasyonu) | saglik.get_aile_sagligi_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:19; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ailesagligimerkezleri) | saglik.get_agiz_dis_sagligi_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:29; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/agizvedissagligimerkezleri) | saglik.get_ana_cocuk_sagligi_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:41; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/anacocuksagligimerkezleri) | saglik.get_dal_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:53; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/dalmerkezleri) | saglik.get_hastaneler_list (src/izmir_open_data/endpoints/saglik.py:62; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/hastaneler) | saglik.get_kan_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:71; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kanmerkezleri) | saglik.get_laboratuvarlar_list (src/izmir_open_data/endpoints/saglik.py:80; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/laboratuvarlar) | saglik.get_poliklinikler_list (src/izmir_open_data/endpoints/saglik.py:89; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/poliklinikler) | saglik.get_tip_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:98; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/tipmerkezleri) | saglik.get_toplum_sagligi_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:107; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/toplumsagligimerkezleri) | saglik.get_verem_savas_dispanserleri_list (src/izmir_open_data/endpoints/saglik.py:119; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/veremsavasdispanserleri) | saglik.get_veterinerlikler_list (src/izmir_open_data/endpoints/saglik.py:131; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/veterinerlikler) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/saglik-kurumlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `45a3882a-7635-427d-a8cf-898dc6d6d57f` | Aile Sağlığı Merkezleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/ailesagligimerkezleri) | fetch_raw (HTTP response bytes); saglik.get_aile_sagligi_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:19; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ailesagligimerkezleri) |
| `58df42c5-22b0-40a9-b0fc-79577e628720` | Acil Yardım İstasyonları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/acilyardimistasyonu) | fetch_raw (HTTP response bytes); saglik.get_acil_yardim_istasyonlari_list (src/izmir_open_data/endpoints/saglik.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/acilyardimistasyonu) |
| `3f587f74-457b-4b14-9307-7f3d44878d68` | Ağız ve Diş Sağlığı Merkezleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/agizvedissagligimerkezleri) | fetch_raw (HTTP response bytes); saglik.get_agiz_dis_sagligi_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:29; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/agizvedissagligimerkezleri) |
| `4b59a83c-df1f-40e2-af0b-329d789fb368` | Ana Çocuk Sağlığı Merkezleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/anacocuksagligimerkezleri) | fetch_raw (HTTP response bytes); saglik.get_ana_cocuk_sagligi_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:41; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/anacocuksagligimerkezleri) |
| `c1b517b5-ece7-4602-aab0-1d12dc8a5005` | Sağlık Alanındaki Dal Merkezleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/dalmerkezleri) | fetch_raw (HTTP response bytes); saglik.get_dal_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:53; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/dalmerkezleri) |
| `d84eeff5-b92d-426c-8f5b-5d335ebcaa77` | Hastaneler | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/hastaneler) | fetch_raw (HTTP response bytes); saglik.get_hastaneler_list (src/izmir_open_data/endpoints/saglik.py:62; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/hastaneler) |
| `ba046ebd-01ec-4d77-b276-190abfe1e7cd` | Kan Merkezleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/kanmerkezleri) | fetch_raw (HTTP response bytes); saglik.get_kan_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:71; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/kanmerkezleri) |
| `69564c52-690f-421e-a15a-879c31158ba0` | Laboratuvar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/laboratuvarlar) | fetch_raw (HTTP response bytes); saglik.get_laboratuvarlar_list (src/izmir_open_data/endpoints/saglik.py:80; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/laboratuvarlar) |
| `226804eb-c700-4016-b4d0-933d07b0dbb8` | Poliklinikler | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/poliklinikler) | fetch_raw (HTTP response bytes); saglik.get_poliklinikler_list (src/izmir_open_data/endpoints/saglik.py:89; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/poliklinikler) |
| `7f795d3e-be42-4c35-8e0a-e8d0548bc364` | Tıp Merkezleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/tipmerkezleri) | fetch_raw (HTTP response bytes); saglik.get_tip_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:98; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/tipmerkezleri) |
| `457d19b1-7724-480d-8e86-31c56e2f1216` | Toplum Sağlığı Merkezleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/toplumsagligimerkezleri) | fetch_raw (HTTP response bytes); saglik.get_toplum_sagligi_merkezleri_list (src/izmir_open_data/endpoints/saglik.py:107; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/toplumsagligimerkezleri) |
| `4f687058-4d53-48c2-b67d-7c11103dda5c` | Verem Savaş Dispanserleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/veremsavasdispanserleri) | fetch_raw (HTTP response bytes); saglik.get_verem_savas_dispanserleri_list (src/izmir_open_data/endpoints/saglik.py:119; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/veremsavasdispanserleri) |
| `3a1a480e-bfba-4b1a-9074-f3c15ff06009` | Veterinerlikler | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/veterinerlikler) | fetch_raw (HTTP response bytes); saglik.get_veterinerlikler_list (src/izmir_open_data/endpoints/saglik.py:131; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/veterinerlikler) |

### 211. Sahiplendirilen Sahipsiz Hayvanlara Ait Veriler

- CKAN package: [sahiplendirilen-sokak-hayvanlarina-ait-veriler](https://acikveri.bizizmir.com/api/3/action/package_show?id=5db2ae6b-b45d-4907-993d-26b2f2573a71) — `5db2ae6b-b45d-4907-993d-26b2f2573a71`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('5db2ae6b-b45d-4907-993d-26b2f2573a71'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/sahiplendirilen-sokak-hayvanlarina-ait-veriler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `9d566f52-c543-40dd-936e-a82beffb8f67` | Sahiplendirilen Sahipsiz Hayvanlar Verisi | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/5db2ae6b-b45d-4907-993d-26b2f2573a71/resource/9d566f52-c543-40dd-936e-a82beffb8f67/download/sahiplendireln_sahipsiz_hayvanlar.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `e7f561ba-42ad-41f5-b8dd-16223deabcc9` | Sahiplendirilen Sahipsiz Hayvanlar Verisi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/5db2ae6b-b45d-4907-993d-26b2f2573a71/resource/e7f561ba-42ad-41f5-b8dd-16223deabcc9/download/sahiplendirilen-sokak-hayvanlari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 212. Sebze ve Meyve Hal Fiyatları

- CKAN package: [sebze-ve-meyve-hal-fiyatlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=39f883f1-5627-4ec0-b424-8f65baf01969) — `39f883f1-5627-4ec0-b424-8f65baf01969`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: pazarlar.get_sebze_meyve_hal_fiyatlari
- Generic interfaces: ckan.get_package('39f883f1-5627-4ec0-b424-8f65baf01969'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: pazarlar.get_sebze_meyve_hal_fiyatlari (src/izmir_open_data/endpoints/pazarlar.py:99; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/halfiyatlari/sebzemeyve/{}) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/sebze-ve-meyve-hal-fiyatlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `6457c22a-7eb5-47ec-959f-ae23eb29d502` | Güncel Sebze ve Meyve Hal Fiyatları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/halfiyatlari/sebzemeyve/{yyyy-MM-dd}) | fetch_raw (HTTP response bytes); pazarlar.get_sebze_meyve_hal_fiyatlari (src/izmir_open_data/endpoints/pazarlar.py:99; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/halfiyatlari/sebzemeyve/{}) |
| `e835ebff-854e-44fd-aa86-1c848667b0bf` | 2006 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/e835ebff-854e-44fd-aa86-1c848667b0bf/download/izbb-sebzemeyve-hal-fiyatlari_2006.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `7f52e6bd-5703-44dc-a6eb-5c75c5b320c9` | 2007 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/7f52e6bd-5703-44dc-a6eb-5c75c5b320c9/download/izbb-sebzemeyve-hal-fiyatlari_2007.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `86e95268-d3ba-49a8-aabb-a65c34196ca0` | 2008 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/86e95268-d3ba-49a8-aabb-a65c34196ca0/download/izbb-sebzemeyve-hal-fiyatlari_2008.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `32a0bd10-219b-4956-81c3-c0cb685a4a40` | 2009 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/32a0bd10-219b-4956-81c3-c0cb685a4a40/download/izbb-sebzemeyve-hal-fiyatlari_2009.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `77bbb16c-6bb9-4170-b372-df8c0301aeb0` | 2010 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/77bbb16c-6bb9-4170-b372-df8c0301aeb0/download/izbb-sebzemeyve-hal-fiyatlari_2010.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `3636e47f-0a36-4289-8040-ca7ed379d8b4` | 2011 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/3636e47f-0a36-4289-8040-ca7ed379d8b4/download/izbb-sebzemeyve-hal-fiyatlari_2011.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `baead829-03bc-4fa7-957f-ee67071bffe5` | 2012 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/baead829-03bc-4fa7-957f-ee67071bffe5/download/izbb-sebzemeyve-hal-fiyatlari_2012.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `cc50986f-6c8c-4675-b9ae-e00c2651d99b` | 2013 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/cc50986f-6c8c-4675-b9ae-e00c2651d99b/download/izbb-sebzemeyve-hal-fiyatlari_2013.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `7d5e0201-ded3-419a-9921-23842ab0d036` | 2014 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/7d5e0201-ded3-419a-9921-23842ab0d036/download/izbb-sebzemeyve-hal-fiyatlari_2014.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `244681aa-f233-41c6-8c3e-342950335364` | 2015 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/244681aa-f233-41c6-8c3e-342950335364/download/izbb-sebzemeyve-hal-fiyatlari_2015.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `f2d0e815-d460-4dc2-94c6-2e32019875d5` | 2016 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/f2d0e815-d460-4dc2-94c6-2e32019875d5/download/izbb-sebzemeyve-hal-fiyatlari_2016.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `64f5a293-9899-41de-9662-06af483a21de` | 2017 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/64f5a293-9899-41de-9662-06af483a21de/download/izbb-sebzemeyve-hal-fiyatlari_2017.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `38148e33-6d8c-4a14-a41c-f80313e9b787` | 2018 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/38148e33-6d8c-4a14-a41c-f80313e9b787/download/izbb-sebzemeyve-hal-fiyatlari_2018.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `acc05e47-91ba-47ce-8f09-0aa07eaad400` | 2019 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/acc05e47-91ba-47ce-8f09-0aa07eaad400/download/izbb-sebzemeyve-hal-fiyatlari_2019.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `bcfea2e8-5032-417e-9374-21370694fd32` | 2020 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/bcfea2e8-5032-417e-9374-21370694fd32/download/izbb-sebzemeyve-hal-fiyatlari_2020.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `6776dba0-7299-47d6-b301-db3e2f88bb53` | 2021 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/6776dba0-7299-47d6-b301-db3e2f88bb53/download/izbb-sebzemeyve-hal-fiyatlari_2021.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `d8830ad5-8e33-4fa1-b14f-596b17ac33ed` | 2022 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/d8830ad5-8e33-4fa1-b14f-596b17ac33ed/download/izbb-sebzemeyve-hal-fiyatlari_2022.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `beb5a4b9-32fe-49e8-843f-59c1aff9e362` | 2023 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/beb5a4b9-32fe-49e8-843f-59c1aff9e362/download/izbb-sebzemeyve-hal-fiyatlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `71ab2fea-f2f5-4401-85cf-dba09baf5135` | 2024 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | True | [URL](https://openfiles.izmir.bel.tr/100194/docs/izbb-sebzemeyve-hal-fiyatlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `1e5fd494-5425-4011-bdda-3c2c25f62314` | 2025 Yılı Günlük Sebze ve Meyve Hal Fiyatları | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/39f883f1-5627-4ec0-b424-8f65baf01969/resource/1e5fd494-5425-4011-bdda-3c2c25f62314/download/hal_rpt_bulten_gunluk.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 213. Şehir İçi ve Şehirler Arası Terminaller

- CKAN package: [sehirlerarasi-terminaller](https://acikveri.bizizmir.com/api/3/action/package_show?id=2562b278-03c0-4ed4-88a1-e819d512ce92) — `2562b278-03c0-4ed4-88a1-e819d512ce92`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tren.get_otobus_terminalleri_list
- Generic interfaces: ckan.get_package('2562b278-03c0-4ed4-88a1-e819d512ce92'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: tren.get_otobus_terminalleri_list success
- Evidence: tren.get_otobus_terminalleri_list (src/izmir_open_data/endpoints/tren.py:26; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/otobusterminalleri) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/sehirlerarasi-terminaller

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `f33d263f-3cd9-4242-a3e7-484b52bc3b4e` | Şehir içi ve Şehirler Arası Terminaller | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/otobusterminalleri) | fetch_raw (HTTP response bytes); tren.get_otobus_terminalleri_list (src/izmir_open_data/endpoints/tren.py:26; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/otobusterminalleri) |

### 214. Semt Pazar Yerleri

- CKAN package: [semt-pazar-yerleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=919d327a-9023-42b4-989c-124945bff7f0) — `919d327a-9023-42b4-989c-124945bff7f0`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: pazarlar.get_list
- Generic interfaces: ckan.get_package('919d327a-9023-42b4-989c-124945bff7f0'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: pazarlar.get_list (src/izmir_open_data/endpoints/pazarlar.py:75; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/pazaryerleri) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/semt-pazar-yerleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `1027e40b-3f9c-49b4-bea5-abc2fd5b4a24` | Semt Pazar Yerleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/pazaryerleri) | fetch_raw (HTTP response bytes); pazarlar.get_list (src/izmir_open_data/endpoints/pazarlar.py:75; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/pazaryerleri) |
| `3e63e16e-74a9-40f6-8ad3-043ad4fa4a16` | Semt Pazar Yerleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/919d327a-9023-42b4-989c-124945bff7f0/resource/3e63e16e-74a9-40f6-8ad3-043ad4fa4a16/download/izbb-semt-pazar-yerleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `23e2473a-737c-458a-8068-f060aa32e0e1` | Semt Pazar Yerleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/919d327a-9023-42b4-989c-124945bff7f0/resource/23e2473a-737c-458a-8068-f060aa32e0e1/download/izbb-semt-pazar-yerleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 215. Sahipsiz Hayvanlara Dağıtılan Mama Miktarı

- CKAN package: [sokak-hayvanlarina-dagitilan-mama-miktari](https://acikveri.bizizmir.com/api/3/action/package_show?id=acf781a8-b430-4b6e-acdb-2e61c6e2ede3) — `acf781a8-b430-4b6e-acdb-2e61c6e2ede3`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('acf781a8-b430-4b6e-acdb-2e61c6e2ede3'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/sokak-hayvanlarina-dagitilan-mama-miktari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `90cbd8fc-6cd9-4183-9ab2-e2b5a17c6636` | Dağıtılan Mama Miktarı | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/acf781a8-b430-4b6e-acdb-2e61c6e2ede3/resource/90cbd8fc-6cd9-4183-9ab2-e2b5a17c6636/download/dagitilan-mama-miktari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `75a13156-9c77-4ccf-bcec-5df0f3e4efc9` | Dağıtılan Mama Miktarı | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/acf781a8-b430-4b6e-acdb-2e61c6e2ede3/resource/75a13156-9c77-4ccf-bcec-5df0f3e4efc9/download/dagitilan-mama-miktari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 216. Sonuçlanan İhale Bilgileri

- CKAN package: [sonuclanan-ihale-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=ac54562c-7496-4234-8771-f3d2feac74da) — `ac54562c-7496-4234-8771-f3d2feac74da`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('ac54562c-7496-4234-8771-f3d2feac74da'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (13711 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/sonuclanan-ihale-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d395bd86-70af-4b23-8278-e6547324ecea` | Sonuçlanan İhale Bilgileri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/ihalesonuclari?sayfano=1&sayi=20) | fetch_raw (HTTP response bytes) |

### 217. Sosyal Hizmet Merkezleri

- CKAN package: [sosyal-hizmet-merkezleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=591f0849-ff13-4152-9124-ae975af85516) — `591f0849-ff13-4152-9124-ae975af85516`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: sosyal.get_aile_dayanisma_merkezleri_list; sosyal.get_cocuk_yuvalari_list; sosyal.get_huzurevleri_list; sosyal.get_toplum_merkezleri_list; sosyal.get_yetistirme_yurtlari_list
- Generic interfaces: ckan.get_package('591f0849-ff13-4152-9124-ae975af85516'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: sosyal.get_aile_dayanisma_merkezleri_list success
- Evidence: sosyal.get_aile_dayanisma_merkezleri_list (src/izmir_open_data/endpoints/sosyal.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ailedayanismamerkezleri) | sosyal.get_cocuk_yuvalari_list (src/izmir_open_data/endpoints/sosyal.py:34; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/cocukyuvalari) | sosyal.get_huzurevleri_list (src/izmir_open_data/endpoints/sosyal.py:44; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/huzurevleri) | sosyal.get_toplum_merkezleri_list (src/izmir_open_data/endpoints/sosyal.py:53; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/toplummerkezleri) | sosyal.get_yetistirme_yurtlari_list (src/izmir_open_data/endpoints/sosyal.py:63; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/yetistirmeyurtlari) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/sosyal-hizmet-merkezleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a3e5d415-dee9-424a-83a7-063d21fce811` | Aile Dayanışma Merkezi | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/ailedayanismamerkezleri) | fetch_raw (HTTP response bytes); sosyal.get_aile_dayanisma_merkezleri_list (src/izmir_open_data/endpoints/sosyal.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/ailedayanismamerkezleri) |
| `cde1c4a6-656d-44c0-83f6-cb70b0b882c7` | Çocuk Yuvaları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/cocukyuvalari) | fetch_raw (HTTP response bytes); sosyal.get_cocuk_yuvalari_list (src/izmir_open_data/endpoints/sosyal.py:34; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/cocukyuvalari) |
| `6ed0aa58-79fc-4296-987d-99733a63ceeb` | Huzurevleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/huzurevleri) | fetch_raw (HTTP response bytes); sosyal.get_huzurevleri_list (src/izmir_open_data/endpoints/sosyal.py:44; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/huzurevleri) |
| `d77f47ac-abd0-48fa-ac26-777f9c34ea46` | Toplum Merkezleri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/toplummerkezleri) | fetch_raw (HTTP response bytes); sosyal.get_toplum_merkezleri_list (src/izmir_open_data/endpoints/sosyal.py:53; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/toplummerkezleri) |
| `2edb3b96-bacb-4201-bf56-452e7b421bbe` | Yetiştirme Yurtları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/yetistirmeyurtlari) | fetch_raw (HTTP response bytes); sosyal.get_yetistirme_yurtlari_list (src/izmir_open_data/endpoints/sosyal.py:63; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/yetistirmeyurtlari) |

### 218. Spor Ekipmanı Desteği Verilen Okul Sayısı

- CKAN package: [spor-ekipmani-destegi-verilen-okul-sayisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=3b045667-026b-4067-8569-1c55d65acbc8) — `3b045667-026b-4067-8569-1c55d65acbc8`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('3b045667-026b-4067-8569-1c55d65acbc8'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/spor-ekipmani-destegi-verilen-okul-sayisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `87e3fa26-a134-4386-bee1-7db1707567ad` | Spor Ekipmanı Desteği Verilen Okul Sayısı | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/3b045667-026b-4067-8569-1c55d65acbc8/resource/87e3fa26-a134-4386-bee1-7db1707567ad/download/okullara-spor-malzemesi-yardimi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `fcd670f0-713d-45f8-9eec-9d032233b08d` | Spor Ekipmanı Desteği Verilen Okul Sayısı | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/3b045667-026b-4067-8569-1c55d65acbc8/resource/fcd670f0-713d-45f8-9eec-9d032233b08d/download/okullara-spor-malzemesi-yardimi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 219. Spor Organizasyonları Veri Seti

- CKAN package: [spor-organizasyonlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=5ff99e53-dd10-4bb6-afdd-5b779fdba5c1) — `5ff99e53-dd10-4bb6-afdd-5b779fdba5c1`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('5ff99e53-dd10-4bb6-afdd-5b779fdba5c1'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `37c7b3bc-0463-489e-92ed-816475109156` | Spor Organizasyonları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/5ff99e53-dd10-4bb6-afdd-5b779fdba5c1/resource/37c7b3bc-0463-489e-92ed-816475109156/download/spor-organizasyonlar.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 220. Spor Tesisleri Verileri

- CKAN package: [spor-tesisleri-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=bbe24378-f080-40ff-a431-a946dd3930cf) — `bbe24378-f080-40ff-a431-a946dd3930cf`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('bbe24378-f080-40ff-a431-a946dd3930cf'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `eb597f2f-36d5-430d-8fed-544913da5b42` | Spor Tesisleri Verileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/bbe24378-f080-40ff-a431-a946dd3930cf/resource/eb597f2f-36d5-430d-8fed-544913da5b42/download/spor-tesisleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 221. Su Kayıpları Listesi

- CKAN package: [su-kayiplari-listesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=901ea8a2-1090-41ed-8418-d0039dfb1268) — `901ea8a2-1090-41ed-8418-d0039dfb1268`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('901ea8a2-1090-41ed-8418-d0039dfb1268'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (11010 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `093a4779-b2bb-4ab7-8b4c-0a868bc81092` | Su Kayıpları Listesi | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsu/su-kayiplari-listesi) | fetch_raw (HTTP response bytes) |

### 222. Su Kayıpları Yıllık Raporları

- CKAN package: [su-kayiplari-yillik-raporlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=3e30b1dd-af1b-4022-8746-87ef90c73b3c) — `3e30b1dd-af1b-4022-8746-87ef90c73b3c`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('3e30b1dd-af1b-4022-8746-87ef90c73b3c'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/su-kayiplari-yillik-raporlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `0c70a23a-b293-4906-a348-2cbd5be65d86` | 2019 Yılı su kayıpları raporu | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/3e30b1dd-af1b-4022-8746-87ef90c73b3c/resource/0c70a23a-b293-4906-a348-2cbd5be65d86/download/su-kayiplari-2019.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `45614495-496c-48a1-93c5-e928dbf743cf` | 2019 Yılı su kayıpları raporu | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/3e30b1dd-af1b-4022-8746-87ef90c73b3c/resource/45614495-496c-48a1-93c5-e928dbf743cf/download/su-kayiplari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 223. Su Üretiminin Aylara ve Kaynaklara Göre Dağılımı

- CKAN package: [su-uretiminin-aylara-ve-kaynaklara-gore-dagilimi](https://acikveri.bizizmir.com/api/3/action/package_show?id=1bce8c36-b100-4e6d-b508-130ec45c82f7) — `1bce8c36-b100-4e6d-b508-130ec45c82f7`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izsu.get_su_uretimi_dagilimi
- Generic interfaces: ckan.get_package('1bce8c36-b100-4e6d-b508-130ec45c82f7'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: izsu.get_su_uretimi_dagilimi (src/izmir_open_data/endpoints/izsu.py:134; matching implemented URL https://openapi.izmir.bel.tr/api/izsu/suuretiminindagilimi) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/su-uretiminin-aylara-ve-kaynaklara-gore-dagilimi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c6dc395e-ea49-49ed-bd67-0521cee11db4` | Su Üretiminin Aylara ve Kaynaklara Göre Dağılımı | API | False | [URL](https://openapi.izmir.bel.tr/api/izsu/suuretiminindagilimi) | fetch_raw (HTTP response bytes); izsu.get_su_uretimi_dagilimi (src/izmir_open_data/endpoints/izsu.py:134; matching implemented URL https://openapi.izmir.bel.tr/api/izsu/suuretiminindagilimi) |
| `e3f93f98-38a3-41d9-b89e-a7d1d378475b` | Su Üretiminin Aylara ve Kaynaklara Göre Dağılımı | CSV | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-su-uretiminin-aylara-ve-kaynaklara-gore-dagilimi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `799f8144-0cef-4783-bc8b-4727afd5ad3d` | Su Üretiminin Aylara ve Kaynaklara Göre Dağılımı | XLSX | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-su-uretiminin-aylara-ve-kaynaklara-gore-dagilimi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 224. Süt Kuzusu Projesi Kapsamında Çocuklara Süt Yardımı

- CKAN package: [sut-yardimi](https://acikveri.bizizmir.com/api/3/action/package_show?id=1b115363-9b33-4f63-a8ed-ae29b76ad637) — `1b115363-9b33-4f63-a8ed-ae29b76ad637`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('1b115363-9b33-4f63-a8ed-ae29b76ad637'); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: HEAD 200 (HEAD response only)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/sut-yardimi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `f1eb50d8-35d4-4bd4-9094-5ec4c6e53b9f` | Çocuklara Süt Yardımı | CSV | False | [URL](https://openfiles.izmir.bel.tr/100452/docs/izbb-sosyal-yardim-sut.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `1f808f5b-dae8-4891-b856-fd844f5db427` | Çocuklara Süt Yardımı | XLSX | False | [URL](https://openfiles.izmir.bel.tr/100452/docs/izbb-sosyal-yardim-sut.xlsx) | fetch_raw (HTTP response bytes) |
| `eeeb0134-cce4-433e-8918-4d12c8b74584` | Süt Kuzusu Projesi Hakkında Bilgi | HTML | False | [URL](https://bizvariz.izmir.bel.tr/sutKuzusu) | fetch_raw (HTTP response bytes) |

### 225. Tabiiyete Göre Yabancı Uyruklu Nüfus

- CKAN package: [taabiyete-gore-yabanci-uyruklu-nufus](https://acikveri.bizizmir.com/api/3/action/package_show?id=f6a5ce94-e9dc-4990-8f0f-646934a27efd) — `f6a5ce94-e9dc-4990-8f0f-646934a27efd`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f6a5ce94-e9dc-4990-8f0f-646934a27efd'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/taabiyete-gore-yabanci-uyruklu-nufus

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `6e06d879-ce0e-4016-bc81-f9bf002e793b` | 2023 İlçelerin Tabiiyete Göre Yabancı Nüfus Bilgileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/f6a5ce94-e9dc-4990-8f0f-646934a27efd/resource/6e06d879-ce0e-4016-bc81-f9bf002e793b/download/taabiyete-gore-yabanci-nufus.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `80bf77e5-5b42-4601-81c2-57cb9e027bca` | 2023 İlçelerin Tabiiyete Göre Yabancı Nüfus Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f6a5ce94-e9dc-4990-8f0f-646934a27efd/resource/80bf77e5-5b42-4601-81c2-57cb9e027bca/download/taabiyete-gore-yabanci-nufus.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `8959015d-c4a3-452e-b5f9-25459ed131e9` | 2022 İlçelerin Tabiiyete Göre Yabancı Nüfus Bilgileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/f6a5ce94-e9dc-4990-8f0f-646934a27efd/resource/8959015d-c4a3-452e-b5f9-25459ed131e9/download/taabiyete-gore-yabanci-nufus-2022.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `e3b38ff0-6deb-4134-ab9c-83423d59c5c8` | 2022 İlçelerin Tabiiyete Göre Yabancı Nüfus Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f6a5ce94-e9dc-4990-8f0f-646934a27efd/resource/e3b38ff0-6deb-4134-ab9c-83423d59c5c8/download/taabiyete-gore-yabanci-nufus.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 226. Taksi Durak Bilgileri

- CKAN package: [taksi-durak-bilgileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=05a570b5-ff3c-4547-b02f-292f6308398d) — `05a570b5-ff3c-4547-b02f-292f6308398d`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: taksi.get_durak_list
- Generic interfaces: ckan.get_package('05a570b5-ff3c-4547-b02f-292f6308398d'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: taksi.get_durak_list (src/izmir_open_data/endpoints/taksi.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/taksiduraklari) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/taksi-durak-bilgileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `264061d3-ca30-440e-ba92-7f14865188e8` | Taksi Durak Bilgileri | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/taksiduraklari) | fetch_raw (HTTP response bytes); taksi.get_durak_list (src/izmir_open_data/endpoints/taksi.py:10; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/taksiduraklari) |
| `64a72577-5f4c-404c-8842-780d88f351df` | Taksi Durak Bilgileri | CSV | True | [URL](https://openfiles.izmir.bel.tr/100104/docs/izbb-taksi-durak-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `54ef9e93-939d-4f27-96fc-fe082b018a7a` | Taksi Durak Bilgileri | XLSX | True | [URL](https://openfiles.izmir.bel.tr/100104/docs/izbb-taksi-durak-bilgileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 227. Tarihi Çarşı ve Hanlar konum Verisi

- CKAN package: [tarihi-carsi-ve-hanlar-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=de403271-3818-478e-90bd-b0492a2e6bb8) — `de403271-3818-478e-90bd-b0492a2e6bb8`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tarihi.get_tarihi_carsi_hanlar_list
- Generic interfaces: ckan.get_package('de403271-3818-478e-90bd-b0492a2e6bb8'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: tarihi.get_tarihi_carsi_hanlar_list success
- Evidence: tarihi.get_tarihi_carsi_hanlar_list (src/izmir_open_data/endpoints/tarihi.py:40; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/tarihicarsivehanlar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/tarihi-carsi-ve-hanlar-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `5e0e40da-9471-47c2-9cdb-0970b19055f1` | Tarihi Çarşı ve Hanlar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/tarihicarsivehanlar) | fetch_raw (HTTP response bytes); tarihi.get_tarihi_carsi_hanlar_list (src/izmir_open_data/endpoints/tarihi.py:40; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/tarihicarsivehanlar) |

### 228. Tarihi Su Yapıları Konum Verisi

- CKAN package: [tarihi-su-yapilari-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=0800f768-a9d3-4351-b252-26c11383289f) — `0800f768-a9d3-4351-b252-26c11383289f`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tarihi.get_tarihi_su_yapilari_list
- Generic interfaces: ckan.get_package('0800f768-a9d3-4351-b252-26c11383289f'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: tarihi.get_tarihi_su_yapilari_list success
- Evidence: tarihi.get_tarihi_su_yapilari_list (src/izmir_open_data/endpoints/tarihi.py:47; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/tarihisuyapilari) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/tarihi-su-yapilari-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `ce249f8c-f599-4a4f-9baf-864578ebd1e0` | Tarihi Su Yapıları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/tarihisuyapilari) | fetch_raw (HTTP response bytes); tarihi.get_tarihi_su_yapilari_list (src/izmir_open_data/endpoints/tarihi.py:47; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/tarihisuyapilari) |

### 229. Tarihi Yapılar Konum Verisi

- CKAN package: [tarihi-yapilar-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=a64948c2-350d-4acc-b7b4-fcd871e55417) — `a64948c2-350d-4acc-b7b4-fcd871e55417`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tarihi.get_tarihi_yapilar_list
- Generic interfaces: ckan.get_package('a64948c2-350d-4acc-b7b4-fcd871e55417'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: tarihi.get_tarihi_yapilar_list success
- Evidence: tarihi.get_tarihi_yapilar_list (src/izmir_open_data/endpoints/tarihi.py:54; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/tarihiyapilar) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https:// acikveri.bizizmir.com/dataset/tarihi-yapilar-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `827e5e7f-0610-4ee4-ab7a-30db148f42c9` | Tarihi Yapılar | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/tarihiyapilar) | fetch_raw (HTTP response bytes); tarihi.get_tarihi_yapilar_list (src/izmir_open_data/endpoints/tarihi.py:54; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/tarihiyapilar) |

### 230. Tarımsal Destekler

- CKAN package: [tarimsal-destekler](https://acikveri.bizizmir.com/api/3/action/package_show?id=3a195399-373d-4294-bb55-64e64b42a2de) — `3a195399-373d-4294-bb55-64e64b42a2de`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('3a195399-373d-4294-bb55-64e64b42a2de'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/tarimsal-destekler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `792b9053-3d04-444b-8bfb-c32eada75ea0` | Yıl ve İlçeler Bazında Verilen Tarımsal Destek Bilgileri | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/3a195399-373d-4294-bb55-64e64b42a2de/resource/792b9053-3d04-444b-8bfb-c32eada75ea0/download/tarmsal-destekler.xlsx) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `63bd18c8-7cc0-4de8-810b-c37cc5881826` | Zeytinde Halkalı Leke ile Mücadele Desteği | CSV | False | [URL](https://acikveri.bizizmir.com/dataset/3a195399-373d-4294-bb55-64e64b42a2de/resource/63bd18c8-7cc0-4de8-810b-c37cc5881826/download/zeytinde_halkal_leke_ile_mucadele_destegi.csv) | get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `d2f7eb8e-6f84-4cef-ab11-a99c2ef8c969` | Kırsalda Meyveciliğin Geliştirilmesi Desteği | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/3a195399-373d-4294-bb55-64e64b42a2de/resource/d2f7eb8e-6f84-4cef-ab11-a99c2ef8c969/download/tarimsal-destekler-meyvecilik.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `91f501b0-34ad-44f5-8f83-8430fc96255c` | Yıl ve İLçeler Bazında Verilen Tarımsal Destekler.xlsx | XLSX | False | [URL](https://acikveri.bizizmir.com/dataset/3a195399-373d-4294-bb55-64e64b42a2de/resource/91f501b0-34ad-44f5-8f83-8430fc96255c/download/yl-ve-ilceler-baznda-verilen-tarmsal-destekler.xlsx) | fetch_raw (HTTP response bytes) |

### 231. Tesisler ve Atıksu Miktarları

- CKAN package: [tesisler-ve-atiksu-miktarlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=d3620158-0814-489c-ace6-a8a5c0d4b42f) — `d3620158-0814-489c-ace6-a8a5c0d4b42f`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('d3620158-0814-489c-ace6-a8a5c0d4b42f'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/tesisler-ve-atiksu-miktarlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `1427ee01-1b38-4a2b-a1b8-ce13cd9140bd` | 2019 Tesisler ve Atıksu Arıtma Miktarları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/d3620158-0814-489c-ace6-a8a5c0d4b42f/resource/1427ee01-1b38-4a2b-a1b8-ce13cd9140bd/download/tesisler-atiksu-miktarlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `7ef2a2de-447e-4bc7-9255-9012e6f0b4c2` | Tesisler ve Atıksu Arıtma Miktarları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/d3620158-0814-489c-ace6-a8a5c0d4b42f/resource/7ef2a2de-447e-4bc7-9255-9012e6f0b4c2/download/tesisler-atiksu-miktarlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 232. Tıbbi Atık Tesisleri

- CKAN package: [tibbi-atik-tesisleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=f08cb569-8686-4fd9-bc73-9b67ad80c102) — `f08cb569-8686-4fd9-bc73-9b67ad80c102`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f08cb569-8686-4fd9-bc73-9b67ad80c102'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/tibbi-atik-tesisleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `cbd79974-99c4-4f7c-9370-38b5093cfaef` | Tıbbi Atık Tesisleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f08cb569-8686-4fd9-bc73-9b67ad80c102/resource/cbd79974-99c4-4f7c-9370-38b5093cfaef/download/tibbi-atk-sterilizasyon-tesisi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 233. Toplu Ulaşım Genel Biniş Adetleri

- CKAN package: [toplu-ulasim-genel-binis-raporu](https://acikveri.bizizmir.com/api/3/action/package_show?id=eb51e44a-da68-4cbd-b441-198a6958de9b) — `eb51e44a-da68-4cbd-b441-198a6958de9b`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('eb51e44a-da68-4cbd-b441-198a6958de9b'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/toplu-ulasim-genel-binis-raporu

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `ecde7ddc-ccee-46c9-a6c1-f533c9edd3ba` | Toplu Ulaşım Genel Biniş Adetleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/eb51e44a-da68-4cbd-b441-198a6958de9b/resource/ecde7ddc-ccee-46c9-a6c1-f533c9edd3ba/download/toplum-ulasm-genel-binis-adetleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `b70601fa-5c8b-48e3-8b0d-93b5927387f8` | 2015-2022 Toplu Ulaşım Genel Biniş Adetleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/eb51e44a-da68-4cbd-b441-198a6958de9b/resource/b70601fa-5c8b-48e3-8b0d-93b5927387f8/download/genel-binis-raporu_2015-2022.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 234. Toplu Ulaşım GTFS Verileri

- CKAN package: [toplu-ulasim-gtfs-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=c9516345-5599-41b7-b54e-f523ead9d110) — `c9516345-5599-41b7-b54e-f523ead9d110`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('c9516345-5599-41b7-b54e-f523ead9d110'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: HEAD 200 (HEAD response only)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/toplu-ulasim-gtfs-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `822f89be-48bf-4b36-8ed8-1912511032c4` | Otobüs GTFS verileri | ZIP | False | [URL](https://www.eshot.gov.tr/gtfs/bus-eshot-gtfs.zip) | fetch_raw (HTTP response bytes) |
| `89394f9a-635f-42fb-92eb-7f93019e28e4` | İzdeniz Vapur GTFS verileri | ZIP | False | [URL](https://www.izdeniz.com.tr/gtfs/ship-izdeniz-gtfs.zip) | fetch_raw (HTTP response bytes) |
| `c2995cbe-2e89-451b-86e7-2cc2a4f4a94a` | İzmir Metrosu GTFS Verileri | ZIP | False | [URL](https://www.izmirmetro.com.tr/gtfs/rail-metro-gtfs.zip) | fetch_raw (HTTP response bytes) |
| `87cf8842-8d4b-4b09-b34f-5c8a4c9478e1` | İzmir Tramvayı GTFS Verileri | ZIP | False | [URL](https://www.tramizmir.com/gtfs/rail-tramizmir-gtfs.zip) | fetch_raw (HTTP response bytes) |
| `0809d6dc-ab87-4690-9aee-28abf64f484c` | İzmir Banliyö(İzban) GTFS Verileri | ZIP | False | [URL](https://www.izban.com.tr/gtfs/rail-izban-gtfs.zip) | fetch_raw (HTTP response bytes) |

### 235. Toplum Sağlığı Eğitimleri

- CKAN package: [toplum-sagligi-egitimleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=8da5310d-b94a-4e40-ae93-d983ca82c3a0) — `8da5310d-b94a-4e40-ae93-d983ca82c3a0`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('8da5310d-b94a-4e40-ae93-d983ca82c3a0'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/toplum-sagligi-egitimleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a273b34a-0bb4-4aef-afa2-1c12d0271dee` | Toplum Sağlığı Eğitimleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/8da5310d-b94a-4e40-ae93-d983ca82c3a0/resource/a273b34a-0bb4-4aef-afa2-1c12d0271dee/download/saglik-egitimleri-istatistikleri-2019-2026.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 236. Trafik Kameraları

- CKAN package: [trafik-kameralari](https://acikveri.bizizmir.com/api/3/action/package_show?id=a5cda2f2-ccbd-4fac-a4bb-c691abff28f1) — `a5cda2f2-ccbd-4fac-a4bb-c691abff28f1`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: izum.get_kameralar; trafik.get_kamera_list
- Generic interfaces: ckan.get_package('a5cda2f2-ccbd-4fac-a4bb-c691abff28f1'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: izum.get_kameralar (src/izmir_open_data/endpoints/izum.py:85; matching implemented URL https://acikveri.bizizmir.com/dataset/a5cda2f2-ccbd-4fac-a4bb-c691abff28f1/resource/b91cb15d-05c6-45b7-8a75-48e030aad368/download/trafikkameralari.csv) | trafik.get_kamera_list (src/izmir_open_data/endpoints/trafik.py:17; matching implemented URL https://acikveri.bizizmir.com/dataset/a5cda2f2-ccbd-4fac-a4bb-c691abff28f1/resource/b91cb15d-05c6-45b7-8a75-48e030aad368/download/trafikkameralari.csv) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/trafik-kameralari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `b91cb15d-05c6-45b7-8a75-48e030aad368` | Trafik Kameraları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/a5cda2f2-ccbd-4fac-a4bb-c691abff28f1/resource/b91cb15d-05c6-45b7-8a75-48e030aad368/download/trafikkameralari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); izum.get_kameralar (src/izmir_open_data/endpoints/izum.py:85; matching implemented URL https://acikveri.bizizmir.com/dataset/a5cda2f2-ccbd-4fac-a4bb-c691abff28f1/resource/b91cb15d-05c6-45b7-8a75-48e030aad368/download/trafikkameralari.csv); trafik.get_kamera_list (src/izmir_open_data/endpoints/trafik.py:17; matching implemented URL https://acikveri.bizizmir.com/dataset/a5cda2f2-ccbd-4fac-a4bb-c691abff28f1/resource/b91cb15d-05c6-45b7-8a75-48e030aad368/download/trafikkameralari.csv) |

### 237. Tramvay Seferleri

- CKAN package: [tramvay-seferleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=45b6053a-9f77-4eaa-ae10-e195d704ba1f) — `45b6053a-9f77-4eaa-ae10-e195d704ba1f`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tramvay.get_sefer_siklik_list
- Generic interfaces: ckan.get_package('45b6053a-9f77-4eaa-ae10-e195d704ba1f'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: dedicated: tramvay.get_sefer_siklik_list success
- Evidence: tramvay.get_sefer_siklik_list (src/izmir_open_data/endpoints/tramvay.py:112; matching implemented URL https://openapi.izmir.bel.tr/api/tramvay/seferler/{}) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: tramvay.get_sefer_list (src/izmir_open_data/endpoints/tramvay.py:88; implemented targets: https://openapi.izmir.bel.tr/api/tramvay/seferler; no current resource URL/active UUID match)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/tramvay-seferleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a00469d8-040c-45a0-a088-c65c63a68ff6` | Tramvay Sefer Sıklığı | API | False | [URL](https://openapi.izmir.bel.tr/api/tramvay/seferler/{seferId}) | fetch_raw (HTTP response bytes); tramvay.get_sefer_siklik_list (src/izmir_open_data/endpoints/tramvay.py:112; matching implemented URL https://openapi.izmir.bel.tr/api/tramvay/seferler/{}) |

### 238. Atık Transfer İstasyonları

- CKAN package: [transfer-istasyonlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=a31477a9-8fd8-44dd-bee0-1af8cbca9364) — `a31477a9-8fd8-44dd-bee0-1af8cbca9364`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('a31477a9-8fd8-44dd-bee0-1af8cbca9364'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/transfer-istasyonlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `12a402d5-0166-441b-9cd4-9e14ee77329a` | Atık Transfer İstasyonları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/a31477a9-8fd8-44dd-bee0-1af8cbca9364/resource/12a402d5-0166-441b-9cd4-9e14ee77329a/download/transfer-istasyonlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 239. Tren Garları

- CKAN package: [tren-garlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=3d374d18-2018-423f-90b0-3ba19834929a) — `3d374d18-2018-423f-90b0-3ba19834929a`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: tren.get_tren_garlari_list
- Generic interfaces: ckan.get_package('3d374d18-2018-423f-90b0-3ba19834929a'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: tren.get_tren_garlari_list (src/izmir_open_data/endpoints/tren.py:12; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/trengarlari) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/tren-garlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `bfd5bebd-990d-47d3-8060-f0a97a286317` | Tren Garları | API | False | [URL](https://openapi.izmir.bel.tr/api/ibb/cbs/trengarlari) | fetch_raw (HTTP response bytes); tren.get_tren_garlari_list (src/izmir_open_data/endpoints/tren.py:12; matching implemented URL https://openapi.izmir.bel.tr/api/ibb/cbs/trengarlari) |
| `e23de746-de22-4ceb-a67f-b470171fe92b` | Tren Garları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/3d374d18-2018-423f-90b0-3ba19834929a/resource/e23de746-de22-4ceb-a67f-b470171fe92b/download/tren-garlari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `a494ff24-6d85-4191-be06-b42ad1fb5384` | Tren Garları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/3d374d18-2018-423f-90b0-3ba19834929a/resource/a494ff24-6d85-4191-be06-b42ad1fb5384/download/tren-garlari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 240. Turizm Amaçlı Sportif Faaliyetler

- CKAN package: [turizm-amacli-sportif-faaliyetler](https://acikveri.bizizmir.com/api/3/action/package_show?id=d6f81619-bc64-437a-b026-6c7db93e4c66) — `d6f81619-bc64-437a-b026-6c7db93e4c66`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('d6f81619-bc64-437a-b026-6c7db93e4c66'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/turizm-amacli-sportif-faaliyetler

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `5a31820a-8807-40e5-8a63-9fb0412b9f3c` | Sportif Faaliyetler Listesi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/d6f81619-bc64-437a-b026-6c7db93e4c66/resource/5a31820a-8807-40e5-8a63-9fb0412b9f3c/download/turizm-sportif-faaliyetler-temmuz.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `7c1290aa-7c6b-4e21-8a32-4fa7ab3e59d2` | Sportif Faaliyetler Listesi | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/d6f81619-bc64-437a-b026-6c7db93e4c66/resource/7c1290aa-7c6b-4e21-8a32-4fa7ab3e59d2/download/turizm-sportif-faaliyetler-temmuz.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 241. Turizm Bilgilendirme Ofisleri Konum Verisi

- CKAN package: [turizm-bilgilendirme-ofisleri-konum-verisi](https://acikveri.bizizmir.com/api/3/action/package_show?id=b8497cf8-9448-4d1a-81cd-93aa72a8b4b4) — `b8497cf8-9448-4d1a-81cd-93aa72a8b4b4`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('b8497cf8-9448-4d1a-81cd-93aa72a8b4b4'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: http://acikveri.bizizmir.com/dataset/turizm-bilgilendirme-ofisleri-konum-verisi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `3f28cf85-4d8b-44c1-abd8-a7ea27df47a7` | Turizm Bilgilendirme Ofisleri Konum Verisi | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/b8497cf8-9448-4d1a-81cd-93aa72a8b4b4/resource/3f28cf85-4d8b-44c1-abd8-a7ea27df47a7/download/turizm-bilgilendirme-ofisleri-konum-verisi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `4b071eb4-bd82-4562-af30-b7ac330780df` | Turizm Bilgilendirme Ofisleri Konum Verisi | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/b8497cf8-9448-4d1a-81cd-93aa72a8b4b4/resource/4b071eb4-bd82-4562-af30-b7ac330780df/download/turizm-bilgilendirme-ofisleri-konum-verisi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 242. Turizm Tesisleri

- CKAN package: [turizm-tesisleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=fd36f3c4-3dfb-4477-ada0-8b6e608d7a10) — `fd36f3c4-3dfb-4477-ada0-8b6e608d7a10`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('fd36f3c4-3dfb-4477-ada0-8b6e608d7a10'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/turizm-tesisleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `8a4aaa3e-0a0c-4c1d-8988-dcfd6296f869` | Tesis Bilgileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/fd36f3c4-3dfb-4477-ada0-8b6e608d7a10/resource/8a4aaa3e-0a0c-4c1d-8988-dcfd6296f869/download/yillara-gore-tesis-bilgileri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `2c66fad9-3b2a-40c1-96c9-bf47d4126ff0` | Tesis Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/fd36f3c4-3dfb-4477-ada0-8b6e608d7a10/resource/2c66fad9-3b2a-40c1-96c9-bf47d4126ff0/download/yillara-gore-tesis-bilgileri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 243. Turuncu Çember Sertifikası Alan İşletmeler Listesi

- CKAN package: [turuncu-cember-sertifikasi-alan-isletmeler-listesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=323d4230-ee85-45db-97e9-aca2c315d2da) — `323d4230-ee85-45db-97e9-aca2c315d2da`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('323d4230-ee85-45db-97e9-aca2c315d2da'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:243-330 (raw HTTP)
- Related methods requiring verification: turuncucember.get_isletmeler (src/izmir_open_data/endpoints/turuncucember.py:9; implemented targets: https://openapi.izmir.bel.tr/api/ibb/turuncucember/isletmeler; no current resource URL/active UUID match) | turuncucember.get_isletme (src/izmir_open_data/endpoints/turuncucember.py:13; implemented targets: https://openapi.izmir.bel.tr/api/ibb/turuncucember/isletme/{}; no current resource URL/active UUID match) | turuncucember.get_sayilar (src/izmir_open_data/endpoints/turuncucember.py:17; implemented targets: https://openapi.izmir.bel.tr/api/ibb/turuncucember/sayilar; no current resource URL/active UUID match)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/turuncu-cember-sertifikasi-alan-isletmeler-listesi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `4fae2868-9cf0-4379-b7c7-b93420c65534` | Turuncu Çember | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/323d4230-ee85-45db-97e9-aca2c315d2da/resource/4fae2868-9cf0-4379-b7c7-b93420c65534/download/turuncu-cember.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 244. Ücretsiz-Kablosuz İnternet (WizmirNET) Hizmeti Verileri

- CKAN package: [ucretsiz-kablosuz-internet-wizmirnet-hizmeti-verileri](https://acikveri.bizizmir.com/api/3/action/package_show?id=930cf6ae-fa1c-459f-9ef7-5001fed8d936) — `930cf6ae-fa1c-459f-9ef7-5001fed8d936`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('930cf6ae-fa1c-459f-9ef7-5001fed8d936'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/ucretsiz-kablosuz-internet-wizmirnet-hizmeti-verileri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `535b7b93-8514-4da4-8348-c711a2c381b5` | Üye Olma Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/930cf6ae-fa1c-459f-9ef7-5001fed8d936/resource/535b7b93-8514-4da4-8348-c711a2c381b5/download/uye_olma_sayisi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `1e6f54bc-2f80-4ebf-8936-8ddd2ac6d1e4` | Bağlantı Süreleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/930cf6ae-fa1c-459f-9ef7-5001fed8d936/resource/1e6f54bc-2f80-4ebf-8936-8ddd2ac6d1e4/download/toplam-baglanti-suresi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `0cd6149b-5965-4a28-ad6d-209ad08e20ae` | Download Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/930cf6ae-fa1c-459f-9ef7-5001fed8d936/resource/0cd6149b-5965-4a28-ad6d-209ad08e20ae/download/toplam-indirme.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `51dae3ef-cb49-4b8a-8b2a-5bf409bd1bf5` | Upload Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/930cf6ae-fa1c-459f-9ef7-5001fed8d936/resource/51dae3ef-cb49-4b8a-8b2a-5bf409bd1bf5/download/toplam-yukleme_enson.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 245. Toplu Ulaşım Ücret Tarifeleri

- CKAN package: [ulasim-ucret-tarifeleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=a6934121-cc26-45ef-a933-9c6a009754fb) — `a6934121-cc26-45ef-a933-9c6a009754fb`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('a6934121-cc26-45ef-a933-9c6a009754fb'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: HEAD 200 (HEAD response only)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)
- Published external link: https://www.izmirimkart.com.tr/tr/tarife-ucretlendirme/59/41

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `8b9ceb5d-3e96-4b8e-ba34-5353dcdd37c4` | Toplu Ulaşım Ücret Tarifeleri | HTML | False | [URL](https://www.izmirimkart.com.tr/tarife-ve-ucretlendirme) | fetch_raw (HTTP response bytes) |

### 246. Vapur Hareket Saatleri

- CKAN package: [vapur-hareket-saatleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=097bd0e9-985b-4d5a-99d0-a6b017d4e26e) — `097bd0e9-985b-4d5a-99d0-a6b017d4e26e`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: vapur.get_calisma_gunleri; vapur.get_hareket_saatleri; vapur.get_hareket_saatleri_by_hat
- Generic interfaces: ckan.get_package('097bd0e9-985b-4d5a-99d0-a6b017d4e26e'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: vapur.get_hareket_saatleri (src/izmir_open_data/endpoints/vapur.py:77; matching implemented URL https://openapi.izmir.bel.tr/api/izdeniz/vapursaatleri/{}/{}/{}/{}) | vapur.get_calisma_gunleri (src/izmir_open_data/endpoints/vapur.py:95; matching implemented URL https://openapi.izmir.bel.tr/api/izdeniz/gunler) | vapur.get_hareket_saatleri_by_hat (src/izmir_open_data/endpoints/vapur.py:102; matching implemented URL https://openapi.izmir.bel.tr/api/izdeniz/iskelesefersaatleri/{}/{}) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/vapur-hareket-saatleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `aaf102da-5058-46c7-8533-66262b55f1e1` | Vapur Hareket Saatleri | API | False | [URL](https://openapi.izmir.bel.tr/api/izdeniz/vapursaatleri/{kalkis}/{varis}/{gunTipi}/{detay}) | fetch_raw (HTTP response bytes); vapur.get_hareket_saatleri (src/izmir_open_data/endpoints/vapur.py:77; matching implemented URL https://openapi.izmir.bel.tr/api/izdeniz/vapursaatleri/{}/{}/{}/{}) |
| `8fdaf7c1-17cb-46b9-8853-459f7be0388a` | İskele Bazlı Vapur Hareket Saatleri | API | False | [URL](https://openapi.izmir.bel.tr/api/izdeniz/iskelesefersaatleri/{iskeleId}/{gunId}) | fetch_raw (HTTP response bytes); vapur.get_hareket_saatleri_by_hat (src/izmir_open_data/endpoints/vapur.py:102; matching implemented URL https://openapi.izmir.bel.tr/api/izdeniz/iskelesefersaatleri/{}/{}) |
| `4be2ecc6-f111-490a-bd0f-72e0fa573739` | Vapurların Çalışma Günleri | API | False | [URL](https://openapi.izmir.bel.tr/api/izdeniz/gunler) | fetch_raw (HTTP response bytes); vapur.get_calisma_gunleri (src/izmir_open_data/endpoints/vapur.py:95; matching implemented URL https://openapi.izmir.bel.tr/api/izdeniz/gunler) |
| `b5e67705-4467-403b-9a25-87daf5cd9192` | Vapurların Çalışma Günleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/097bd0e9-985b-4d5a-99d0-a6b017d4e26e/resource/b5e67705-4467-403b-9a25-87daf5cd9192/download/vapur-calima-gunleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 247. Yabancı Turist İstatistikleri

- CKAN package: [yabanci-turist-istatistikleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=f8c78580-67b5-4329-8856-9852cdf4669e) — `f8c78580-67b5-4329-8856-9852cdf4669e`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('f8c78580-67b5-4329-8856-9852cdf4669e'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/yabanci-turist-istatistikleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `eb033c80-a695-42b6-bf23-8d420c30ebf2` | Gelen Yabancı Turist İstatistikleri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/f8c78580-67b5-4329-8856-9852cdf4669e/resource/eb033c80-a695-42b6-bf23-8d420c30ebf2/download/gelen-yabanci-turist-sayisi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `77d05214-018e-46f3-a049-b4326ecb4fac` | Gelen Yabancı Turist İstatistikleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/f8c78580-67b5-4329-8856-9852cdf4669e/resource/77d05214-018e-46f3-a049-b4326ecb4fac/download/gelen-yabanci-turist-sayisi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 248. Sosyal Yardım Talebinde Bulunan Hemşehrilerimize Yapılan Yardımlar

- CKAN package: [yapilan-sosyal-yardimlar](https://acikveri.bizizmir.com/api/3/action/package_show?id=42afbfc8-3df6-4225-86b9-330c0e10af3b) — `42afbfc8-3df6-4225-86b9-330c0e10af3b`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('42afbfc8-3df6-4225-86b9-330c0e10af3b'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/yapilan-sosyal-yardimlar

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `9f36cc61-540f-49b9-a795-9eb604f88281` | Yapılan Sosyal Yardımların Türüne, Tipine ve Cinsiyete Göre İstatistiki Bilgiler | CSV | True | [URL](https://openfiles.izmir.bel.tr/111349/docs/izbb-yapilan-sosyal-yardimlar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `683857fd-c8ed-4b78-a773-94812d444604` | Yapılan Sosyal Yardımların Türüne, Tipine ve Cinsiyete Göre İstatistiki Bilgiler | XLSX | False | [URL](https://acikveri.bizizmir.com/dataset/42afbfc8-3df6-4225-86b9-330c0e10af3b/resource/683857fd-c8ed-4b78-a773-94812d444604/download/izbb-yapilan-sosyal-yardimlar.xlsx) | fetch_raw (HTTP response bytes) |
| `5a3df983-cf0b-453f-b811-74b5d3e700c5` | 2012 -2022 Yılları Arasında Yapılan Sosyal Yardımların Tür, Tip ve Cinsiyet  Bilgileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/42afbfc8-3df6-4225-86b9-330c0e10af3b/resource/5a3df983-cf0b-453f-b811-74b5d3e700c5/download/2012-2022-yllar-arasnda-yaplan-sosyal-yardmlar.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 249. Yarımada Bağ Yolu Gezi Rotaları

- CKAN package: [yarimada-bag-yolu-gezi-rotalari](https://acikveri.bizizmir.com/api/3/action/package_show?id=ad22762f-d846-4979-b4aa-d7935f4c81d7) — `ad22762f-d846-4979-b4aa-d7935f4c81d7`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('ad22762f-d846-4979-b4aa-d7935f4c81d7'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/yarimada-bag-yolu-gezi-rotalari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `e611a277-a04b-4d2e-abcf-e14c1feaec00` | Yarımada Bağ Yolu Gezi Rotaları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/ad22762f-d846-4979-b4aa-d7935f4c81d7/resource/e611a277-a04b-4d2e-abcf-e14c1feaec00/download/ba-yolu.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 250. Yarımada Yürüyüş ve Bisiklet Yolu Gezi Rotaları

- CKAN package: [yarimada-yuruyus-ve-bisiklet-yolu-gezi-rotalari](https://acikveri.bizizmir.com/api/3/action/package_show?id=48fa21a3-b286-40f2-a286-28aa9dc328df) — `48fa21a3-b286-40f2-a286-28aa9dc328df`; type dataset.
- Classification: **Dedicated SDK method**.
- SDK matches: spor.get_yuruyus_yollari
- Generic interfaces: ckan.get_package('48fa21a3-b286-40f2-a286-28aa9dc328df'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: spor.get_yuruyus_yollari (src/izmir_open_data/endpoints/spor.py:84; matching implemented URL https://acikveri.bizizmir.com/dataset/48fa21a3-b286-40f2-a286-28aa9dc328df/resource/4896beb8-0139-4135-9475-d790c18bbb19/download/yuruyus-yollar.csv) | src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/yarimada-yuruyus-ve-bisiklet-yolu-gezi-rotalari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `4896beb8-0139-4135-9475-d790c18bbb19` | Yarımada Yürüyüş ve Bisiklet Yolu Gezi Rotaları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/48fa21a3-b286-40f2-a286-28aa9dc328df/resource/4896beb8-0139-4135-9475-d790c18bbb19/download/yuruyus-yollar.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes); spor.get_yuruyus_yollari (src/izmir_open_data/endpoints/spor.py:84; matching implemented URL https://acikveri.bizizmir.com/dataset/48fa21a3-b286-40f2-a286-28aa9dc328df/resource/4896beb8-0139-4135-9475-d790c18bbb19/download/yuruyus-yollar.csv) |

### 251. Yarımada Zeytin Yolu Gezi Rotaları

- CKAN package: [yarimada-zeytin-yolu-gezi-rotalari](https://acikveri.bizizmir.com/api/3/action/package_show?id=53cd13fe-46c7-4527-b61f-2a64fa6e896a) — `53cd13fe-46c7-4527-b61f-2a64fa6e896a`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('53cd13fe-46c7-4527-b61f-2a64fa6e896a'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/yarimada-zeytin-yolu-gezi-rotalari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `903ba502-b25d-4d1b-a822-b6535c263c82` | Yarımada Zeytin Yolu Gezi Rotaları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/53cd13fe-46c7-4527-b61f-2a64fa6e896a/resource/903ba502-b25d-4d1b-a822-b6535c263c82/download/zeytin-yolu.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 252. Sıcak Yemek, Çorba, Pide, Kumanya, İkramlık ve Kahvaltılık Desteği

- CKAN package: [yemek-corba-pide-kumanya-destegi](https://acikveri.bizizmir.com/api/3/action/package_show?id=b656f869-b9c6-4305-895a-1047350afe63) — `b656f869-b9c6-4305-895a-1047350afe63`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('b656f869-b9c6-4305-895a-1047350afe63'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/yemek-corba-pide-kumanya-destegi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `98c11b1c-095f-4135-b7a2-ca0e72a7489c` | Yemek Yardımları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/b656f869-b9c6-4305-895a-1047350afe63/resource/98c11b1c-095f-4135-b7a2-ca0e72a7489c/download/asevi-gunluk-yardm-.xlsx) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `86ec770d-b4ec-470b-aeda-f1d7717c7db0` | Yemek Yardımları | XLSX | True | Missing URL | CKAN datastore_search / dump |

### 253. Yıllara Göre İstihdam Sayıları

- CKAN package: [yillara-gore-istihdam-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=ac29fd33-446c-414e-afaf-f8c4d641fc8f) — `ac29fd33-446c-414e-afaf-f8c4d641fc8f`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('ac29fd33-446c-414e-afaf-f8c4d641fc8f'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/yillara-gore-istihdam-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `9f3f8ea8-bfdb-4fc1-a0fd-d607341c4ebf` | İstihdam Sayıları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/ac29fd33-446c-414e-afaf-f8c4d641fc8f/resource/9f3f8ea8-bfdb-4fc1-a0fd-d607341c4ebf/download/yillara-gore-istihdam-sayilari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `b03c1ee1-3335-49ab-ac60-ee1bc2faff20` | İstihdam Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/ac29fd33-446c-414e-afaf-f8c4d641fc8f/resource/b03c1ee1-3335-49ab-ac60-ee1bc2faff20/download/yillara-gore-istihdam-sayilari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 254. Vapurların Yıllara Göre Yolcu ve Araç Taşıma Sayıları

- CKAN package: [yillara-gore-yolcu-ve-arac-tasima-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=40918af7-dd85-4ac7-88a4-31b46ed05250) — `40918af7-dd85-4ac7-88a4-31b46ed05250`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('40918af7-dd85-4ac7-88a4-31b46ed05250'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/yillara-gore-yolcu-ve-arac-tasima-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `65c6d14b-5b7b-475d-89ac-1c9ed65a4042` | Yıllara Göre Yolcu Ve Araç Taşıma Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/40918af7-dd85-4ac7-88a4-31b46ed05250/resource/65c6d14b-5b7b-475d-89ac-1c9ed65a4042/download/izdeniz-yillara-gore-yolcu-asima-sayilari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `002074cf-4877-4885-98a8-ba8666e8f392` | Yıllara Göre Yolcu ve Araç Taşıma Sayıları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/40918af7-dd85-4ac7-88a4-31b46ed05250/resource/002074cf-4877-4885-98a8-ba8666e8f392/download/izdeniz-yllara-gore-yolcu-ve-arac-saylar_.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 255. Yıllık/Aylık Abone Sayıları

- CKAN package: [yillik-aylik-abone-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=eca69bae-142e-4b2f-a6d1-c9cbc76e4698) — `eca69bae-142e-4b2f-a6d1-c9cbc76e4698`; type dataset.
- Classification: **Accessible through generic CSV/resource download only**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('eca69bae-142e-4b2f-a6d1-c9cbc76e4698'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: raw: GET 200 (1243765 response bytes)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `23e35599-f1c8-4537-a5fc-b0f86ce1a610` | Yıllık Aylık Abone Sayıları | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsu/yillik-abone-sayilari/{yyyy}/{MM}) | fetch_raw (HTTP response bytes) |

### 256. Yıllık/Aylık Mahalle Bazlı Su Tüketim Listesi

- CKAN package: [yillik-aylik-mahalle-bazli-su-tuketim-listesi](https://acikveri.bizizmir.com/api/3/action/package_show?id=93ec37c1-42c8-4774-84a3-fd2c5505f2b0) — `93ec37c1-42c8-4774-84a3-fd2c5505f2b0`; type dataset.
- Classification: **Ambiguous / requires manual verification**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('93ec37c1-42c8-4774-84a3-fd2c5505f2b0'); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: Correct documented year/month and OData requests timed out for multiple periods (including official sample); archive-overlapping 2024/09 returned HTTP 502 after 120.31 s. Missing-month control returned documented HTTP 400. Exact CKAN Datastore UUID returned 404. Related archive confirmed 1,143,347 rows, January 2014–September 2024, average consumption field versus API total consumption; September 2024 filter returned 3,107 rows; newer or equivalent exact API payload remains unverified.
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); core/client.py:243-330 (raw HTTP)

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `d369283b-072a-4515-b415-e2a681295911` | Yıllık Mahalle Bazlı Su Tüketim Oranları | API | False | [URL](https://acikveriwapi.izmir.bel.tr/AcikVeriIzsu/yillik-mahalle-bazli-tuketim-oranlari/{yyyy}/{MM}) | fetch_raw (HTTP response bytes) |

- Follow-up verified route or related fallback: https://acikveri.bizizmir.com/api/3/action/datastore_search?resource_id=7a7485e5-2f04-4daf-9cc0-75ef1c24bc23&limit=1 (related historical archive only)
- SDK interface: Related archive only: client.ckan.search_datastore("7a7485e5-2f04-4daf-9cc0-75ef1c24bc23", limit=1); client.get_csv(archive_url)
- Source evidence: https://acikveriwapi.izmir.bel.tr/openapi/izsu.json (documented path and parameters); src/izmir_open_data/core/client.py:243-330,520-579; endpoints/ckan.py:55-83
- [Targeted follow-up probes](followup-probes.jsonl).


### 257. Yıllık İlçe Bazında Abone Sayıları

- CKAN package: [yillik-ilce-bazinda-abone-sayilari](https://acikveri.bizizmir.com/api/3/action/package_show?id=ad72206b-dfac-4d91-a106-429a862f2ba1) — `ad72206b-dfac-4d91-a106-429a862f2ba1`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('ad72206b-dfac-4d91-a106-429a862f2ba1'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/yillik-ilce-bazinda-abone-sayilari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `1d981da9-cff7-43ed-8794-6a2753fe40a8` | Yıllık İlçe ve Abone Tipi Bazında Abone Sayıları | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/ad72206b-dfac-4d91-a106-429a862f2ba1/resource/1d981da9-cff7-43ed-8794-6a2753fe40a8/download/yillik-ilce-abone-sayilari.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `62f4cf31-9ca8-4713-9967-6f1d719e22ad` | Yıllık İlçe ve Abone Tipi Bazında Abone Sayıları | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/ad72206b-dfac-4d91-a106-429a862f2ba1/resource/62f4cf31-9ca8-4713-9967-6f1d719e22ad/download/yillik-ilce-abone-sayilari.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 258. Yıllık İlçe ve Mahalle Bazlı Su Tüketim Miktarları

- CKAN package: [yillik-ilce-ve-mahalle-bazli-su-tuketim-miktarlari](https://acikveri.bizizmir.com/api/3/action/package_show?id=98fe31a5-3d2f-46b5-b548-0102a4648e6a) — `98fe31a5-3d2f-46b5-b548-0102a4648e6a`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('98fe31a5-3d2f-46b5-b548-0102a4648e6a'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/yillik-ilce-ve-mahalle-bazli-su-tuketim-miktarlari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `7a7485e5-2f04-4daf-9cc0-75ef1c24bc23` | Yıllık İlçe ve Mahalle Su Tüketim Miktarları | CSV | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-yillik-ilce-mahalle-su-tuketimi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `f97d83ca-9504-43f9-8373-f9f9d2455520` | Yıllık İlçe ve Mahalle Su Tüketim Miktarları | XLSX | True | [URL](https://openfiles.izmir.bel.tr/309436/docs/izsu-yillik-ilce-mahalle-su-tuketimi.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 259. Yıllık Su, Atık Su ve K.Ö.P. Tarifeleri

- CKAN package: [yillik-tarife-bilgileri-artislari](https://acikveri.bizizmir.com/api/3/action/package_show?id=0cac8e06-2fa3-49f3-af2b-2e203c891b33) — `0cac8e06-2fa3-49f3-af2b-2e203c891b33`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('0cac8e06-2fa3-49f3-af2b-2e203c891b33'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/yillik-tarife-bilgileri-artislari

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `a523da27-7756-439b-83ed-1da073d8dc86` | Yıllık Tarife Bilgileri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/0cac8e06-2fa3-49f3-af2b-2e203c891b33/resource/a523da27-7756-439b-83ed-1da073d8dc86/download/su-atiksu-tarifeleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `4fb208b2-6af3-4158-a9b4-a15ecabcd073` | Yıllık Tarife Bilgileri | XLSX | True | [URL](https://acikveri.bizizmir.com/dataset/0cac8e06-2fa3-49f3-af2b-2e203c891b33/resource/4fb208b2-6af3-4158-a9b4-a15ecabcd073/download/su-atiksu-tarifeleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |

### 260. Yiyecek, İçecek Büfeleri

- CKAN package: [yiyecek-icecek-bufeleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=e47cb0fb-0c14-413e-9a3b-905064e49365) — `e47cb0fb-0c14-413e-9a3b-905064e49365`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('e47cb0fb-0c14-413e-9a3b-905064e49365'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/yiyecek-icecek-bufeleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `de21385e-e20a-468b-b7ea-9bd9ac286570` | Yiyecek, İçecek Büfeleri | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/e47cb0fb-0c14-413e-9a3b-905064e49365/resource/de21385e-e20a-468b-b7ea-9bd9ac286570/download/grandplaza-bufeler.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 261. Zirai Ambalaj Atıklarının Toplanması

- CKAN package: [zirai-ambalaj-atiklarinin-toplanmasi](https://acikveri.bizizmir.com/api/3/action/package_show?id=9607dcdf-4d70-4ef3-801f-c0d9d78d06c7) — `9607dcdf-4d70-4ef3-801f-c0d9d78d06c7`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('9607dcdf-4d70-4ef3-801f-c0d9d78d06c7'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/tr/dataset/zirai-ambalaj-atiklarinin-toplanmasi

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `c48b323c-c863-4e66-9081-0d0d1e67c87c` | Zirai Ambalaj Atıklarının Toplanmasi | CSV | True | [URL](https://acikveri.bizizmir.com/dataset/9607dcdf-4d70-4ef3-801f-c0d9d78d06c7/resource/c48b323c-c863-4e66-9081-0d0d1e67c87c/download/izbb-zirai-ambalaj-atiklarinin-toplanmasi.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |

### 262. Zübeyde Hanım Huzurevi,Bakımevi ve Rehabilitasyon Merkezi İstatistikleri

- CKAN package: [zubeyde-hanim-huzurevi-istatistikleri](https://acikveri.bizizmir.com/api/3/action/package_show?id=7647f4d2-cf49-4897-98e7-3687ecd01768) — `7647f4d2-cf49-4897-98e7-3687ecd01768`; type dataset.
- Classification: **Supported through generic CKAN client**.
- SDK matches: No direct current resource match.
- Generic interfaces: ckan.get_package('7647f4d2-cf49-4897-98e7-3687ecd01768'); ckan.search_datastore(resource_id); ckan.dump_datastore(resource_id); ckan.query(resource_id); get_csv(url, delimiter=..., allowed_csv_hosts=...); stream_csv_rows(client, url, ...); fetch_raw(resource.url) then response.raise_for_status(); response.content (API URLs may require parameters).
- Live result: datastore: datastore_search success (1 sample records)
- Evidence: src/izmir_open_data/endpoints/ckan.py:40-53; src/izmir_open_data/core/client.py:381-469 (package metadata); endpoints/ckan.py:55-83; core/client.py:471-518 (active Datastore UUIDs); core/client.py:520-579 (CSV parser and allowlist); core/stream.py:179; core/client.py:243-330 (raw HTTP)
- Published external link: https://acikveri.bizizmir.com/dataset/zubeyde-hanim-huzurevi-istatistikleri

| Resource UUID | Resource | Format | Datastore | Published URL | Interface evidence |
|---|---|---|---|---|---|
| `4638caa9-d2e6-4150-a570-c73731f366bc` | Zübeyde Hanım Huzurevi İstatistikleri | CSV | True | [URL](https://openfiles.izmir.bel.tr/100157/docs/izbb-zubeydehanim-huzurevi-istatistikleri.csv) | CKAN datastore_search / dump; get_csv (host/delimiter dependent); fetch_raw (HTTP response bytes) |
| `55351cfa-d3fb-4b08-9174-fbc0999d43fc` | Zübeyde Hanım Huzurevi İstatistikleri | XLSX | True | [URL](https://openfiles.izmir.bel.tr/100157/docs/izbb-zubeydehanim-huzurevi-istatistikleri.xlsx) | CKAN datastore_search / dump; fetch_raw (HTTP response bytes) |
| `e33ceaf8-1647-4ac9-917c-b93b0d200829` | Zübeyde Hanım Huzurevi İstatistikleri | api | False | [URL](https://acikveriwapi.izmir.bel.tr/IzBel/HuzureviIstatistikleriniGetir) | fetch_raw (HTTP response bytes) |

