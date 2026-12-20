# 06. Geospatial Processing & Columnar Storage

> **Status:** Implemented (`main`, PR #21). Includes background concepts and known limitations.
> **Prerequisites:** [05. Data Validation, Pydantic v2 & Schema Resilience](05-schemas-and-validation.md).

## 1. What Is It?

Most municipal datasets in İzmir are spatial—pharmacies, bus stops, beaches, disaster assembly areas, and parking lots all carry geographic coordinates. Turning those records into map-ready or analytics-ready files involves four core concepts:

- **Geographic Coordinates & Axis Order:** A point on Earth is described by **longitude** (east–west, `-180` to `+180`, ~`27.14` in İzmir) and **latitude** (north–south, `-90` to `+90`, ~`38.42` in İzmir). Different standards order them differently: GeoJSON and WKB always use `[longitude, latitude]` (`X, Y`), whereas some municipal APIs put latitude in `LokasyonX`.
- **CRS (Coordinate Reference System):** Metadata specifying how coordinates map onto Earth—most commonly **WGS 84** (`EPSG:4326` or `OGC:CRS84`, where `CRS84` explicitly defines `lon, lat` axis order).
- **RFC 7946 GeoJSON:** A JSON standard for representing spatial features (`Feature` and `FeatureCollection`) supported by web maps (Leaflet, Mapbox, Folium) and GIS tools.
- **Apache Parquet, WKB & GeoParquet v1.1.0:** **Parquet** is a compressed columnar file format designed for fast analytical queries. **Well-Known Binary (WKB)** is a compact binary encoding for geometries (21 bytes for a 2D Point). **GeoParquet** combines Parquet with WKB geometry columns and a JSON `geo` schema metadata block so tools like QGIS, DuckDB, and GeoPandas can read spatial columns natively.

## 2. Why Does It Matter?

İzmir's municipal services use at least three incompatible coordinate conventions:
- **CBS layers:** `BOYLAM` (longitude) and `ENLEM` (latitude).
- **Yazılım Şube / Eczaneler:** `LokasyonX` (**latitude**) and `LokasyonY` (**longitude**), often as strings or with Turkish decimal commas (`"38,4192"`).
- **Other JSON/CSV sources:** `lat` / `lng` or `latitude` / `longitude`.

Normalizing these into `[lon, lat]` once in the SDK prevents inverted-axis bugs (putting İzmir in the Indian Ocean) and lets analysts export directly to GeoJSON or GeoParquet without installing heavy native GIS stacks (`GDAL`/`GEOS`).

## 3. How Does It Work?

### Coordinate Normalization & Export Pipeline

```text
Municipal Record (dict or Pydantic model)
  - CBS:          {"BOYLAM": 27.1287, "ENLEM": 38.4192}
  - Yazilim Sube: {"LokasyonX": "38,4192", "LokasyonY": "27,1287"}
  - English:      {"lat": 38.4192, "lng": 27.1287}
                          |
                          v
         extract_coordinates(item) -> (lon, lat)
         - normalize_coordinate(): "," -> ".", finite float check
         - bounds check: -180 <= lon <= 180 and -90 <= lat <= 90
                    /                         \
                   v                           v
        to_geojson(data)             to_geoparquet(data, path)
        RFC 7946 FeatureCollection   - _point_to_wkb(lon, lat) -> 21-byte WKB
        coordinates: [lon, lat]      - track 2D bbox [xmin, ymin, xmax, ymax]
                                     - attach b"geo" v1.1.0 Arrow metadata
                                     - pq.write_table(..., compression="snappy")
```

### 21-Byte Little-Endian WKB `Point` Layout (`struct.pack("<BI2d", 1, 1, lon, lat)`)

```text
Byte Offset:  0         1..4                5..12               13..20
             +---------+-------------------+-------------------+-------------------+
Field:       | 0x01    | uint32 = 1        | float64 = lon (X) | float64 = lat (Y) |
Meaning:     | Little  | Geometry type:    | Longitude         | Latitude          |
             | Endian  | Point (1)         | (IEEE 754 double) | (IEEE 754 double) |
             +---------+-------------------+-------------------+-------------------+
```

### Practical Example

```python
import json
import pyarrow.parquet as pq
from izmir_open_data import to_geojson, to_geoparquet

records = [
    {
        "Id": 1,
        "Adi": "Alsancak Eczanesi",
        "LokasyonX": "38,4371",
        "LokasyonY": "27,1425",
    },
    {"Id": 2, "Adi": "Konak Meydanı", "BOYLAM": 27.1287, "ENLEM": 38.4189},
]

fc = to_geojson(records)
assert fc["features"][0]["geometry"]["coordinates"] == [27.1425, 38.4371]

to_geoparquet(records, "izmir_points.geoparquet")
meta = json.loads(pq.read_schema("izmir_points.geoparquet").metadata[b"geo"])
print(meta["version"], meta["columns"]["geometry"]["bbox"])
```

## 4. How Does This Project Implement It?

- **Coordinate normalization & GeoJSON ([`core/geojson.py`](../../src/izmir_open_data/core/geojson.py)):**
  - `normalize_coordinate()` rejects `None`, `bool`, `NaN`, and `Inf`, replaces Turkish decimal commas (`,`) with `.`, and validates against `_STRICT_COORD_RE`.
  - `extract_coordinates()` calls `item.model_dump()` for Pydantic models, extracts `(lon, lat)` across `BOYLAM`/`ENLEM`, `boylam`/`enlem`, `Boylam`/`Enlem`, `LokasyonX`/`LokasyonY`, `KoordinatX`/`KoordinatY`, `latitude`/`longitude`, and `lat`/`lng`|`lon`, and enforces `-180 <= lon <= 180` and `-90 <= lat <= 90`.
  - `to_geojson_feature()` and `to_geojson()` emit RFC 7946 `Point` features using `normalize_records()`.
- **Parquet & GeoParquet ([`core/parquet.py`](../../src/izmir_open_data/core/parquet.py), [`endpoints/ckan_query_builder.py`](../../src/izmir_open_data/endpoints/ckan_query_builder.py)):**
  - `_point_to_wkb(lon, lat)` packs a 21-byte Little-Endian WKB Point using Python's stdlib `struct.pack("<BI2d", 1, 1, lon, lat)`.
  - `to_parquet()` and `read_parquet()` wrap `pyarrow.Table.from_pylist()` and `pyarrow.parquet` with Snappy compression by default.
  - `to_geoparquet()` adds a `geometry` WKB column, computes the 2D `bbox`, embeds GeoParquet v1.1.0 `b"geo"` metadata into the Arrow schema, and writes the Parquet file.
- **Optional `[data]` dependency ([`pyproject.toml`](../../pyproject.toml)):** `pandas`, `polars`, and `pyarrow` are optional extras (`pip install "izmir-open-data-py[data]"`) imported lazily inside each function with clear `ImportError` installation hints.

## 5. Why Was This Approach Chosen?

- **Zero native GIS dependencies for WKB:** Packing 2D Point WKB with 1 line of stdlib `struct.pack` avoids forcing `shapely`, `geopandas`, or `GDAL` into the dependency tree while producing standard WKB bytes readable by QGIS, DuckDB, and PostGIS.
- **Lazy optional imports:** Core SDK users who only call JSON endpoints do not pay the install size or startup cost of `pyarrow`, `pandas`, or `polars`.

## 6. Alternatives and Trade-offs

| Decision | Trade-off |
| --- | --- |
| **Hand-packed WKB (`struct.pack`) vs. `shapely`/`geopandas`** | Tiny, zero-dep implementation, **but** supports `Point` geometries only (no `LineString` or `Polygon` support). |
| **Columnar Parquet vs. JSON/CSV** | Much smaller files and faster analytical scans, **but** requires the optional `[data]` extra (`pyarrow`). |
| **Eager `pa.Table.from_pylist()` vs. streaming `ParquetWriter`** | Simple implementation, **but** materializes the full dataset in memory before writing. |

## 7. Security & Reliability Implications (Known Limitations)

The following limitations are verified in the current `main` branch and tracked for upcoming geospatial/storage PRs:

- **Coordinate extraction gaps (`core/geojson.py`):**
  - `extract_coordinates()` does **not** yet recognize `LATITUDE`/`LONGITUDE` (used by `izmirimkart`) or `KoorX`/`KoorY` (used by `eshot`).
  - If an earlier key pair is present with `None`/`""`, `elif` chaining stops instead of falling through to a later valid key pair.
  - `(0.0, 0.0)` ("Null Island", often used by municipal databases for missing coordinates) is currently accepted as a valid coordinate.
  - `to_geojson_feature()` uses `properties.get("Id") or ...`, which drops valid `0` IDs because `0` is falsy.
- **GeoParquet schema & CRS edge cases (`core/parquet.py`):**
  - Embedded PROJJSON v0.7 declares a minimal `EPSG:4326` object (missing `datum` and `coordinate_system`) instead of `OGC:CRS84` (which explicitly specifies `lon, lat` axis order).
  - `to_geoparquet([], path)` writes a 0-column Parquet whose `geo` metadata references a nonexistent `"geometry"` column.
  - When all records lack valid coordinates, `pa.Table.from_pylist()` infers Arrow `null` type for `"geometry"` instead of the GeoParquet-required `pa.binary()`.
- **Memory materialization:** `CKANQueryBuilder.to_parquet()` and `to_geoparquet()` currently call `fetch_all()` in memory instead of streaming batches through `pq.ParquetWriter`.
- **Not yet implemented (Roadmap only):** DuckDB, SQLite, GeoPandas (`to_geodataframe`), FlatGeobuf, and PMTiles integrations are planned on [`ROADMAP.md`](../../ROADMAP.md) and are **not** implemented yet.

## 8. How We Test It

- Coordinate normalization & GeoJSON: [`tests/test_geojson.py`](../../tests/test_geojson.py) (`test_extract_coordinates_cbs`, `test_extract_coordinates_yazilim_sube`, `test_extract_coordinates_comma_decimal`, `test_extract_coordinates_invalid`, `test_to_geojson_feature`, `test_to_geojson`), [`tests/test_cbs_models.py`](../../tests/test_cbs_models.py) (`test_to_geojson_accepts_metro_models`), [`tests/test_p0_reliability.py`](../../tests/test_p0_reliability.py) (`test_dates_and_coordinate_normalization`)
- Parquet & GeoParquet metadata/WKB: [`tests/test_parquet.py`](../../tests/test_parquet.py) (`test_parquet_read_write`, `test_geoparquet_metadata_and_geometry`, `test_ckan_query_to_parquet_and_geoparquet`)
- DataFrame normalization: [`tests/test_dataframes.py`](../../tests/test_dataframes.py) (`test_normalize_records`, `test_to_dataframe`, `test_to_polars`)

## 9. Related Implementation Files

- [`src/izmir_open_data/core/geojson.py`](../../src/izmir_open_data/core/geojson.py)
- [`src/izmir_open_data/core/parquet.py`](../../src/izmir_open_data/core/parquet.py)
- [`src/izmir_open_data/core/dataframes.py`](../../src/izmir_open_data/core/dataframes.py)
- [`src/izmir_open_data/endpoints/ckan_query_builder.py`](../../src/izmir_open_data/endpoints/ckan_query_builder.py)
- [`pyproject.toml`](../../pyproject.toml)

## 10. Further Reading

- [RFC 7946 — The GeoJSON Format](https://www.rfc-editor.org/rfc/rfc7946)
- [GeoParquet v1.1.0 Specification](https://geoparquet.org/releases/v1.1.0/)
- [OGC Simple Feature Access — Well-Known Binary (WKB)](https://www.ogc.org/standards/sfa/)
- [Apache Arrow / PyArrow Parquet Documentation](https://arrow.apache.org/docs/python/parquet.html)
- [PROJJSON Schema](https://proj.org/en/stable/specifications/projjson.html)
