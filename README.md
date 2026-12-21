<p align="center">
  <a href="https://atacanymc.com.tr/izmir-open-data-py/">
    <img src="site/assets/banner.png" alt="ESHOT durakları, metro ve İZBAN hatlarından çizilmiş İzmir haritası üzerinde izmir-open-data-py adı" width="100%">
  </a>
</p>

<p align="center">
  İzmir Büyükşehir Belediyesi açık verisi için asenkron Python istemcisi, terminal aracı ve MCP sunucusu.
</p>

<p align="center">
  <a href="https://pypi.org/project/izmir-open-data-py/"><img src="https://img.shields.io/pypi/v/izmir-open-data-py?color=0b4a82" alt="PyPI"></a>
  <a href="https://github.com/AtaCanYmc/izmir-open-data-py/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/AtaCanYmc/izmir-open-data-py/ci.yml?branch=main&label=CI" alt="CI"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.11%2B-0b4a82" alt="Python 3.11+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/lisans-Apache--2.0-0b4a82" alt="Apache-2.0"></a>
</p>

<p align="center">
  <a href="https://atacanymc.com.tr/izmir-open-data-py/">Dokümantasyon</a> |
  <a href="docs/ENDPOINTS.md">Uç noktalar</a> |
  <a href="CHANGELOG.md">Değişiklikler</a> |
  <a href="README.en.md">English</a>
</p>

Otobüs durakları, nöbetçi eczaneler, metro istasyonları, toplanma alanları ve portaldaki 260'tan fazla veri seti tek pakette. API anahtarı gerekmez. Yukarıdaki harita da bu paketle çekilen ESHOT, metro ve İZBAN verisinden [çizildi](scripts/build_map.py).

## Hızlı başlangıç

```bash
pip install izmir-open-data-py
```

```python
import asyncio

from izmir_open_data import IzmirClient


async def main():
    async with IzmirClient() as client:
        duraklar = await client.eshot.get_yakin_durak_list(38.4192, 27.1287)
        for durak in duraklar[:3]:
            print(durak["adi"], round(durak["mesafe"]), "m")


asyncio.run(main())
```

### Terminalden

```bash
brew install AtaCanYmc/tap/izmir-data
```

```bash
izmir-data datastore d87de3c1-9bc0-4a8c-842a-90cd2a30d03a \
  --filter ILCE=KONAK --fields TESIS_ADI,ILCE,MAHALLE
```

```text
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━━━━┓
┃ TESIS_ADI                          ┃ ILCE  ┃ MAHALLE   ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━━━━┩
│ AKILLI WC-ALSANCAK LİMAN YANI      │ KONAK │ UMURBEY   │
├────────────────────────────────────┼───────┼───────────┤
│ AKILLI WC-HAVA KOMUTANLIĞI KARŞISI │ KONAK │ GÖZTEPE   │
├────────────────────────────────────┼───────┼───────────┤
│ AKILLI WC-KONAK VİYADÜK            │ KONAK │ YEŞİLTEPE │
└────────────────────────────────────┴───────┴───────────┘
```

Kurmadan denemek için: `uvx --from izmir-open-data-py izmir-data get nobetcieczaneler`

Katalogda arama, kaynağı inceleme ve kayıtları filtreleme:

![izmir-data ile "tuvalet" araması, akilli-tuvaletler veri setinin kaynak listesi ve Konak ilçesine filtrelenmiş Datastore kayıtları.](docs/demo/discover.gif)

<details>
<summary>Daha fazla terminal örneği</summary>

Bir kaynağın alanları ve ilçelere göre kayıt dağılımı:

![izmir-data stats komutunun akıllı tuvaletler kaynağı için toplam kayıt sayısını, alanları ve ilçe dağılımını göstermesi.](docs/demo/stats.gif)

NDJSON çıktısını `jq` ve Unix araçlarına aktarma:

![Nöbetçi eczanelerin bölgelere, plajların ilçelere göre sayıldığı izmir-data, jq, sort ve uniq boru hattı.](docs/demo/pipeline.gif)

