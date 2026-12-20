import json
import re
from pathlib import Path

import httpx
import pytest
import respx

from izmir_open_data import APIError, IzmirClient

CONTRACT_PATH = (
    Path(__file__).resolve().parent.parent / "specs" / "api-contract.v1.json"
)


def _camel_to_snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def _load_contract() -> dict:
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def test_contract_base_urls_and_error_semantics():
    contract = _load_contract()
    client = IzmirClient()
    assert client.base_url == contract["baseUrls"]["openapi"]
    assert client.ckan_base_url == contract["baseUrls"]["ckan"]
    assert client.ckan_dump_base_url == contract["baseUrls"]["ckanDump"]

    for status in contract["errorSemantics"]["nonRetryableClientStatuses"]:
        assert APIError("err", status).retryable is False
    for status in contract["errorSemantics"]["retryableStatuses"]:
        assert APIError("err", status).retryable is True


@pytest.mark.asyncio
async def test_contract_security_vectors():
    contract = _load_contract()
    async with IzmirClient() as client:
        for bad_path in contract["securityVectors"]["rejectedPaths"]:
            with pytest.raises(ValueError):
                await client.get(bad_path)
        for bad_action in contract["securityVectors"]["rejectedCkanActions"]:
            with pytest.raises(ValueError):
                await client.get_ckan(bad_action)


@pytest.mark.asyncio
@respx.mock
async def test_contract_endpoints_parity():
    contract = _load_contract()
    async with IzmirClient() as client:
        for ep in contract["endpoints"]:
            base = (
                contract["baseUrls"]["ckan"]
                if ep["transport"] == "ckan"
                else contract["baseUrls"]["openapi"]
            )
            full_url = f"{base.rstrip('/')}/{ep['expectedPath'].lstrip('/')}"
            route = respx.get(full_url).mock(
                return_value=httpx.Response(200, json=ep["fixture"])
            )

            ns = getattr(client, ep["namespace"])
            py_method = getattr(ns, _camel_to_snake(ep["method"]))
            args = ep.get("args", [])

            if (
                ep["transport"] == "ckan"
                and len(args) == 2
                and isinstance(args[1], dict)
            ):
                result = await py_method(args[0], **args[1])
            else:
                result = await py_method(*args)

            assert route.called, f"Route not called for {ep['id']}"
            if "expectedQuery" in ep:
                actual_params = dict(route.calls[0].request.url.params)
                for key, expected_val in ep["expectedQuery"].items():
                    if key == "filters":
                        assert json.loads(actual_params[key]) == json.loads(
                            expected_val
                        )
                    else:
                        assert actual_params[key] == expected_val

            sample = result[0] if isinstance(result, list) else result
            if hasattr(sample, "model_dump"):
                sample = sample.model_dump()
            for req_field in ep["requiredFields"]:
                assert req_field in sample, f"Missing {req_field} in {ep['id']}"
