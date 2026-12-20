# 03. Input & Output Safety: Traversal, Injection & CSV Hygiene

> **Status:** Implemented (`main`, PR #22). Includes architectural decisions and known trade-offs.
> **Prerequisites:** [01. Client Architecture & Async Lifecycle](01-architecture-and-lifecycle.md).

## 1. What Is It?

Network security protects *where* requests go; input and output safety protects *what* gets interpolated into URLs and *what* gets written to user files.

Three concepts are central in `izmir-open-data-py`:

- **Path Traversal & Segment Injection:** Supplying `../`, backslashes (`..\..`), URL schemes (`https://...`), or double-encoded sequences (`%252e%252e`) in a relative path or parameter so the resulting URL escapes its intended API prefix (e.g., turning `ibb/{dataset}` into an unrelated endpoint or host).
- **CSV Formula Injection:** Spreadsheet apps (Excel, LibreOffice Calc, Google Sheets) interpret CSV cells beginning with `=`, `+`, `-`, or `@` (even after leading tabs, control characters, or UTF-8 BOM) as executable formulas. If upstream municipal data contains a malicious string like `=HYPERLINK(...)`, opening an exported CSV can execute formulas on the user's machine.
- **CSV Prototype-Pollution Headers:** Special column names (`__proto__`, `constructor`, `prototype`) that can corrupt object prototypes when parsed JSON/CSV records are consumed by JavaScript runtimes.

## 2. Why Does It Matter?

`izmir-open-data-py` accepts dynamic parameters in:
- `client.get(path)`, `client.get_ckan(action)`, `client.get_ckan_dump(resource_id)`
- Parameterized endpoints such as `vapur.get_hareket_saatleri(kalkis, varis, ...)` and `eshot.scrap_eshot_sirali_durak_listesi(hat_no, yon)`
- CLI commands (`izmir-data get ... --format csv`) and MCP tools (`get_dataset`, `query_datastore`)

Because municipal datasets are externally authored and often exported to spreadsheets or piped into downstream web apps, both inbound path construction and outbound CSV serialization are trust boundaries.

## 3. How Does It Work?

```text
Inbound Path / Parameter                Outbound CSV Export (CLI)
------------------------                -------------------------
User input (path / segment)             Upstream record cell (str)
         |                                       |
         v                                       v
Reject empty / control chars            Matches pure negative number
         |                              (e.g. "-12.5", "-1e-3")?
         v                                /               \
decode_iteratively(max_rounds=10)       YES                NO
(unquote until fixed point)              |                  |
         |                               v                  v
         v                            Keep as-is     Starts with =,+,-,@,
Reject '..', '\', '//', scheme,                      control char, or
or non-allowlisted characters                        whitespace/BOM before
         |                                           a formula trigger?
         v                                            /            \
Percent-encode segment (safe="")                    YES             NO
& verify origin == base_url                          |               |
                                                     v               v
                                               Prefix "'"       Keep as-is
```

## 4. How Does This Project Implement It?

### Inbound Path & Segment Validation ([`core/security.py`](../../src/izmir_open_data/core/security.py))
- **Fixed-point decoding:** `decode_iteratively(value, max_rounds=10)` repeatedly calls `urllib.parse.unquote()` until the string stops changing, raising `ValueError` if it still changes after 10 rounds. This catches `%2e%2e`, `%252e%252e`, and deeper multi-encoding bypasses.
- **Relative API paths:** `validate_relative_path()` rejects empty strings, ASCII control characters, backslashes (`\`), protocol-relative prefixes (`//`), `..`, and scheme prefixes (`javascript:`, `http:`). `IzmirClient.get()` also verifies `extract_origin(url) == extract_origin(self.base_url)`.
- **CKAN actions & dumps:** `validate_ckan_action()` requires `^[a-zA-Z0-9_-]+\Z` and rejects any encoded characters (`clean != decoded`). `IzmirClient.get_ckan_dump()` strips and rejects empty `resource_id`, then percent-encodes with `urllib.parse.quote(stripped_id, safe="")`.
- **Endpoint segments & typed parameters:** `validate_path_segment()` (used in [`endpoints/vapur.py`](../../src/izmir_open_data/endpoints/vapur.py)) and `validate_eshot_hat_no()` (used in [`endpoints/eshot.py`](../../src/izmir_open_data/endpoints/eshot.py)) enforce strict character allowlists and percent-encode segments before URL interpolation. Both modules also enforce strict integer checks (rejecting `bool` and non-`int` values for `gun_tipi`, `detay`, `gun_id`, `hat_id`, `durak_id`, and `yon in (0, 1)`), and `eshot.get_yakin_durak_list()` validates finite latitude/longitude coordinates before encoding query parameters with `urllib.parse.urlencode()`.

### Outbound CSV Formula Neutralization ([`core/security.py`](../../src/izmir_open_data/core/security.py), [`cli/__init__.py`](../../src/izmir_open_data/cli/__init__.py))
- `sanitize_csv_cell(value)` is applied to every header and cell in `format_csv()`.
- Pure negative numbers (`^-\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\Z`, such as `-42`, `-38.4192`, `-1e-3`) are preserved untouched so numeric data is not corrupted.
- Any other value starting with `=`, `+`, `-`, `@`, ASCII control characters (`\t`, `\r`, `\n`, `\x00`–`\x1f`, `\x7f`), or leading whitespace / UTF-8 BOM (`\ufeff`) followed by a formula trigger is prefixed with a single quote (`'`).

### Inbound CSV Prototype-Pollution Filtering ([`core/csv_utils.py`](../../src/izmir_open_data/core/csv_utils.py))
- `parse_csv_row()` drops any CSV column whose header is in `_DISALLOWED_HEADERS = {"__proto__", "constructor", "prototype"}`.

## 5. Why Was This Approach Chosen?

- **Why fixed-point decoding instead of single `unquote()`?** A single `unquote()` turns `%252e%252e` into `%2e%2e` (which passes a literal `".."` check) while a reverse proxy or upstream server may decode it a second time.
- **Why preserve pure negative numbers in `sanitize_csv_cell()`?** Naive formula sanitizers prefix every leading `-`, turning valid negative numbers or temperatures into text strings. Checking `_PURE_NEGATIVE_NUMBER_RE` first keeps numeric columns usable while still neutralizing `-1+1` or `-@SUM(A1:A2)`.
- **Why filter `__proto__` in Python?** Even though Python dicts do not suffer from JS prototype pollution, `izmir-open-data-py` implements the shared cross-SDK contract ([`specs/api-contract.v1.json`](../../specs/api-contract.v1.json)) and its JSON output is often consumed by JS/TS frontends.

## 6. Alternatives and Trade-offs

| Decision | Trade-off |
| --- | --- |
| **Prefixing formulas with `'`** | Standard OWASP mitigation for Excel/Calc/Sheets. **Trade-off:** plain-text CSV parsers that are *not* spreadsheets will see the literal leading `'` character. |
| **Strict regex allowlists for CKAN actions & segments** | Eliminates injection classes completely, **but** would reject a hypothetical future endpoint identifier containing spaces or unusual punctuation until the allowlist is updated. |

## 7. Security & Reliability Implications (Known Limitations)

- **Scope of `sanitize_csv_cell()`:** Applied automatically in CLI CSV export (`izmir-data ... --format csv`). Raw Python API callers (`client.get(...)`) receive unmodified upstream strings and can import `sanitize_csv_cell` from `izmir_open_data` if writing their own CSV files.
- **Non-ASCII whitespace & multiline cells:** `sanitize_csv_cell()` scans past Unicode whitespace (`str.isspace()`, including `\u00a0`) and BOM (`\ufeff`) before checking trigger characters, and neutralizes leading `\r`/`\n`/`\t` control characters.

## 8. How We Test It

- Path traversal, double-encoding, backslashes, CKAN action/dump, segment injection: [`tests/test_security.py`](../../tests/test_security.py) (`test_path_traversal_protection`, `test_double_encoded_and_backslash_traversal_blocked`, `test_ckan_dump_url_encoding`, `test_endpoint_segment_and_query_injection_blocked`)
- CSV formula neutralization (including negative numbers, scientific notation, BOM, control chars, multiline): [`tests/test_cli.py`](../../tests/test_cli.py) (`test_format_csv_neutralizes_formula_injection`, `test_format_csv_adversarial_control_bom_multiline_and_scientific`)
- CSV prototype-pollution header filtering: [`tests/test_security.py`](../../tests/test_security.py) (`test_csv_prototype_pollution_protection`), [`tests/test_csv_and_transit.py`](../../tests/test_csv_and_transit.py)
- Contract security vectors: [`tests/test_contract.py`](../../tests/test_contract.py) (`test_contract_security_vectors`)

## 9. Related Implementation Files

- [`src/izmir_open_data/core/security.py`](../../src/izmir_open_data/core/security.py)
- [`src/izmir_open_data/core/csv_utils.py`](../../src/izmir_open_data/core/csv_utils.py)
- [`src/izmir_open_data/cli/__init__.py`](../../src/izmir_open_data/cli/__init__.py)
- [`src/izmir_open_data/endpoints/vapur.py`](../../src/izmir_open_data/endpoints/vapur.py)
- [`src/izmir_open_data/endpoints/eshot.py`](../../src/izmir_open_data/endpoints/eshot.py)

## 10. Further Reading

- [OWASP Path Traversal](https://owasp.org/www-community/attacks/Path_Traversal)
- [OWASP CSV Injection](https://owasp.org/www-community/attacks/CSV_Injection)
- [CWE-22: Improper Limitation of a Pathname to a Restricted Directory](https://cwe.mitre.org/data/definitions/22.html)
- [CWE-1236: Improper Neutralization of Formula Elements in a CSV File](https://cwe.mitre.org/data/definitions/1236.html)
- [RFC 4180 — Common Format and MIME Type for CSV Files](https://www.rfc-editor.org/rfc/rfc4180)
