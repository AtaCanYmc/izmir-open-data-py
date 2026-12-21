# Python istemcisi: IzmirClient

`IzmirClient`, belediyenin REST, CSV ve CKAN servislerini tek bir asenkron arayüzde toplar. `IzmirAPI` aynı sınıfın takma adıdır. HTTP katmanı `httpx` kullanır. İç mimari, güvenlik mekanizmaları ve tasarım kararları için [Engineering Concepts](concepts/README.md) ([Client Architecture & Async Lifecycle](concepts/01-architecture-and-lifecycle.md)) bölümüne bakın.

## Temel kullanım

İstemciyi `async with` ile açın; bağlantılar blok bitince kapanır.

```python
import asyncio

from izmir_open_data import IzmirClient


async def main():
    async with IzmirClient() as client:
        eczaneler = await client.eczaneler.get_nobetci_list()
        for eczane in eczaneler[:3]:
            print(eczane["Adi"], eczane["Bolge"], eczane["Telefon"])

        duraklar = await client.eshot.get_yakin_durak_list(38.4192, 27.1287)
        print(duraklar[0]["adi"], round(duraklar[0]["mesafe"]), "m")


asyncio.run(main())
```

`async with` kullanmıyorsanız işiniz bittiğinde `await client.close()` çağırın.

Bu sayfadaki diğer örnekler, yer kazanmak için bir `async` fonksiyonun içinde olduğunuzu ve `client` nesnesinin açık olduğunu varsayar.

## Dönen veri

Metotların çoğu servisin JSON yanıtını olduğu gibi, yani `dict` veya `list[dict]` olarak döndürür. Alan adları belediyenin kullandığı adlardır (`Adi`, `ILCE`, `HAT_NO`). Metot imzasındaki Pydantic modeli bu durumda alanları gösteren bir referanstır.

`client.metro`, `client.otopark.get_list()`, `client.iztek`, `client.pazarlar` hal fiyat metotları, `client.tramvay.get_sefer_list()` ve `client.eshot.scrap_eshot_sirali_durak_listesi()` doğrulanmış Pydantic nesneleri döndürür; alanlara nokta ile erişilir (`istasyon.Adi`). `kamu`, `kutuphane`, `muhtarliklar`, `pazarlar` (`get_list`), `plaj`, `saglik`, `sosyal`, `spor` ve `taksi` modüllerindeki CBS metotları da kayıtları `kayitlar` altında toplayan bir Pydantic nesnesi döndürür:

```python
plajlar = await client.plaj.get_plajlar_list()
print(plajlar.kayitlar[0].adi, plajlar.kayitlar[0].yol)
```

Herhangi bir yanıtı kendiniz doğrulamak için `response_model` verin:

```python
from izmir_open_data.endpoints.eczaneler import Eczane

eczaneler = await client.get("ibb/nobetcieczaneler", response_model=list[Eczane])
print(eczaneler[0].Adi)
```

Yeni Açık Veri API’si `open_data_base_url` ile yapılandırılır (varsayılan `https://acikveriwapi.izmir.bel.tr/`). `get_open_data(path, params=..., response_model=...)` bu API’ye erişirken mevcut önbellek, yeniden deneme ve istemci güvenlik davranışlarını kullanır. İZSU ve ESHOT'un yeni tipli metotları bu adresi kullanır.

```python
seferler = await client.eshot.get_hat_hareket_saatleri(5, 1)
sayfa = await client.izsu.get_tarife_listesi(limit=100)
otoparklar = await client.otopark.get_list(timeout=120)
```

ESHOT hat seferlerinin `Data`, İZSU tesis raporlarının `data` ve sayfalı İZSU sorgularının `value` alanında doğrulanmış kayıtlar bulunur. Örneğin `to_dataframe(sayfa.value)`.

Ham CBS yanıtları kayıtları `onemliyer` anahtarı altında döndürür. `to_geojson()`, `to_dataframe()` ve `to_polars()` hem bu sarmalayıcıyı hem de Pydantic nesnelerini kendileri açar.

Katman yolları [CBS şartnamesinde](specs/CBS.md) listelenir. Model takma adları, isteğe bağlı doğrulama ve şema dayanıklılığı için bkz. [Schemas & validation](concepts/05-schemas-and-validation.md).

## Önbellek

Aynı isteğin tekrar ağa çıkmasını önler. Kayıtlar TTL dolunca düşer; kapasite aşılırsa en eski kayıt çıkarılır. Önbellek, yeniden deneme ve akış mimarisi için bkz. [Resilience & streaming](concepts/04-resilience-and-streaming.md).

