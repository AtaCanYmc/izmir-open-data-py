<p align="center">
  <a href="https://atacanymc.com.tr/izmir-open-data-py/">
    <img src="site/assets/banner.png" alt="The name izmir-open-data-py over a map of İzmir drawn from bus stops, metro and İZBAN rail lines" width="100%">
  </a>
</p>

<p align="center">
  Async Python client, terminal tool and MCP server for the open data of İzmir, Türkiye.
</p>

<p align="center">
  <a href="https://pypi.org/project/izmir-open-data-py/"><img src="https://img.shields.io/pypi/v/izmir-open-data-py?color=0b4a82" alt="PyPI"></a>
  <a href="https://github.com/AtaCanYmc/izmir-open-data-py/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/AtaCanYmc/izmir-open-data-py/ci.yml?branch=main&label=CI" alt="CI"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.11%2B-0b4a82" alt="Python 3.11+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-0b4a82" alt="Apache-2.0"></a>
</p>

<p align="center">
  <a href="https://atacanymc.com.tr/izmir-open-data-py/">Documentation (Turkish)</a> |
  <a href="docs/ENDPOINTS.md">Endpoints</a> |
  <a href="CHANGELOG.md">Changelog</a> |
  <a href="README.md">Türkçe</a>
</p>

Bus stops, on-duty pharmacies, metro stations, disaster assembly areas and more than 260 datasets from the municipal portal, in one package. No API key needed. The map above was [drawn](scripts/build_map.py) from the bus, metro and commuter rail data this package returns.

## Quick start

```bash
pip install izmir-open-data-py
```

```python
import asyncio

from izmir_open_data import IzmirClient


async def main():
    async with IzmirClient() as client:
        stops = await client.eshot.get_yakin_durak_list(38.4192, 27.1287)
        for stop in stops[:3]:
            print(stop["adi"], round(stop["mesafe"]), "m")


asyncio.run(main())
```

### From the terminal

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

To try it without installing: `uvx --from izmir-open-data-py izmir-data get nobetcieczaneler`

Search the catalogue, inspect a dataset's resources and filter its records:

![izmir-data searching for "tuvalet", listing the akilli-tuvaletler dataset's resources and showing Datastore records filtered to the Konak district.](docs/demo/discover.gif)

<details>
<summary>More terminal examples</summary>

A resource's fields and its record distribution by district:

![izmir-data stats showing the total record count, fields and district distribution of the smart toilets resource.](docs/demo/stats.gif)

Piping NDJSON output into `jq` and Unix tools:

![An izmir-data, jq, sort and uniq pipeline counting on-duty pharmacies by region and beaches by district.](docs/demo/pipeline.gif)

The recordings are made with [VHS](https://github.com/charmbracelet/vhs); the `.tape` files live in [docs/demo](docs/demo). To regenerate one, run `vhs docs/demo/discover.tape` from the repository root.

</details>

### From your AI assistant

Add the `izmir-mcp` server to your Claude Desktop or Cursor configuration, then ask "Which pharmacies in Konak are on duty tonight?"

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

## What's inside

Module and field names follow the municipality's Turkish naming.

| Area | Modules |
| --- | --- |
| Public transport | `eshot` (bus), `metro`, `tramvay` (tram), `izban` (commuter rail), `vapur` (ferry), `tren` (stations and terminals) |
| Traffic and vehicles | `izum` (traffic centre), `trafik`, `otopark` (parking), `taksi`, `bisim` (bike share), `izmirimkart` and `iztek` (transit card) |
| Health and safety | `eczaneler` (pharmacies), `saglik` (health), `afetler` (disasters), `itfaiye` (fire service) |
| Water and environment | `izsu` (water utility), `iklim` (air quality), `tuvalet` (public toilets), `turuncucember` (certified venues) |
| Culture and education | `etkinlikler` (events), `kutuphane` (libraries), `tarihi` (heritage), `egitim` (schools) |
| Sport and social life | `spor`, `plaj` (beaches), `sosyal` (social services), `pazarlar` (markets) |
| Civic and geographic | `kamu` (public offices), `hizmet` (service points), `muhtarliklar` (neighbourhood offices), `cografi` (geography), `wizmirnet` (Wi-Fi) |
| Data portal | `ckan` |

Every method is listed in the [endpoint catalogue](docs/ENDPOINTS.md).

The client also ships with:

- **Resilience:** [caching](docs/CLIENT.md#önbellek), [retries](docs/CLIENT.md#yeniden-deneme) that honour `Retry-After`, and [typed errors](docs/CLIENT.md#hatalar-ve-istek-seçenekleri)
- **Querying:** a chainable CKAN [query builder](docs/CLIENT.md#ckan-sorguları) and memory-friendly [record streaming](docs/CLIENT.md#kayıt-akışı)
- **Export:** [Pandas, Polars](docs/CLIENT.md#pandas-ve-polars), [Parquet, GeoParquet](docs/CLIENT.md#parquet-ve-geoparquet) and [GeoJSON](docs/CLIENT.md#geojson)
- **Testing:** a network-free [`MockIzmirClient`](docs/CLIENT.md#çevrimdışı-test)

Pandas, Polars and Parquet need `pip install "izmir-open-data-py[data]"`.

## Good to know

- Most methods return the service's JSON response unchanged (`dict` or `list`); `metro` and some CBS modules such as `plaj` return Pydantic models. Details: [Returned data](docs/CLIENT.md#dönen-veri).
- The municipality operates the services, so they can go down or change. Run `izmir-data health` for their current state.
- This is an independent community project with no official ties to the İzmir Metropolitan Municipality. The data is covered by the municipality's open data license.

## Documentation

The guides are in Turkish; code samples and signatures read the same in any language.

| | |
| --- | --- |
| [Python client](docs/CLIENT.md) | Usage, caching, queries, export, errors |
| [Terminal tool](docs/CLI.md) | `izmir-data` commands and options |
| [MCP server](docs/MCP.md) | Setup, tools and limits |
| [Endpoint catalogue](docs/ENDPOINTS.md) | Every module and method |
| [Examples](docs/EXAMPLES.md) | Runnable scripts |
| [Service specifications](docs/specs/README.md) | Transcribed municipal web service documents |
| [Engineering concepts](docs/concepts/README.md) | Architecture, network security (SSRF/DNS), input & output safety |

<details>
<summary>System architecture</summary>

![Architecture diagram connecting Python apps, data science tools, the izmir-data CLI and MCP agents through the core client to municipal data services.](docs/diagrams/architecture-en.svg)

</details>

## Contributing

```bash
git clone https://github.com/AtaCanYmc/izmir-open-data-py.git
cd izmir-open-data-py
uv sync --extra dev
uv run pytest
```

Read the [contributing guide](CONTRIBUTING.md) before sending an endpoint, fix or documentation change. Plans are in the [roadmap](ROADMAP.md); report vulnerabilities through the [security policy](SECURITY.md).

## License

[Apache 2.0](LICENSE). Copyright (c) 2026 Ata Can Yaymacı.
