# Geliştirme Yol Haritası (Roadmap)

Bu belge, `izmir-open-data-py` projesinin tamamlanan ve planlanan teknik kilometre taşlarını listeler.

## v0.1.0: Temel İstemci ve Uç Noktalar (Tamamlandı)

- [x] `httpx` tabanlı asenkron çekirdek istemci motoru.
- [x] Pydantic V2 modelleri ile tip güvenliği ve otomatik veri doğrulama.
- [x] 30 belediye REST ve CBS uç noktası (ESHOT, İZBAN, Metro, İZSU, BİSİM, Eczaneler vb.).
- [x] FastMCP stdio sunucusu (`izmir-mcp`).
- [x] Temel `izmir-data get` CLI komutu.

## v0.2.0: CKAN, Güvenlik, Dayanıklılık ve Veri İşleme (Tamamlandı)

- [x] **Açık Veri CKAN Entegrasyonu:** `search_packages`, `get_package`, `list_packages`, `search_datastore`, `dump_datastore`.
- [x] **CKAN Query Builder:** Zincirleme filtreleme, sıralama, arama ve otomatik sayfalama (`fetch_all`).
- [x] **In-Memory TTL Önbellek:** Yapılandırılabilir `MemoryCache` ve FIFO tahliye desteği.
- [x] **Yeniden Deneme Katmanı (Retry):** Rastgele sapmalı (jitter) üstel geri çekilme middleware.
- [x] **GeoJSON Geometri Dönüştürücüsü:** Belediye koordinat formatlarını RFC 7946 GeoJSON FeatureCollection nesnelerine çeviren yardımcılar.
- [x] **Yeni Belediye Servisleri:** Akıllı tuvaletler (`tuvalet`), İtfaiye (`itfaiye`), Ulaşım Merkezi (`izum`), Turuncu Çember (`turuncucember`).
- [x] **Gelişmiş CLI:** `izmir-data search` ve `izmir-data datastore` komutları.
- [x] **Güvenlik Sertleştirmesi:** Path traversal ve SSRF koruması, CSV prototip/alan enjeksiyonu koruması, URL-encoding.

## v0.3.0: Veri Bilimi Entegrasyonları ve Gelişmiş İstemci (Tamamlandı)

- [x] **Polars & Pandas Desteği:** Tek satırda DataFrame dönüşümü (`to_dataframe()`, `to_polars()`).
- [x] **Asenkron Jeneratör Akışları:** Bellek dostu sayfalama (`stream()`, `stream_batches()`, `stream_records()`).
- [x] **Çevrimdışı Test Altyapısı:** Dahili test verileri (`get_fixture()`, `FIXTURES`) ve ağsız test istemcisi (`MockIzmirClient`).
- [x] **Parquet & GeoParquet Depolama:** Sıkıştırılmış yerel depolama (`to_parquet()`, `read_parquet()`) ve WKB geometrili GeoParquet v1.1.0 dışa aktarımı (`to_geoparquet()`).
- [x] **Otomatik Sürüm Yönetimi:** Google `release-please` iş akışı ve konfigürasyonu.

## v0.4.0: Çapraz SDK Eşitliği, İzleme, CLI/MCP ve Akış (Tamamlandı)

