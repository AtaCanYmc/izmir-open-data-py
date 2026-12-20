import asyncio
import csv
import io
import json
import re
from dataclasses import asdict
from enum import StrEnum
from typing import Any

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from izmir_open_data.core.client import IzmirClient
from izmir_open_data.core.monitoring import check_api_health
from izmir_open_data.core.security import sanitize_csv_cell

app = typer.Typer(help="Izmir Open Data CLI")
console = Console()


class OutputFormat(StrEnum):
    table = "table"
    json = "json"
    csv = "csv"
    ndjson = "ndjson"


def run_async(coro):
    return asyncio.run(coro)


def format_value(val: Any) -> str:
    if isinstance(val, (dict, list)):
        val = json.dumps(val, ensure_ascii=False)
    s = str(val if val is not None else "")
    s = re.sub(r"[\r\n\t]+", " ", s)
    if len(s) > 40:
        return s[:37] + "..."
    return s


def format_csv(items: list[dict[str, Any]]) -> str:
    """Serialize a list of dictionaries into RFC 4180 CSV text."""
    if not items:
        return ""
    headers: list[str] = []
    seen: set[str] = set()
    for item in items:
        if isinstance(item, dict):
            for key in item:
                if key not in seen:
                    seen.add(key)
                    headers.append(str(key))

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([sanitize_csv_cell(h) for h in headers])
    for item in items:
        row = []
        for header in headers:
            val = item.get(header) if isinstance(item, dict) else None
            if val is None:
                row.append("")
            elif isinstance(val, (dict, list)):
                row.append(sanitize_csv_cell(json.dumps(val, ensure_ascii=False)))
            else:
                row.append(sanitize_csv_cell(str(val)))
        writer.writerow(row)
    return buf.getvalue().rstrip("\n")


