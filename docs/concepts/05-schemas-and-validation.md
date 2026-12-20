# 05. Data Validation, Pydantic v2 & Schema Resilience

> **Status:** Implemented (`main`, PR #21, PR #23, PR #24). Includes architectural decisions and known limitations.
> **Prerequisites:** [01. Client Architecture & Async Lifecycle](01-architecture-and-lifecycle.md).

## 1. What Is It?

Municipal APIs evolve independently of client libraries. Keys change casing (`Adi` vs. `ADI`), optional fields disappear on holidays, numeric columns arrive as empty strings (`""`), and CSV files include UTF-8 BOMs or typos in headers.

Five mechanisms in `izmir-open-data-py` handle this cleanly:

- **Runtime Schema Validation (Pydantic v2):** Checking raw JSON dictionaries against typed Python models (`BaseModel`) or arbitrary type annotations (`TypeAdapter(list[Model])`) at runtime.
- **Aliases & Serialization (`alias`, `validation_alias`, `AliasChoices`, `populate_by_name`):** Accepting multiple upstream key names during validation while emitting one consistent key name when serializing back with `model_dump(by_alias=True)`.
- **Defensive Coercion (`mode="before"` validators):** Normalizing messy upstream values (such as `""` → `None` or `null` lists → `[]`) *before* strict type validation runs, without hiding genuinely invalid values.
- **Input Normalization:** Converting diverse date formats (ISO-8601, Turkish `DD.MM.YYYY`, `datetime`) and RFC-4180 CSV text into predictable Python values.
- **Envelope Unwrapping & Schema Drift Detection:** Extracting record lists from differing municipal wrappers (`onemliyer`, `kayitlar`, `records`, `results`) and detecting when upstream keys disappear.

## 2. Why Does It Matter?

Without resilient schemas:
- Live CBS endpoints send uppercase keys (`ADI`, `ILCE`, `BOYLAM`, `ENLEM`, `YOL`), which previously caused PascalCase-only models to silently populate every field as `None`.
- Omitting a single optional field (`tarih` in `HalFiyat`) or returning `""` for a missing `ILCEID` would crash an entire response with `ValidationError`.
- Conversely, forcing Pydantic validation onto all 73 currently raw-returning endpoints would break existing callers that subscript `eczane["Adi"]` or `bisim["istasyonlar"]`.

## 3. How Does It Work?

### Multi-Alias Validation & Stable Serialization

```text
Incoming JSON / kwargs                 Pydantic v2 Model                Serialization
----------------------                 -----------------                -------------
{"ADI": "Konak"}        --\
{"Adi": "Konak"}        ---+---> DefaultOnemliYer.adi == "Konak" ---> model_dump()
{"adi": "Konak"}        --/      (populate_by_name=True,               {"adi": "Konak"}
                                  validation_alias=AliasChoices)
                                                                 ---> model_dump(by_alias=True)
                                                                       {"Adi": "Konak"}

Incoming numeric string                mode="before" validator          Validated field
-----------------------                -----------------------          ---------------
"" or "   "             -------------> returns None              -----> None
"0" or "0.0"            -------------> unchanged                 -----> 0 / 0.0
"abc"                   -------------> unchanged                 -----> ValidationError
```

### Practical Example

```python
from izmir_open_data.core.types import DefaultOnemliYer
from izmir_open_data.endpoints.bisim import BisimIstasyonResponse
from izmir_open_data.endpoints.pazarlar import HalFiyatResponse

# 1. Live uppercase CBS record with blank numeric ID and numeric zero
place = DefaultOnemliYer.model_validate(
    {"ADI": "Konak Meydanı", "ILCE": "KONAK", "ILCEID": "", "MAHALLEID": "0"}
)
assert place.adi == "Konak Meydanı"
assert place.ilce_id is None
assert place.mahalle_id == 0
assert place.model_dump(by_alias=True, exclude_unset=True)["Adi"] == "Konak Meydanı"

# 2. Opt-in BISIM validation preserving extra live municipal fields
bisim = BisimIstasyonResponse.model_validate(
    {"istasyonlar": [{"IstasyonId": 1, "IstasyonAdi": "Konak", "BosParkSayisi": 8}]}
)
assert bisim.istasyonlar[0].model_extra == {"BosParkSayisi": 8}

# 3. Minimal Hal Fiyatları response with omitted optional fields
bulletin = HalFiyatResponse.model_validate(
    {"BultenTarihi": "2026-03-10", "HalFiyatListesi": None}
)
assert bulletin.HalFiyatListesi == []
```

## 4. How Does This Project Implement It?

- **`TypeAdapter` opt-in validation ([`core/client.py`](../../src/izmir_open_data/core/client.py)):** `get()`, `get_ckan()`, and `get_ckan_dump()` accept `response_model=...` and run `TypeAdapter(response_model).validate_python(data)`, supporting single models, generic wrappers (`OnemliYerWrapper[T]`), and `list[Model]`. Six endpoint modules (`kamu`, `kutuphane`, `muhtarliklar`, `metro`, `otopark`, `iztek`) also call `.model_validate()` directly.
- **CBS models ([`core/types.py`](../../src/izmir_open_data/core/types.py)):**
  - `DefaultOnemliYer` sets `ConfigDict(populate_by_name=True)`, maps live uppercase CBS keys (`ADI`, `ACIKLAMA`, `BOYLAM`, `ENLEM`, `ILCEID`, `ILCE`, `MAHALLEID`, `MAHALLE`, `KAPINO`, `YOL`, `ID`, `TELEFON`, `EPOSTA`, `WEBADRESI`, `RESIMURL`, `YOLTARIFIKISA`, plus `Ilce`) via `AliasChoices`, preserves PascalCase `alias=` for `by_alias=True`, and coerces blank strings on numeric/ID fields to `None` while preserving `"0"`.
  - `OnemliYerWrapper[T]` accepts both `kayitlar`/`onemliyer` and `sayfa_basina_kayit_sayisi`/`sayfadaki_kayitsayisi`, defaults pagination ints to `0`, and converts `None` lists to `[]`.
- **BISIM, Pazarlar & İZBAN models:**
  - [`endpoints/bisim.py`](../../src/izmir_open_data/endpoints/bisim.py): `BisimIstasyon` (`extra="allow"`, blank numeric coercion) and `BisimIstasyonResponse` (`istasyonlar`, `None` → `[]`). `client.bisim.get_istasyon_list()` continues returning raw `dict` for backward compatibility; typed validation is opt-in via `response_model=BisimIstasyonResponse`.
  - [`endpoints/pazarlar.py`](../../src/izmir_open_data/endpoints/pazarlar.py): `HalFiyat` makes non-guaranteed fields (`tarih`, `Gorsel`, `OrtalamaUcret`, `MalId`, `MalTipId`, `MalTipAdi`, `HalTuru: int | str | None`) optional with `= None` defaults; `HalFiyatResponse` handles nullable `BultenTarihi` and `HalFiyatListesi: None`.
  - [`endpoints/izban.py`](../../src/izmir_open_data/endpoints/izban.py): `IzbanDurakMesafesi` uses `alias="ISTASYON_SIRASI"` with `validation_alias=AliasChoices("ISTASYON_SIRASI", "ISTAYON_SIRASI")` so both corrected and legacy/typo municipal CSV headers validate cleanly.
- **Date normalization ([`core/dates.py`](../../src/izmir_open_data/core/dates.py), [`endpoints/pazarlar.py`](../../src/izmir_open_data/endpoints/pazarlar.py), [`endpoints/iklim.py`](../../src/izmir_open_data/endpoints/iklim.py)):** `normalize_date()` / `format_date()` normalize `date`, `datetime`, ISO-8601, Turkish `DD.MM.YYYY`/`DD/MM/YYYY`, and epoch milliseconds; `_format_endpoint_date()` enforces strict validation for hal/air-quality endpoints (rejecting `bool`, control chars, invalid times, and trailing garbage).
- **RFC-4180 CSV & DataFrame normalization ([`core/csv_utils.py`](../../src/izmir_open_data/core/csv_utils.py), [`core/dataframes.py`](../../src/izmir_open_data/core/dataframes.py)):** `parse_csv_records()` strips UTF-8 BOM, handles quoted delimiters/quotes, and delegates cell coercion to `coerce_csv_cell()` (`parse_numbers`, `string_columns`). `normalize_records()` unwraps `records`, `kayitlar`, `onemliyer`, `results`, and Pydantic models for `to_dataframe()` (Pandas) and `to_polars()` (Polars).
- **Schema drift detection ([`core/monitoring.py`](../../src/izmir_open_data/core/monitoring.py)):** `detect_schema_drift()` compares sample record keys against `expected_fields` and returns `SchemaDriftResult(missing_fields, unexpected_fields)`.

## 5. Why Was This Approach Chosen?

- **Architectural Decision — Hybrid Raw-vs-Typed API (Option A):** 61 endpoint methods return validated Pydantic models while 73 methods intentionally return raw `dict`/`list` payloads. Keeping raw returns on those 73 methods avoids a breaking change for callers indexing dictionaries, while `client.get(..., response_model=...)` provides full Pydantic validation on demand.
- **Preserving `"0"` during blank coercion:** Treating `""` and `"   "` as `None` solves blank municipal fields without corrupting legitimate zero values (`"0"` → `0`).

## 6. Alternatives and Trade-offs

| Decision | Trade-off |
| --- | --- |
| **Hybrid raw + opt-in Pydantic (Option A)** | Preserves backward compatibility, **but** callers must check which modules return Pydantic models vs. raw dicts (documented in [CLIENT.md](../CLIENT.md)). |
| **`extra="allow"` on `BisimIstasyon`** | Retains unexpected municipal fields without losing data, **but** typos in unknown fields are not rejected. |
| **Auto-numeric coercion in `coerce_csv_cell()`** | Convenient for numeric columns, **but** callers must pass `string_columns=[...]` or `parse_numbers=False` when string-like numbers must stay text. |

## 7. Security & Reliability Implications (Known Limitations)

- **Annotation mismatch on 73 raw-returning methods:** Those 73 methods still carry Pydantic return type annotations in their signatures until a dedicated Typing & Strict Mypy PR aligns them to `dict`/`list`.
- **Per-request `TypeAdapter` instantiation:** `IzmirClient` currently constructs `TypeAdapter(response_model)` on each validated request rather than caching adapters.
- **Leading-zero stripping in CSV coercion:** `coerce_csv_cell()` converts `"02324210000"` to `int` unless `string_columns` or `parse_numbers=False` is passed; duplicate CSV headers overwrite earlier columns silently.
- **Envelope unwrapping gaps:** `_extract_sample_record()` in `core/monitoring.py` does not yet unwrap Pydantic models (returning `(None, None)`), and `normalize_records()` in `core/dataframes.py` does not yet unwrap `"istasyonlar"` (BISIM).

## 8. How We Test It

- CBS aliases, `populate_by_name`, empty/zero/invalid numeric coercion, `OnemliYerWrapper`: [`tests/test_cbs_models.py`](../../tests/test_cbs_models.py) (`test_typed_cbs_response_keeps_live_uppercase_fields`, `test_pascal_case_keys_still_round_trip`, `test_default_onemli_yer_populate_by_name_and_extra_uppercase_aliases`, `test_default_onemli_yer_empty_zero_and_invalid_numeric_strings`, `test_onemli_yer_wrapper_partial_null_and_by_alias_round_trip`, `test_other_validated_cbs_endpoints_parse_uppercase_payloads`)
- BISIM, `HalFiyat`/`HalFiyatResponse`, `IzbanDurakMesafesi`: [`tests/test_model_schemas.py`](../../tests/test_model_schemas.py) (`test_bisim_get_istasyon_list_remains_raw_dict_and_opt_in_model_validates`, `test_bisim_empty_null_zero_and_invalid_numeric_values`, `test_hal_fiyatlari_handles_omitted_and_nullable_fields`, `test_hal_fiyat_empty_null_zero_and_invalid_values`, `test_izban_durak_mesafesi_accepts_corrected_legacy_and_field_name`)
- CSV parsing & coercion: [`tests/test_csv_and_transit.py`](../../tests/test_csv_and_transit.py) (`test_parse_csv_records_rfc4180_bom_and_options`, `test_coerce_csv_cell_strict`, `test_eshot_duraklar_preserves_string_hatlar`)
- Date normalization & DataFrames: [`tests/test_p0_reliability.py`](../../tests/test_p0_reliability.py) (`test_dates_and_coordinate_normalization`), [`tests/test_mcp.py`](../../tests/test_mcp.py) (`test_mcp_date_endpoints_accept_json_strings_and_reject_invalid`), [`tests/test_dataframes.py`](../../tests/test_dataframes.py) (`test_normalize_records`, `test_to_dataframe`, `test_to_polars`), [`tests/test_monitoring_streaming.py`](../../tests/test_monitoring_streaming.py) (`test_detect_schema_drift`)

## 9. Related Implementation Files

- [`src/izmir_open_data/core/types.py`](../../src/izmir_open_data/core/types.py)
- [`src/izmir_open_data/core/dates.py`](../../src/izmir_open_data/core/dates.py)
- [`src/izmir_open_data/core/csv_utils.py`](../../src/izmir_open_data/core/csv_utils.py)
- [`src/izmir_open_data/core/dataframes.py`](../../src/izmir_open_data/core/dataframes.py)
- [`src/izmir_open_data/core/monitoring.py`](../../src/izmir_open_data/core/monitoring.py)
- [`src/izmir_open_data/endpoints/bisim.py`](../../src/izmir_open_data/endpoints/bisim.py)
- [`src/izmir_open_data/endpoints/pazarlar.py`](../../src/izmir_open_data/endpoints/pazarlar.py)
- [`src/izmir_open_data/endpoints/izban.py`](../../src/izmir_open_data/endpoints/izban.py)
- [`src/izmir_open_data/endpoints/iklim.py`](../../src/izmir_open_data/endpoints/iklim.py)

## 10. Further Reading

- [Pydantic v2 Aliases](https://docs.pydantic.dev/latest/concepts/alias/)
- [Pydantic v2 TypeAdapter](https://docs.pydantic.dev/latest/concepts/type_adapter/)
- [RFC 4180 — Common Format and MIME Type for CSV Files](https://www.rfc-editor.org/rfc/rfc4180)
- [ISO 8601 Date and Time Format](https://www.iso.org/iso-8601-date-and-time-format.html)