Kayıtlar [VHS](https://github.com/charmbracelet/vhs) ile üretilir; `.tape` dosyaları [docs/demo](docs/demo) altındadır. Yeniden üretmek için depo kökünden `vhs docs/demo/discover.tape` çalıştırın.

</details>

### Yapay zeka aracınızdan

`izmir-mcp` sunucusunu Claude Desktop veya Cursor yapılandırmanıza ekleyin, ardından "Konak'ta bu gece hangi eczaneler nöbetçi?" diye sorun.

```json
{
  "mcpServers": {
    "izmir-open-data": {
      "command": "uvx",
      "args": ["--from", "izmir-open-data-py", "izmir-mcp"]
    }
  }
}
```

## Neler var?

| Alan | Modüller |
| --- | --- |
| Toplu ulaşım | `eshot`, `metro`, `tramvay`, `izban`, `vapur`, `tren` |
| Trafik ve araç | `izum`, `trafik`, `otopark`, `taksi`, `bisim`, `izmirimkart`, `iztek` |
| Sağlık ve güvenlik | `eczaneler`, `saglik`, `afetler`, `itfaiye` |
| Su, çevre ve hijyen | `izsu`, `iklim`, `tuvalet`, `turuncucember` |
| Kültür ve eğitim | `etkinlikler`, `kutuphane`, `tarihi`, `egitim` |
| Spor ve sosyal yaşam | `spor`, `plaj`, `sosyal`, `pazarlar` |
| Kamu ve coğrafya | `kamu`, `hizmet`, `muhtarliklar`, `cografi`, `wizmirnet` |
| Veri portalı | `ckan` |

Bütün metotlar [uç nokta kataloğunda](docs/ENDPOINTS.md).

İstemciyle birlikte gelenler:

- **Dayanıklılık:** [önbellek](docs/CLIENT.md#önbellek), `Retry-After` destekli [yeniden deneme](docs/CLIENT.md#yeniden-deneme) ve [tipli hatalar](docs/CLIENT.md#hatalar-ve-istek-seçenekleri)
- **Sorgulama:** CKAN için zincirlenebilir [sorgu oluşturucu](docs/CLIENT.md#ckan-sorguları) ve bellek dostu [kayıt akışı](docs/CLIENT.md#kayıt-akışı)
- **Dışa aktarma:** [Pandas, Polars](docs/CLIENT.md#pandas-ve-polars), [Parquet, GeoParquet](docs/CLIENT.md#parquet-ve-geoparquet) ve [GeoJSON](docs/CLIENT.md#geojson)
- **Test:** ağa çıkmayan [`MockIzmirClient`](docs/CLIENT.md#çevrimdışı-test)

Pandas, Polars ve Parquet için `pip install "izmir-open-data-py[data]"` kullanın.

## Bilmeniz gerekenler

- Metotların çoğu servisin JSON yanıtını olduğu gibi (`dict` veya `list`) döndürür. Ayrıntı: [Dönen veri](docs/CLIENT.md#dönen-veri).
- Servisleri belediye işletir; zaman zaman kesilebilir veya değişebilirler. Anlık durum için `izmir-data health` çalıştırın.
- Bu bağımsız bir topluluk projesidir, İzmir Büyükşehir Belediyesi ile resmi bağlantısı yoktur. Veriler belediyenin açık veri lisansına tabidir.

## Dokümantasyon

| | |
| --- | --- |
| [Python istemcisi](docs/CLIENT.md) | Kullanım, önbellek, sorgular, dışa aktarma, hatalar |
| [Terminal aracı](docs/CLI.md) | `izmir-data` komutları ve seçenekleri |
| [MCP sunucusu](docs/MCP.md) | Kurulum, araçlar ve sınırlar |
| [Uç nokta kataloğu](docs/ENDPOINTS.md) | Bütün modüller ve metotlar |
| [Örnekler](docs/EXAMPLES.md) | Çalıştırılabilir betikler |
| [Servis şartnameleri](docs/specs/README.md) | Belediyenin web servis belgelerinin dökümü |
| [Mühendislik kavramları (EN)](docs/concepts/README.md) | Mimari, ağ güvenliği (SSRF/DNS), giriş/çıkış güvenliği |

<details>
<summary>Sistem mimarisi</summary>

![Python uygulamalarını, veri bilimi araçlarını, izmir-data CLI'ı ve MCP ajanlarını çekirdek istemci ile belediye veri servislerine bağlayan mimari şeması.](docs/diagrams/architecture-tr.svg)

</details>

## Katkı

```bash
git clone https://github.com/AtaCanYmc/izmir-open-data-py.git
cd izmir-open-data-py
uv sync --extra dev
uv run pytest
```

Yeni bir uç nokta, hata düzeltmesi veya belge iyileştirmesi göndermeden önce [katkı rehberine](CONTRIBUTING.md) bakın. Planlananlar [yol haritasında](ROADMAP.md), güvenlik bildirimleri için [güvenlik politikası](SECURITY.md).

## Lisans

[Apache 2.0](LICENSE). Telif hakkı (c) 2026 Ata Can Yaymacı.