- [x] **Tipli Hata Hiyerarşisi ve `Retry-After`:** `IzmirDataError`, `APIError`, `TimeoutError`, `NetworkError`, `ValidationError`, `parse_retry_after`, `fetch_raw` ve istek bazlı `timeout`/`use_cache`.
- [x] **RFC-4180 CSV ve Ulaşım Düzeltmeleri:** `parse_csv_records`, `coerce_csv_cell`, `parse_numbers`/`string_columns`, ESHOT/Tramvay/Vapur/Otopark uç nokta düzeltmeleri.
- [x] **Genişletilmiş CLI:** `--format` (`table|json|csv|ndjson`), `--compact`, `--timeout`, `search` (`--fq`/`--organization`/`--tag`/`--sort`), `datastore` (`--filter`/`--fields`/`--sort`), `inspect`, `stats`, `health` ve `completion`.
- [x] **Üst Düzey MCP Araçları:** `search_datasets`, `inspect_dataset`, `query_datastore`, `find_nearby_stops`, `summarize_datastore` ve 64 KB yanıt sınırı.
- [x] **Çapraz SDK Kontratı ve Sağlık İzleme:** `specs/api-contract.v1.json`, `check_api_health`, `detect_schema_drift`, `stream_csv_rows`, `stream_datastore_ndjson`, `paginate_packages`, `paginate_datastore`.

## v0.5.0: Güvenlik Sertleştirmesi, Analitik Bağlayıcılar ve Görselleştirme (Devam Ediyor)

- [x] **Güvenlik Sertleştirmesi (PR 1):** Resmi CSV ana bilgisayar izin listesi (`allowed_csv_hosts`), özel/loopback/link-local IP ve DNS rebinding koruması, yönlendirme yeniden doğrulaması, köken bazlı `Authorization` başlığı, yinelenen path/segment doğrulaması ve CLI CSV formül enjeksiyonu koruması.
- [x] **MCP Güvenlik ve Ergonomi (PR 2):** `call_endpoint` ve `get_dataset` için 64 KB yanıt sınırı, `stdout` kirlenmesinin giderilmesi, katı parametre/tarih doğrulaması, güvenli `find_nearby_stops` sıralaması, eşzamanlı `inspect_dataset` ve sayfalama yardımcıları (`has_more`/`next_offset`).
- [x] **Model ve Şema Düzeltmeleri (PR 3):** `DefaultOnemliYer`/`OnemliYerWrapper` için `populate_by_name`, eksik büyük harf takma adları ve boş sayısal dize dönüşümü; `BisimIstasyon`/`BisimIstasyonResponse` kontrat uyumu; `HalFiyat`/`HalFiyatResponse` isteğe bağlı alan ve boş liste koruması; `IzbanDurakMesafesi` `ISTASYON_SIRASI`/`ISTAYON_SIRASI` takma ad düzeltmesi.
- [x] **Çekirdek Güvenilirlik (PR 4):** `is_retryable_error()` kırılgan dize eşleşmesinin kaldırılması ve `APIError.retryable` uyumu; `ParsingError`/`ValidationError` sarmalama ve CKAN yanıt korumaları; `default_timeout` yayılımı (`get_ckan_dump`, `get_csv`, `stream_csv_rows`, ESHOT kazıyıcı); `MemoryCache` monotonik saat, mutasyon izolasyonu, süresi dolmuş kayıt temizliği ve kanonik önbellek anahtarları; `eshot.get_baglanti_tipleri()` önbellek/yeniden deneme entegrasyonu.
- [x] **CKAN Otomatik Sayfalama Doğruluğu:** Eksik toplam değerleri ve kısa sayfalarda doğru sonlandırma, gerçek kayıt sayısına göre offset ilerletme, `max_records`/`max_items` üst sınırlarının korunması ve geçersiz query builder `batch_size` değerlerinin istek öncesinde reddedilmesi.
- [x] **CSV Akış Güvenilirliği:** Çok satırlı alıntılı CSV kayıtlarının parçalı veriden doğru ayrıştırılması, `max_rows` sınırının uygulanması, ayrıştırma ve ağ hatalarının tipli SDK hatalarına dönüştürülmesi, `Retry-After` bilgisinin korunması ve yanıt kapatma/iptal testleri.
- [ ] DuckDB ve SQLite yerel veritabanı doğrudan bağlayıcıları (in-memory analytics).
- [ ] FlatGeobuf ve PMTiles format dönüştürücüleri.
- [ ] Harita görselleştirme yardımcıları (Folium, PyDeck entegrasyonu).
