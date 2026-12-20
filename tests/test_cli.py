import json

import httpx
import respx
from typer.testing import CliRunner

from izmir_open_data.cli import app, format_csv

runner = CliRunner()


def test_cli_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for cmd in ("get", "search", "inspect", "datastore", "stats", "completion"):
        assert cmd in result.output


def test_cli_get_path_traversal():
    result = runner.invoke(app, ["get", "../etc/passwd"])
    assert result.exit_code != 0
    assert "Geçersiz veya güvensiz" in result.output


def test_cli_datastore_invalid_id():
    result = runner.invoke(app, ["datastore", "invalid;id"])
    assert result.exit_code != 0
    assert "Geçersiz veya güvensiz" in result.output


def test_format_csv_rfc4180():
    out = format_csv([{"a": "1,2", "b": 'x"y'}, {"a": "3", "c": 4}])
    assert out.splitlines() == ["a,b,c", '"1,2","x""y",', "3,,4"]


def test_format_csv_neutralizes_formula_injection():
    out = format_csv(
        [
            {
                "=H": "=cmd|' /C calc'!A0",
                "plus": "+1+1",
                "minus_expr": "-1+1",
                "at": "@SUM(1,2)",
                "tab": "\t=1",
                "spaced": ' =HYPERLINK("http://evil")',
                "neg_num": -12.5,
                "neg_str": "-5",
            }
        ]
    )
    lines = out.splitlines()
    assert lines[0].startswith("'=H,")
    assert "\"'=cmd|' /C calc'!A0\"" in lines[1] or "'=cmd|' /C calc'!A0" in lines[1]
    assert "'+1+1" in lines[1]
    assert "'-1+1" in lines[1]
    assert '"\'@SUM(1,2)"' in lines[1]
    assert "'\t=1" in lines[1]
    assert "' =HYPERLINK" in lines[1]
    assert ",-12.5,-5" in lines[1]


def test_format_csv_adversarial_control_bom_multiline_and_scientific():
    out = format_csv(
        [
            {
                "bom": "\ufeff=1+1",
                "vtab": "\x0b=1+1",
                "ff": "\x0c=1+1",
                "nbsp": "\u00a0=1+1",
                "leading_nl": "\n=1+1",
                "multiline_ok": "line1\nline2",
                "neg_sci": "-1.5e-3",
            }
        ]
    )
    assert "'\ufeff=1+1" in out
    assert "'\x0b=1+1" in out
    assert "'\x0c=1+1" in out
    assert "'\u00a0=1+1" in out
    assert "'\n=1+1" in out
    assert '"line1\nline2"' in out
    assert ",-1.5e-3" in out


@respx.mock
def test_cli_search_with_fq_and_json_format():
    route = respx.get("https://acikveri.bizizmir.com/api/3/action/package_search").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "result": {
                    "count": 1,
                    "results": [
                        {
                            "id": "ds-1",
                            "name": "otopark",
                            "title": "Otoparklar",
                            "num_resources": 2,
                            "organization": {"name": "ulasim"},
                        }
                    ],
                },
            },
        )
    )
    result = runner.invoke(
        app,
        [
            "search",
            "otopark",
            "--organization",
            "ulasim",
            "--tag",
            "park",
            "--sort",
            "metadata_modified desc",
            "--format",
            "json",
            "--compact",
        ],
    )
    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert payload["count"] == 1
    assert (
        route.calls[0].request.url.params["fq"] == "organization:ulasim AND tags:park"
    )
    assert route.calls[0].request.url.params["sort"] == "metadata_modified desc"


@respx.mock
def test_cli_inspect_and_stats():
    respx.get("https://acikveri.bizizmir.com/api/3/action/package_show").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "result": {
                    "id": "ds-1",
                    "name": "otopark",
                    "title": "Otopark",
                    "resources": [
                        {
                            "id": "res-1",
                            "name": "Liste",
                            "format": "CSV",
                            "url": "https://example.com/a.csv",
                            "datastore_active": True,
                        }
                    ],
                },
            },
        )
    )
    respx.get("https://acikveri.bizizmir.com/api/3/action/datastore_search").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "result": {
                    "total": 3,
                    "fields": [{"id": "ILCE", "type": "text"}],
                    "records": [
                        {"ILCE": "KONAK"},
                        {"ILCE": "KONAK"},
                        {"ILCE": "BORNOVA"},
                    ],
                },
            },
        )
    )

    inspect_res = runner.invoke(app, ["inspect", "otopark", "--format", "json"])
    assert inspect_res.exit_code == 0
    inspect_data = json.loads(inspect_res.output)
    assert inspect_data["resources"][0]["fields"][0]["id"] == "ILCE"

    stats_res = runner.invoke(
        app, ["stats", "res-1", "--by", "ILCE", "--format", "json"]
    )
    assert stats_res.exit_code == 0
    stats_data = json.loads(stats_res.output)
    assert stats_data["breakdown"] == [
        {"value": "KONAK", "count": 2},
        {"value": "BORNOVA", "count": 1},
    ]


def test_cli_completion():
    for shell in ("bash", "zsh", "fish"):
        res = runner.invoke(app, ["completion", shell])
        assert res.exit_code == 0
        assert "izmir-data" in res.output

    bad = runner.invoke(app, ["completion", "powershell"])
    assert bad.exit_code == 2
