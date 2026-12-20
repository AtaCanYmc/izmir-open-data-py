# Örnekler

`examples/` dizinindeki betikler canlı servislere bağlanır, API anahtarı istemez.

```bash
git clone https://github.com/AtaCanYmc/izmir-open-data-py.git
cd izmir-open-data-py
uv sync
```

| Dosya | Ne gösterir? | Çalıştırma |
| --- | --- | --- |
| [`ckan_example.py`](../examples/ckan_example.py) | Katalog araması, akıllı tuvaletler, itfaiye ve ana arter hızları | `uv run python examples/ckan_example.py` |
| [`scraper_example.py`](../examples/scraper_example.py) | Eczane listesini çekip ham yanıtı inceleme | `uv run python examples/scraper_example.py` |
| [`cli_example.sh`](../examples/cli_example.sh) | `izmir-data` komutlarının art arda kullanımı | `uv run bash examples/cli_example.sh` |
| [`mcp_example.py`](../examples/mcp_example.py) | MCP sunucusuna özel araç ekleme | `uv run python examples/mcp_example.py` |

`mcp_example.py` bir sunucu başlatır ve MCP istemcisinin bağlanmasını bekler; terminalde durması normaldir.

## İlçelere göre meydan sayısı

```python
import asyncio

from izmir_open_data import IzmirClient, to_dataframe


async def main():
    async with IzmirClient() as client:
        meydanlar = await client.cografi.get_meydanlar_list()
        print(to_dataframe(meydanlar)["ILCE"].value_counts())


asyncio.run(main())
```

`to_dataframe` için `[data]` eklentisi gerekir: `pip install "izmir-open-data-py[data]"`.

## ESHOT duraklarından İzmir haritası

Proje sitesindeki harita, [`scripts/build_map.py`](../scripts/build_map.py) ile doğrudan ESHOT, Metro ve İZBAN verisinden çizilir.
