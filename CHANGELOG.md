# Değişiklik Günlüğü (Changelog)

Bu projedeki tüm önemli değişiklikler bu belgede kayıt altına alınır. Format [Keep a Changelog](https://keepachangelog.com/tr/1.0.0/) standardına uygundur.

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