def _print_json(data: Any, compact: bool = False) -> None:
    if compact:
        typer.echo(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    else:
        typer.echo(json.dumps(data, ensure_ascii=False, indent=2))


def _print_ndjson(items: list[Any]) -> None:
    for item in items:
        typer.echo(json.dumps(item, ensure_ascii=False, separators=(",", ":")))


def _extract_tabular_items(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        if isinstance(data.get("onemliyer"), list):
            return [x for x in data["onemliyer"] if isinstance(x, dict)]
        if isinstance(data.get("kayitlar"), list):
            return [x for x in data["kayitlar"] if isinstance(x, dict)]
        return [data]
    return []


def _build_catalog_fq(
    fq_list: list[str] | None, organization: str | None, tag: str | None
) -> str | None:
    clauses: list[str] = []
    for expr in fq_list or []:
        trimmed = expr.strip()
        if not trimmed:
            raise typer.BadParameter("--fq boş olmayan bir ifade olmalıdır.")
        clauses.append(trimmed)
    if organization is not None:
        org = organization.strip()
        if not org:
            raise typer.BadParameter("--organization boş olamaz.")
        clauses.append(f"organization:{org}")
    if tag is not None:
        clean_tag = tag.strip()
        if not clean_tag:
            raise typer.BadParameter("--tag boş olamaz.")
        clauses.append(f"tags:{clean_tag}")
    return " AND ".join(clauses) if clauses else None


def _parse_filters(filters: list[str] | None) -> dict[str, str] | None:
    if not filters:
        return None
    parsed: dict[str, str] = {}
    for item in filters:
        if "=" not in item:
            raise typer.BadParameter(
                f"Geçersiz filtre: '{item}'. --filter alan=değer biçiminde olmalıdır."
            )
        field, value = item.split("=", 1)
        field = field.strip()
        if not field or field in parsed:
            raise typer.BadParameter(f"Geçersiz veya yinelenen filtre: '{item}'.")
        parsed[field] = value
    return parsed


def _parse_fields(fields: str | None) -> list[str] | None:
    if fields is None:
        return None
    parts = [p.strip() for p in fields.split(",")]
    if any(not p for p in parts):
        raise typer.BadParameter(
            "--fields boş olmayan, virgülle ayrılmış alan adları almalıdır."
        )
    return parts


def _print_table(items: list[dict[str, Any]], title: str) -> None:
    first_item = items[0]
    all_keys = list(first_item.keys()) if isinstance(first_item, dict) else []
    keys_to_show = all_keys[:6]

    table = Table(
        show_header=True,
        header_style="bold magenta",
        border_style="cyan",
        title=title,
        show_lines=True,
        row_styles=["none", "dim"],
    )

    colors = ["cyan", "yellow", "green", "magenta", "blue", "red"]
    for idx, key in enumerate(keys_to_show):
        table.add_column(str(key), style=colors[idx % len(colors)])

    for item in items:
        if isinstance(item, dict):
            row = [format_value(item.get(k)) for k in keys_to_show]
            table.add_row(*row)

    console.print(table)

    if len(all_keys) > 6:
        console.print(
            Panel(
                f"[dim]Not: Terminale sığması için toplam {len(all_keys)} sütundan sadece ilk 6'sı gösteriliyor.\n"
                f"Görünmeyen sütunlar: {', '.join(all_keys[6:])}[/dim]",
                title="Bilgi",
                border_style="dim",
            )
        )


@app.callback()
def main():
    """Izmir Open Data CLI"""
    pass


@app.command()
def get(
    dataset_id: str = typer.Argument(
        ..., help="The ID of the dataset to fetch (e.g. 'cbs/adayarimada')"
    ),
    output_format: OutputFormat = typer.Option(
        OutputFormat.table, "--format", "-f", help="Output format"
    ),
    compact: bool = typer.Option(False, "--compact", help="Compact JSON output"),
    timeout: float = typer.Option(30.0, "--timeout", help="Request timeout in seconds"),
):
    """Fetch and display a dataset from Izmir Open Data API."""

    if ".." in dataset_id or not re.match(r"^[a-zA-Z0-9_\-/]+$", dataset_id):
        console.print(
            Panel(
                "[bold red]Hata:[/bold red] Geçersiz veya güvensiz dataset_id formatı.",
                title="Hata",
                border_style="red",
            )
        )
        raise typer.Exit(2)

    async def _get():
        async with IzmirClient(timeout=timeout) as client:
            try:
                data = await client.get(f"ibb/{dataset_id}")
                if output_format == OutputFormat.json:
                    _print_json(data, compact=compact)
                    return
                if output_format == OutputFormat.csv:
                    typer.echo(format_csv(_extract_tabular_items(data)))
                    return
                if output_format == OutputFormat.ndjson:
                    _print_ndjson(_extract_tabular_items(data))
                    return

                console.print(
                    Panel(
                        f"Fetching dataset: [bold cyan]{dataset_id}[/bold cyan] from İzmir Open Data...",
                        border_style="blue",
                    )
                )

                items: list[Any] = []
                if isinstance(data, list):
                    items = data
                elif isinstance(data, dict):
                    if isinstance(data.get("onemliyer"), list):
                        items = data["onemliyer"]
                    elif isinstance(data.get("kayitlar"), list):
                        items = data["kayitlar"]
                    else:
                        console.print_json(data=data)
                        return

                if not items:
                    console.print(
                        Panel(
                            "[yellow]Veri bulunamadı veya liste boş.[/yellow]",
                            title="Uyarı",
                            border_style="yellow",
                        )
                    )
                    return

                _print_table(items, f"Dataset: [bold cyan]{dataset_id}[/bold cyan]")

            except Exception as e:
                console.print(
                    Panel(
                        f"[bold red]Hata oluştu:[/bold red] {e}",
                        title="Hata",
                        border_style="red",
                    )
                )
                raise typer.Exit(1)

    run_async(_get())


@app.command()
def search(
    query: str = typer.Argument(
        ..., help="Search keyword (e.g. 'otopark', 'tuvalet', 'itfaiye')"
    ),
    limit: int = typer.Option(10, "--limit", "-l", help="Maximum results to display"),
    offset: int = typer.Option(0, "--offset", help="Starting result index"),
    fq: list[str] | None = typer.Option(
        None, "--fq", help="CKAN catalog filter query (repeatable)"
    ),
    organization: str | None = typer.Option(
        None, "--organization", help="Filter by organization slug"
    ),
    tag: str | None = typer.Option(None, "--tag", help="Filter by tag"),
    sort: str | None = typer.Option(
        None, "--sort", help="Sort expression (e.g. 'metadata_modified desc')"
    ),
    output_format: OutputFormat = typer.Option(
        OutputFormat.table, "--format", "-f", help="Output format"
    ),
    compact: bool = typer.Option(False, "--compact", help="Compact JSON output"),
    timeout: float = typer.Option(30.0, "--timeout", help="Request timeout in seconds"),
):
    """Search across all 260+ datasets on acikveri.bizizmir.com."""

    combined_fq = _build_catalog_fq(fq, organization, tag)

    async def _search():
        async with IzmirClient(timeout=timeout) as client:
            try:
                res = await client.ckan.search_packages(
                    query,
                    rows=limit,
                    start=offset,
                    fq=combined_fq,
                    sort=sort.strip() if sort else None,
                )
                results = res.get("results", []) if isinstance(res, dict) else []

                if output_format == OutputFormat.json:
                    _print_json(res, compact=compact)
                    return
                if output_format == OutputFormat.csv:
                    rows = [
                        {
                            "id": pkg.get("id"),
                            "name": pkg.get("name"),
                            "title": pkg.get("title"),
                            "organization": (pkg.get("organization") or {}).get(
                                "name", ""
                            ),
                            "num_resources": pkg.get("num_resources"),
                        }
                        for pkg in results
                    ]
                    typer.echo(format_csv(rows))
                    return
                if output_format == OutputFormat.ndjson:
                    _print_ndjson(results)
                    return

                console.print(
                    Panel(
                        f"Searching datasets for: [bold cyan]{query}[/bold cyan] in İzmir Açık Veri...",
                        border_style="blue",
                    )
                )

                if not results:
                    console.print(
                        Panel(
                            f"[yellow]'{query}' ile eşleşen veri seti bulunamadı.[/yellow]",
                            title="Uyarı",
                            border_style="yellow",
                        )
                    )
                    return

                total_count = res.get("count", len(results))
                console.print(
                    f"[green]Toplam bulunan veri seti: {total_count} (Gösterilen: {len(results)})[/green]\n"
                )

                table = Table(
                    show_header=True,
                    header_style="bold magenta",
                    border_style="cyan",
                    title="Arama Sonuçları",
                    show_lines=True,
                )
                table.add_column("ID / Slug", style="cyan")
                table.add_column("Başlık", style="green")
                table.add_column("Kaynak Sayısı", style="yellow")

                for pkg in results:
                    table.add_row(
                        format_value(pkg.get("name")),
                        format_value(pkg.get("title")),
                        format_value(pkg.get("num_resources")),
                    )

                console.print(table)

            except Exception as e:
                console.print(
                    Panel(
                        f"[bold red]Arama hatası:[/bold red] {e}",
                        title="Hata",
                        border_style="red",
                    )
                )
                raise typer.Exit(1)

    run_async(_search())


@app.command()
def inspect(
    dataset: str = typer.Argument(..., help="The CKAN dataset ID or slug"),
    output_format: OutputFormat = typer.Option(
        OutputFormat.table, "--format", "-f", help="Output format"
    ),
    compact: bool = typer.Option(False, "--compact", help="Compact JSON output"),
    timeout: float = typer.Option(30.0, "--timeout", help="Request timeout in seconds"),
):
    """Inspect a CKAN dataset, its resources, and queryable datastore fields."""

    async def _inspect():
        async with IzmirClient(timeout=timeout) as client:
            try:
                pkg = await client.ckan.get_package(dataset)
                raw_resources = (
                    pkg.get("resources", []) if isinstance(pkg, dict) else []
                )
                resources: list[dict[str, Any]] = []
                for res in raw_resources:
                    item: dict[str, Any] = {
                        "id": res.get("id"),
                        "name": res.get("name"),
                        "description": res.get("description"),
                        "format": res.get("format"),
                        "url": res.get("url"),
                        "datastore_active": res.get("datastore_active") is True,
                    }
                    if item["datastore_active"] and item["id"]:
                        try:
                            schema = await client.ckan.search_datastore(
                                item["id"], limit=0
                            )
                            item["fields"] = [
                                {
                                    "id": f.get("id"),
                                    "type": f.get("type"),
                                    "label": (f.get("info") or {}).get("label"),
                                    "notes": (f.get("info") or {}).get("notes"),
                                }
                                for f in (schema.get("fields") or [])
                            ]
                        except Exception as err:
                            item["schema_error"] = str(err)
                    resources.append(item)

                payload = {
                    "id": pkg.get("id"),
                    "name": pkg.get("name"),
                    "title": pkg.get("title"),
                    "notes": pkg.get("notes"),
                    "organization": pkg.get("organization"),
                    "resources": resources,
                }

                if output_format == OutputFormat.json:
                    _print_json(payload, compact=compact)
                    return
                if output_format == OutputFormat.csv:
                    typer.echo(
                        format_csv(
                            [
                                {
                                    "id": r["id"],
                                    "name": r["name"],
                                    "format": r["format"],
                                    "datastore_active": r["datastore_active"],
                                    "url": r["url"],
                                }
                                for r in resources
                            ]
                        )
                    )
                    return
                if output_format == OutputFormat.ndjson:
                    _print_ndjson(resources)
                    return

                console.print(
                    f"[bold]Dataset:[/bold] {pkg.get('title')} ({pkg.get('name')})"
                )
                if resources:
                    _print_table(
                        [
                            {
                                "id": r["id"],
                                "name": r["name"],
                                "format": r["format"],
                                "datastore": "queryable"
                                if r["datastore_active"]
                                else "not queryable",
                            }
                            for r in resources
                        ],
                        "Resources",
                    )
                else:
                    console.print("[yellow]Bu veri setinde kaynak bulunamadı.[/yellow]")

            except Exception as e:
                console.print(
                    Panel(
                        f"[bold red]İnceleme hatası:[/bold red] {e}",
                        title="Hata",
                        border_style="red",
                    )
                )
                raise typer.Exit(1)

    run_async(_inspect())


@app.command()
def datastore(
    resource_id: str = typer.Argument(
        ...,
        help="The UUID of the CKAN resource (e.g. 'd87de3c1-9bc0-4a8c-842a-90cd2a30d03a')",
    ),
    limit: int = typer.Option(10, "--limit", "-l", help="Number of records to fetch"),
    offset: int = typer.Option(0, "--offset", help="Starting record index"),
    query: str | None = typer.Option(
        None, "--query", "-q", help="Full text search query"
    ),
    filter_expr: list[str] | None = typer.Option(
        None, "--filter", help="Filter by field=value (repeatable)"
    ),
    fields: str | None = typer.Option(
        None, "--fields", help="Comma-separated fields to return"
    ),
    sort: str | None = typer.Option(
        None, "--sort", help="Sort expression (e.g. '_id asc')"
    ),
    output_format: OutputFormat = typer.Option(
        OutputFormat.table, "--format", "-f", help="Output format"
    ),
    compact: bool = typer.Option(False, "--compact", help="Compact JSON output"),
    timeout: float = typer.Option(30.0, "--timeout", help="Request timeout in seconds"),
):
    """Query records from any CKAN datastore resource ID."""

    if not re.match(r"^[a-zA-Z0-9_\-]+$", resource_id):
        console.print(
            Panel(
                "[bold red]Hata:[/bold red] Geçersiz veya güvensiz resource_id formatı.",
                title="Hata",
                border_style="red",
            )
        )
        raise typer.Exit(2)

    parsed_filters = _parse_filters(filter_expr)
    parsed_fields = _parse_fields(fields)

    async def _datastore():
        async with IzmirClient(timeout=timeout) as client:
            try:
                res = await client.ckan.search_datastore(
                    resource_id,
                    limit=limit,
                    offset=offset,
                    q=query,
                    filters=parsed_filters,
                    fields=parsed_fields,
                    sort=sort,
                )
                records = res.get("records", []) if isinstance(res, dict) else []

                if output_format == OutputFormat.json:
                    _print_json(res, compact=compact)
                    return
                if output_format == OutputFormat.csv:
                    typer.echo(format_csv(records))
                    return
                if output_format == OutputFormat.ndjson:
                    _print_ndjson(records)
                    return

                console.print(
                    Panel(
                        f"Fetching records from resource: [bold cyan]{resource_id}[/bold cyan]...",
                        border_style="blue",
                    )
                )

                if not records:
                    console.print(
                        Panel(
                            "[yellow]Kayıt bulunamadı.[/yellow]",
                            title="Uyarı",
                            border_style="yellow",
                        )
                    )
                    return

                total = res.get("total", len(records))
                console.print(
                    f"[green]Toplam kayıt: {total} (Gösterilen: {len(records)})[/green]\n"
                )
                _print_table(
                    records, f"Datastore: [bold cyan]{resource_id}[/bold cyan]"
                )

            except Exception as e:
                console.print(
                    Panel(
                        f"[bold red]Datastore hatası:[/bold red] {e}",
                        title="Hata",
                        border_style="red",
                    )
                )
                raise typer.Exit(1)

    run_async(_datastore())


@app.command()
def stats(
    resource_id: str = typer.Argument(..., help="The UUID of the CKAN resource"),
    by: str | None = typer.Option(
        None, "--by", help="Group and count records by this field (e.g. 'ILCE')"
    ),
    limit: int = typer.Option(
        1000, "--limit", "-l", help="Maximum sample records to analyze"
    ),
    output_format: OutputFormat = typer.Option(
        OutputFormat.table, "--format", "-f", help="Output format"
    ),
    compact: bool = typer.Option(False, "--compact", help="Compact JSON output"),
    timeout: float = typer.Option(30.0, "--timeout", help="Request timeout in seconds"),
):
    """Summarize record count, fields, and optional field value distribution."""

    if not re.match(r"^[a-zA-Z0-9_\-]+$", resource_id):
        console.print(
            Panel(
                "[bold red]Hata:[/bold red] Geçersiz veya güvensiz resource_id formatı.",
                title="Hata",
                border_style="red",
            )
        )
        raise typer.Exit(2)

    group_field = by.strip() if by and by.strip() else None

    async def _stats():
        async with IzmirClient(timeout=timeout) as client:
            try:
                res = await client.ckan.search_datastore(
                    resource_id, limit=limit if group_field else 0
                )
                fields_list = [
                    {"id": f.get("id"), "type": f.get("type")}
                    for f in (res.get("fields") or [])
                ]
                records = res.get("records") or []
                breakdown: list[dict[str, Any]] | None = None

                if group_field:
                    counts: dict[str, int] = {}
                    for record in records:
                        raw = record.get(group_field)
                        key = (
                            "(boş)"
                            if raw is None or str(raw).strip() == ""
                            else str(raw).strip()
                        )
                        counts[key] = counts.get(key, 0) + 1
                    breakdown = [
                        {"value": val, "count": cnt}
                        for val, cnt in sorted(
                            counts.items(), key=lambda pair: (-pair[1], pair[0])
                        )
                    ]

                summary: dict[str, Any] = {
                    "resource_id": resource_id,
                    "total": res.get("total", len(records)),
                    "sampled": len(records),
                    "field_count": len(fields_list),
                    "fields": fields_list,
                }
                if group_field:
                    summary["group_by"] = group_field
                    summary["breakdown"] = breakdown

                if output_format == OutputFormat.json:
                    _print_json(summary, compact=compact)
                    return
                if output_format == OutputFormat.csv:
                    typer.echo(
                        format_csv(breakdown if breakdown is not None else fields_list)
                    )
                    return
                if output_format == OutputFormat.ndjson:
                    _print_ndjson(breakdown if breakdown is not None else fields_list)
                    return

                console.print(f"[bold]Resource:[/bold] {resource_id}")
                console.print(f"[bold]Total Records:[/bold] {summary['total']}")
                console.print(
                    f"[bold]Fields:[/bold] {', '.join(str(f['id']) for f in fields_list) or '-'}"
                )
                if breakdown:
                    _print_table(
                        breakdown,
                        f"Distribution by {group_field} (sampled: {len(records)})",
                    )

            except Exception as e:
                console.print(
                    Panel(
                        f"[bold red]İstatistik hatası:[/bold red] {e}",
                        title="Hata",
                        border_style="red",
                    )
                )
                raise typer.Exit(1)

    run_async(_stats())


@app.command()
def health(
    output_format: OutputFormat = typer.Option(
        OutputFormat.table, "--format", "-f", help="Output format"
    ),
    compact: bool = typer.Option(False, "--compact", help="Compact JSON output"),
    timeout: float = typer.Option(10.0, "--timeout", help="Probe timeout in seconds"),
):
    """Check upstream municipal API availability, latency, and schema drift."""

    async def _health():
        async with IzmirClient(timeout=timeout) as client:
            report = await check_api_health(client, timeout=timeout)
            payload = asdict(report)

            if output_format == OutputFormat.json:
                _print_json(payload, compact=compact)
            elif output_format == OutputFormat.csv:
                typer.echo(
                    format_csv(
                        [
                            {
                                "name": r.name,
                                "status": r.status,
                                "latency_ms": r.latency_ms,
                                "record_count": r.record_count,
                                "missing_fields": ",".join(r.missing_fields),
                                "error_code": r.error_code or "",
                            }
                            for r in report.results
                        ]
                    )
                )
            elif output_format == OutputFormat.ndjson:
                _print_ndjson(payload["results"])
            else:
                console.print(
                    f"[bold]Overall Status:[/bold] {report.overall_status} "
                    f"(healthy: {report.healthy}, degraded: {report.degraded}, unhealthy: {report.unhealthy})"
                )
                _print_table(
                    [
                        {
                            "probe": r.name,
                            "status": r.status,
                            "latency_ms": r.latency_ms,
                            "records": r.record_count
                            if r.record_count is not None
                            else "-",
                            "missing_fields": ", ".join(r.missing_fields) or "-",
                            "error": r.error_message or "-",
                        }
                        for r in report.results
                    ],
                    "API Health Check",
                )

            if report.overall_status == "unhealthy":
                raise typer.Exit(1)

    run_async(_health())


@app.command()
def completion(
    shell: str = typer.Argument(..., help="Target shell: bash, zsh, or fish"),
):
    """Generate shell completion script for izmir-data."""
    commands = "get search inspect datastore stats health completion"
    if shell == "bash":
        typer.echo(
            f"""# izmir-data bash completion
_izmir_data_completions() {{
  local cur="${{COMP_WORDS[COMP_CWORD]}}"
  if [[ ${{COMP_CWORD}} -eq 1 ]]; then
    COMPREPLY=( $(compgen -W "{commands} --help" -- "$cur") )
    return 0
  fi
}}
complete -F _izmir_data_completions izmir-data"""
        )
    elif shell == "zsh":
        typer.echo(
            """#compdef izmir-data
_izmir_data() {
  local -a commands
  commands=(
    'get:Fetch and display a dataset'
    'search:Search the CKAN dataset catalog'
    'inspect:Inspect a CKAN dataset and its resources'
    'datastore:Query records from a CKAN datastore resource'
    'stats:Summarize record counts and field distribution'
    'completion:Generate shell completion script'
  )
  _arguments '1:command:->cmd' '*::arg:->args'
  case $state in
    cmd) _describe 'command' commands ;;
  esac
}
compdef _izmir_data izmir-data"""
        )
    elif shell == "fish":
        typer.echo(
            f"""# izmir-data fish completion
complete -c izmir-data -f -n "__fish_use_subcommand" -a "{commands}"
complete -c izmir-data -n "__fish_seen_subcommand_from completion" -a "bash zsh fish" """.rstrip()
        )
    else:
        console.print(
            Panel(
                f"[bold red]Hata:[/bold red] Desteklenmeyen kabuk: '{shell}'. Desteklenen değerler: bash, zsh, fish.",
                title="Hata",
                border_style="red",
            )
        )
        raise typer.Exit(2)


if __name__ == "__main__":
    app()
