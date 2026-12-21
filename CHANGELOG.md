# Değişiklik Günlüğü (Changelog)

Bu projedeki tüm önemli değişiklikler bu belgede kayıt altına alınır. Format [Keep a Changelog](https://keepachangelog.com/tr/1.0.0/) standardına uygundur.

## [0.5.1](https://github.com/AtaCanYmc/izmir-open-data-py/compare/v0.5.0...v0.5.1) (2026-12-21)


### Documentation

* **readme:** add VHS recordings of izmir-data CLI examples ([#33](https://github.com/AtaCanYmc/izmir-open-data-py/issues/33)) ([f521912](https://github.com/AtaCanYmc/izmir-open-data-py/commit/f521912fbc778e3d86dd7489b03eb0d0e481c039))

## [0.5.0](https://github.com/AtaCanYmc/izmir-open-data-py/compare/v0.4.1...v0.5.0) (2026-12-21)


### Features

* **api:** add new endpoints for open data and enhance existing methods with timeout support ([#31](https://github.com/AtaCanYmc/izmir-open-data-py/issues/31)) ([92c26a9](https://github.com/AtaCanYmc/izmir-open-data-py/commit/92c26a93e7afd759d6bda8916bcd216d47969c9e))


### Bug Fixes

* **cbs:** map uppercase service keys and support typed GeoJSON input ([#21](https://github.com/AtaCanYmc/izmir-open-data-py/issues/21)) ([20829fa](https://github.com/AtaCanYmc/izmir-open-data-py/commit/20829faf4e8581d7ac62dede62ff7c3b45dcee71))
* **ckan:** enforce automatic pagination bounds and termination ([#29](https://github.com/AtaCanYmc/izmir-open-data-py/issues/29)) ([d2a073d](https://github.com/AtaCanYmc/izmir-open-data-py/commit/d2a073d8d53e9b297976b32374bd0eae9f3f75ec))
* **core:** harden retry classification, caching, error wrapping, and timeout propagation ([#27](https://github.com/AtaCanYmc/izmir-open-data-py/issues/27)) ([ce7c2e3](https://github.com/AtaCanYmc/izmir-open-data-py/commit/ce7c2e32bff413f1c5bc233dd41c41d6e5c66548))
* **core:** preserve configured retry status codes ([#28](https://github.com/AtaCanYmc/izmir-open-data-py/issues/28)) ([2bca37b](https://github.com/AtaCanYmc/izmir-open-data-py/commit/2bca37bca13d04dda56647646167568889c9432a))
* **core:** preserve logical CSV records during streaming ([#30](https://github.com/AtaCanYmc/izmir-open-data-py/issues/30)) ([7c2b246](https://github.com/AtaCanYmc/izmir-open-data-py/commit/7c2b2465ede8159d128f519d9079b8f76f584f8c))
* **mcp:** enforce response limits, safe serialization, strict validation, and stdio hygiene ([#23](https://github.com/AtaCanYmc/izmir-open-data-py/issues/23)) ([487dd02](https://github.com/AtaCanYmc/izmir-open-data-py/commit/487dd02a090771b168b19c54b33109acd4756682))
* **models:** harden CBS, BISIM, pazarlar, and IZBAN schemas ([#24](https://github.com/AtaCanYmc/izmir-open-data-py/issues/24)) ([05cfb2c](https://github.com/AtaCanYmc/izmir-open-data-py/commit/05cfb2c31c12321e6f55000e6cda83f2deab7333))
* **security:** harden SSRF, redirect auth, path validation, and CSV export ([#22](https://github.com/AtaCanYmc/izmir-open-data-py/issues/22)) ([8cb1513](https://github.com/AtaCanYmc/izmir-open-data-py/commit/8cb151307b2cc10201fc2f7797769a7bfb790a56))


### Documentation

* **concepts:** add Phase 1 engineering concepts and site integration ([#25](https://github.com/AtaCanYmc/izmir-open-data-py/issues/25)) ([7668c2a](https://github.com/AtaCanYmc/izmir-open-data-py/commit/7668c2a86140ccdab97cbd4162bdbb4601af7b6e))
* **concepts:** add Phase 3 MCP architecture and testing/contracts guides ([#26](https://github.com/AtaCanYmc/izmir-open-data-py/issues/26)) ([156e2c1](https://github.com/AtaCanYmc/izmir-open-data-py/commit/156e2c1032f395dc63aeb6f35da7f12e6185de6e))
* redesign the site and correct README and guides ([#19](https://github.com/AtaCanYmc/izmir-open-data-py/issues/19)) ([0ad4a43](https://github.com/AtaCanYmc/izmir-open-data-py/commit/0ad4a43923866173804c59a925014e6247f89fbc))

## [0.4.1](https://github.com/AtaCanYmc/izmir-open-data-py/compare/v0.4.0...v0.4.1) (2026-12-20)


### Bug Fixes

* **ci:** call publish.yml from release-please for PyPI trusted publishing ([3adc102](https://github.com/AtaCanYmc/izmir-open-data-py/commit/3adc1025bb841b6c251a1fdec32b0f82e9d65847))


### Documentation

* replace Mermaid architecture diagrams with branded SVG diagrams ([29a55ef](https://github.com/AtaCanYmc/izmir-open-data-py/commit/29a55ef37c239161ca339879b3e00cf71af6f982))

## [0.4.0](https://github.com/AtaCanYmc/izmir-open-data-py/compare/v0.3.1...v0.4.0) (2026-12-20)


### Features

* **cli,mcp:** add inspect/stats/completion CLI commands, output formats, and high-level MCP tools ([#14](https://github.com/AtaCanYmc/izmir-open-data-py/issues/14)) ([c298cb6](https://github.com/AtaCanYmc/izmir-open-data-py/commit/c298cb632f8aac7f7d6290e949ec8cc8747e8f6e))
* **client:** add typed errors, Retry-After, per-request timeout/cache, and date/coord normalization ([#12](https://github.com/AtaCanYmc/izmir-open-data-py/issues/12)) ([df5f5f0](https://github.com/AtaCanYmc/izmir-open-data-py/commit/df5f5f02359d0ca8ddca3eb2d547349fead5827e))
* **endpoints:** enhance CSV parsing and fix ESHOT, Tramvay, and Vapur endpoints ([#17](https://github.com/AtaCanYmc/izmir-open-data-py/issues/17)) ([2d6cfc5](https://github.com/AtaCanYmc/izmir-open-data-py/commit/2d6cfc5b52735ded55eebd76ca06dc1e077edce2))
* **monitoring,stream:** add cross-SDK API contract, health checks, and CSV/NDJSON streaming ([#15](https://github.com/AtaCanYmc/izmir-open-data-py/issues/15)) ([168b8bd](https://github.com/AtaCanYmc/izmir-open-data-py/commit/168b8bd190d2dab90be1072488688ac7a2fdb515))


### Documentation

* update READMEs, CLI/MCP/Client guides, roadmap, and site for P0-P2 features ([6eb92c9](https://github.com/AtaCanYmc/izmir-open-data-py/commit/6eb92c9d4ea8f9129fb4076a20c8309a128024fb))

## [0.3.1](https://github.com/AtaCanYmc/izmir-open-data-py/compare/v0.3.0...v0.3.1) (2026-11-20)


### Bug Fixes

* **core:** export stream_records and stream alias in core init ([4aa54db](https://github.com/AtaCanYmc/izmir-open-data-py/commit/4aa54dbf7c1bf12e73a938880b37c161f45e4410))

## [0.3.0] - 2026-11-20

### Eklendi
- Pandas ve Polars DataFrame dışa aktarım desteği (`to_dataframe()`, `to_polars()`).
- CKANQueryBuilder için doğrudan `.to_dataframe()` ve `.to_polars()` metodları.
- Asenkron jeneratör akışları (`stream()`, `stream_batches()`, `stream_records()`) ile bellek tasarruflu büyük veri işleme.
- Parquet ve GeoParquet v1.1.0 depolama araçları (`to_parquet()`, `read_parquet()`, `to_geoparquet()`).
- Çevrimdışı test fikstürleri (`get_fixture()`, `FIXTURES`) ve ağsız test istemcisi (`MockIzmirClient`).
- Google `release-please` yapılandırması ve GitHub Actions yayınlama iş akışı.

## [0.2.0] - 2026-11-20

### Eklendi
- Açık veri CKAN entegrasyonu (`search_packages`, `get_package`, `list_packages`, `search_datastore`, `dump_datastore`).
- Akıcı CKAN sorgu oluşturucusu (`CKANQueryBuilder`) ve otomatik sayfalama (`fetch_all`).
- In-Memory TTL önbellek sağlayıcısı (`MemoryCache`).
- Jitter destekli üstel geri çekilme yeniden deneme middleware (`execute_with_retry`).
- Koordinat ayıklama ve standart RFC 7946 GeoJSON dönüştürücüleri (`extract_coordinates`, `to_geojson_feature`, `to_geojson`).
- 4 yeni belediye ad alanı: `itfaiye`, `izum`, `turuncucember`, `tuvalet`.
- Terminal CLI arayüzüne `search` ve `datastore` komutları.
- Path traversal, SSRF ve CSV başlık enjeksiyonu güvenlik korumaları.
- Kapsamlı birim test paketi ve `respx` mock entegrasyonu.

### Güncellendi
- `README.md`, `docs/CLIENT.md` ve `docs/ENDPOINTS.md` yeni modül ve özelliklerle genişletildi.
- `IzmirAPI = IzmirClient` takma adı eklendi.
- `pyproject.toml` sürümü `0.2.0` olarak güncellendi ve pytest yapılandırması tamamlandı.

## [0.1.0] - 2026-11-20

### Eklendi
- İlk sürüm: `httpx` ve `pydantic` tabanlı asenkron istemci.
- 30 temel belediye servis modülü (ESHOT, İZBAN, Metro, Vapur, BİSİM, İZSU, Otopark vb.).
- FastMCP stdio sunucusu (`izmir-mcp`).
- Temel `izmir-data get` CLI komutu.