```python
from izmir_open_data import IzmirClient, MemoryCache

# 5 dakika varsayılan TTL ile önbelleği aktifleştirme
client = IzmirClient(cache=True)

# Özel TTL (milisaniye) ve azami kayıt adedi ile:
custom_client = IzmirClient(cache=MemoryCache(default_ttl_ms=60_000, max_items=200))

# İlk istek ağdan çekilir, ikincisi önbellekten anında döner
data1 = await client.eczaneler.get_nobetci_list()
data2 = await client.eczaneler.get_nobetci_list()

# Önbelleği temizleme
await client.clear_cache()
```

## Yeniden deneme

Geçici sunucu (5xx, 429) ve ağ hatalarında üstel geri çekilme ve rastgele sapma (jitter):

```python
from izmir_open_data import IzmirClient, RetryConfig

client = IzmirClient(
    retry=RetryConfig(
        retries=3,  # Azami 3 deneme
        base_delay_ms=300,  # Başlangıç beklemesi
        max_delay_ms=3000,  # Tavan bekleme
        jitter=True,  # Yük yığılmasını önleyen sapma
    )
)
```

## CKAN sorguları

CKAN Datastore kaynakları üzerinde zincirleme filtreleme, metin araması, sıralama ve sayfalama:

```python
query = (
    client.ckan.query("d87de3c1-9bc0-4a8c-842a-90cd2a30d03a")
    .where("ILCE", "KONAK")
    .search("Alsancak")
    .sort("MAHALLE", "asc")
    .page(1, 20)
)

# İlk sayfayı çekme
result = await query.execute()
print(result["records"])

# Otomatik sayfalama ile tüm kayıtları çekme
all_records = await query.fetch_all(batch_size=100, max_records=500)
```

## GeoJSON

Belediyenin farklı koordinat formatlarını (CBS `BOYLAM`/`ENLEM`, Yazılım Şube `LokasyonX`/`LokasyonY`) standart RFC 7946 GeoJSON formatına dönüştürür. Koordinat eksenleri, WKB ve GeoParquet ayrıntıları için bkz. [Geospatial & columnar](concepts/06-geospatial-and-columnar.md).

```python
from izmir_open_data import to_geojson, extract_coordinates

# Tekil nokta koordinatını (boylam, enlem) olarak ayıklama
coords = extract_coordinates({"LokasyonX": "38.4192", "LokasyonY": "27.1287"})
# (27.1287, 38.4192)

# Belediye mekan verilerini FeatureCollection formatına dönüştürme
parklar = await client.cografi.get_meydanlar_list()
geojson_data = to_geojson(parklar)

print(geojson_data["type"])  # "FeatureCollection"
print(geojson_data["features"][0]["geometry"]["coordinates"])
```

## Pandas ve Polars

Bu dönüştürücüler ek paket ister: `pip install "izmir-open-data-py[data]"`.

```python
from izmir_open_data import to_dataframe, to_polars

# Herhangi bir API yanıtını Pandas veya Polars tablosuna çevirme
eczane_listesi = await client.eczaneler.get_list()
df = to_dataframe(eczane_listesi)
pldf = to_polars(eczane_listesi)

# CKAN Query Builder üzerinden doğrudan:
df = await client.ckan.query("res-uuid").where("ILCE", "KONAK").to_dataframe()
pldf = await client.ckan.query("res-uuid").where("ILCE", "KONAK").to_polars()
```

## Kayıt akışı

Büyük kaynakları tamamını belleğe almadan işler:

```python
# Kayıt bazlı akış (item by item)
async for record in client.ckan.query("res-uuid").stream(batch_size=200):
    print(record["_id"], record.get("TESIS_ADI"))

# Paket bazlı akış (batch by batch)
async for batch in client.ckan.query("res-uuid").stream_batches(batch_size=500):
    print(f"Alınan paket boyutu: {len(batch)}")
```

## Parquet ve GeoParquet

`[data]` eklentisi gerekir. Verileri sıkıştırılmış sütun tabanlı Parquet veya WKB geometrili GeoParquet v1.1.0 formatında saklama:

```python
from izmir_open_data import to_parquet, read_parquet, to_geoparquet

# Parquet olarak kaydetme ve okuma
await client.ckan.query("res-uuid").to_parquet("veriler.parquet")
records = read_parquet("veriler.parquet")

# CBS verilerini standart GeoParquet olarak dışa aktarma (QGIS / DuckDB uyumlu)
parklar = await client.cografi.get_meydanlar_list()
to_geoparquet(parklar, "meydanlar.geoparquet")
```

## Çevrimdışı test

Ağ erişimi gerektirmeden birim testleri koşturmak veya air-gapped ortamlarda çalışmak için `MockIzmirClient` veya `respx` kullanın (`IzmirClient`, SSRF koruması gereği gerçek `localhost`/özel IP TCP bağlantılarını engeller; `MockIzmirClient` ve `respx` üretim varsayılanlarını zayıflatmadan çevrimdışı test sağlar). Çapraz SDK kontratı ve test stratejisi için bkz. [Testing & contracts](concepts/08-testing-and-contracts.md):

```python
from izmir_open_data import MockIzmirClient, get_fixture

# Hazır fikstür verisine erişim
eczaneler = get_fixture("eczaneler")

# Mock istemci ile ağ isteği atmadan geliştirme yapma
client = MockIzmirClient()
nobetci = await client.eczaneler.get_list()
assert len(nobetci) > 0
```

## Hatalar ve istek seçenekleri

İstemci tüm HTTP, zaman aşımı ve ağ hatalarını yapılandırılmış sınıflara dönüştürür (`IzmirDataError`, `APIError`, `TimeoutError`, `NetworkError`, `ValidationError`, `ParsingError`). `APIError` üzerinde `status`, `is_client_error`, `is_server_error`, `retry_after_ms`, `retryable`, `code` ve `url` alanları bulunur.

```python
from izmir_open_data import (
    APIError,
    IzmirClient,
    NetworkError,
    RetryConfig,
    TimeoutError,
    parse_retry_after,
)

async with IzmirClient(
    retry=RetryConfig(retries=3, max_retry_after_ms=60_000),
    cache=True,
) as client:
    try:
        # İstek bazlı zaman aşımı ve önbellek atlama (use_cache=False)
        data = await client.get("ibb/nobetcieczaneler", timeout=5.0, use_cache=False)
    except TimeoutError as exc:
        print(exc.code, exc.timeout_ms)
    except APIError as exc:
        print(exc.status, exc.retry_after_ms, exc.retryable)
    except NetworkError as exc:
        print(exc.code, exc.url)
```

## CSV, tarih ve koordinat yardımcıları

`get_csv()`, UTF-8 BOM, tırnak içi ayırıcılar ve tehlikeli alan adı filtresiyle RFC-4180 uyumlu ayrıştırma yapar. Varsayılan olarak yalnızca resmi belediye alan adlarına (`DEFAULT_ALLOWED_CSV_HOSTS`) izin verir; farklı bir kaynak için `IzmirClient(allowed_csv_hosts={...})` veya `get_csv(..., allowed_csv_hosts={...})` verilebilir. `parse_numbers=False` veya `string_columns=[...]` ile belirli sütunlar metin olarak korunabilir.

```python
from izmir_open_data import (
    format_date,
    normalize_coordinate,
    normalize_date,
    parse_csv_records,
)

rows = parse_csv_records(
    raw_csv, delimiter=";", string_columns=["DURAKTAN_GECEN_HATLAR"]
)
iso_day = normalize_date("05.03.2026")  # "2026-03-05"
lat = normalize_coordinate("38,4192")  # 38.4192
```

## CSV ve NDJSON akışı

Büyük CSV dosyalarını satır satır okumak veya CKAN Datastore kayıtlarını NDJSON olarak aktarmak için:

```python
from izmir_open_data import (
    paginate_datastore,
    paginate_packages,
    stream_csv_rows,
    stream_datastore_ndjson,
)

async for row in stream_csv_rows(
    client,
    "https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hatlari.csv",
    max_rows=100,
):
    print(row["HAT_NO"])

async for line in stream_datastore_ndjson(client, "res-uuid", page_size=200):
    print(line)
```

## Servis sağlığı

Belediye servislerinin erişilebilirliğini, gecikmesini ve beklenen alanlardaki şema kaymasını denetlemek için `check_api_health`, `check_endpoint_health` ve `detect_schema_drift` kullanılabilir. Ortak kontrat `specs/api-contract.v1.json` dosyasında yer alır.

```python
from izmir_open_data import DEFAULT_HEALTH_PROBES, check_api_health

report = await check_api_health(client, probes=DEFAULT_HEALTH_PROBES, timeout=10.0)
print(report.overall_status, report.healthy, report.degraded, report.unhealthy)
```

## Servis modülleri

- **Ulaşım:** `client.eshot`, `client.izban`, `client.metro`, `client.tramvay`, `client.vapur`, `client.taksi`, `client.izum`
- **Gündelik yaşam:** `client.bisim`, `client.otopark`, `client.trafik`, `client.izmirimkart`, `client.wizmirnet`
- **Kent, sağlık ve hijyen:** `client.eczaneler`, `client.saglik`, `client.afetler`, `client.iklim`, `client.izsu`, `client.tuvalet`, `client.turuncucember`, `client.itfaiye`
- **Sosyal ve kültürel:** `client.etkinlikler`, `client.kutuphane`, `client.spor`, `client.tarihi`, `client.plaj`, `client.sosyal`
- **Şehir rehberi ve kamu:** `client.kamu`, `client.hizmet`, `client.pazarlar`, `client.egitim`, `client.muhtarliklar`, `client.cografi`, `client.iztek`, `client.tren`
- **CKAN açık veri portalı:** `client.ckan`

Her modülün metotları [uç nokta kataloğunda](ENDPOINTS.md) listelenir.
