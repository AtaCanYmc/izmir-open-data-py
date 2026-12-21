import asyncio
import csv
from contextlib import aclosing, asynccontextmanager
from unittest.mock import Mock, patch

import httpx
import pytest

from izmir_open_data import (
    APIError,
    IzmirClient,
    NetworkError,
    ParsingError,
    TimeoutError,
    parse_csv_records,
    stream_csv_rows,
)

CSV_URL = "https://openfiles.izmir.bel.tr/data.csv"
REDIRECT_URL = "https://acikveri.bizizmir.com/data.csv"


class ChunkStream(httpx.AsyncByteStream):
    def __init__(self, chunks, *, error=None, waiting=None):
        self.chunks = chunks
        self.error = error
        self.waiting = waiting
        self.read_count = 0
        self.closed = False

    async def __aiter__(self):
        for chunk in self.chunks:
            self.read_count += 1
            yield chunk
        if self.waiting is not None:
            self.waiting.set()
            await asyncio.Event().wait()
        if self.error is not None:
            raise self.error

    async def aclose(self):
        self.closed = True


@asynccontextmanager
async def csv_client(handler):
    async with (
        IzmirClient(timeout=4.0, retry=True) as client,
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client,
    ):
        with patch.object(client, "_client", http_client):
            yield client


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
@pytest.mark.parametrize("chunk_size", [1, 7, 4096])
async def test_stream_csv_multiline_records(newline, chunk_size):
    payload = newline.join(
        [
            '\ufeffID;"AD',
            'SOYAD";CODE;__proto__',
            '1;"Önce',
            "",
            'sonra; ""alıntı""";001;bad',
            "",
            '2;literal "quote";002;bad',
            '3;"a\u2028b";003;bad',
        ]
    )
    data = payload.encode("utf-8")
    body = ChunkStream(
        [data[i : i + chunk_size] for i in range(0, len(data), chunk_size)]
    )
    async with csv_client(lambda request: httpx.Response(200, stream=body)) as client:
        rows = [
            row
            async for row in stream_csv_rows(client, CSV_URL, string_columns=["CODE"])
        ]

    assert rows == parse_csv_records(payload, string_columns=["CODE"])
    assert rows == [
        {
            "ID": 1,
            f"AD{newline}SOYAD": f'Önce{newline}{newline}sonra; "alıntı"',
            "CODE": "001",
        },
        {"ID": 2, f"AD{newline}SOYAD": 'literal "quote"', "CODE": "002"},
        {"ID": 3, f"AD{newline}SOYAD": "a\u2028b", "CODE": "003"},
    ]
    assert body.closed


async def test_stream_csv_custom_delimiter_and_string_values():
    body = ChunkStream([b"ID,AD\r", b'\n001,"a,', b'b\r\nc"\r', b"002,last"])
    async with csv_client(lambda request: httpx.Response(200, stream=body)) as client:
        rows = [
            row
            async for row in stream_csv_rows(
                client, CSV_URL, delimiter=",", parse_numbers=False
            )
        ]
    assert rows == [{"ID": "001", "AD": "a,b\r\nc"}, {"ID": "002", "AD": "last"}]


@pytest.mark.parametrize("chunks", [[], [b"\xef\xbb\xbf"], [b"\nID;AD\r\n"]])
async def test_stream_csv_empty_or_header_only(chunks):
    body = ChunkStream(chunks)
    async with csv_client(lambda request: httpx.Response(200, stream=body)) as client:
        assert [row async for row in stream_csv_rows(client, CSV_URL)] == []
    assert body.closed


async def test_stream_csv_bom_after_leading_blank_lines():
    body = ChunkStream([b"\n\r", b'\n\xef\xbb\xbf"ID";AD\r\n1;one'])
    async with csv_client(lambda request: httpx.Response(200, stream=body)) as client:
        assert [row async for row in stream_csv_rows(client, CSV_URL)] == [
            {"ID": 1, "AD": "one"}
        ]


@pytest.mark.parametrize("max_rows", [0, -1])
async def test_stream_csv_nonpositive_limit_makes_no_requests(max_rows):
    handler = Mock(return_value=httpx.Response(200, text="ID;AD\n1;one\n"))
    async with csv_client(handler) as client:
        rows = [
            row async for row in stream_csv_rows(client, CSV_URL, max_rows=max_rows)
        ]
    assert rows == []
    handler.assert_not_called()


@pytest.mark.parametrize("max_rows", [1, 2])
async def test_stream_csv_counts_logical_records_and_stops_reading(max_rows):
    body = ChunkStream(
        [b'ID;AD\r\n1;"first\r\n', b'line"\r\n', b"2;second\r\n", b"3;third\r\n"]
    )
    async with csv_client(lambda request: httpx.Response(200, stream=body)) as client:
        rows = [
            row async for row in stream_csv_rows(client, CSV_URL, max_rows=max_rows)
        ]
    assert (
        rows == [{"ID": 1, "AD": "first\r\nline"}, {"ID": 2, "AD": "second"}][:max_rows]
    )
    assert body.read_count == max_rows + 1
    assert body.closed


@pytest.mark.parametrize(
    "chunks", [[b'ID;"AD\n'], [b'ID;AD\n1;"unterminated\n', b"still quoted"]]
)
async def test_stream_csv_unterminated_record_raises_parsing_error(chunks):
    body = ChunkStream(chunks)
    async with csv_client(lambda request: httpx.Response(200, stream=body)) as client:
        with pytest.raises(ParsingError) as exc_info:
            _ = [row async for row in stream_csv_rows(client, CSV_URL)]
    assert exc_info.value.url == CSV_URL
    assert isinstance(exc_info.value.__cause__, csv.Error)
    assert body.closed


async def test_stream_csv_parser_error_is_wrapped():
    body = ChunkStream([b"ID;AD\n1;", b"x" * (csv.field_size_limit() + 1), b"\n"])
    async with csv_client(lambda request: httpx.Response(200, stream=body)) as client:
        with pytest.raises(ParsingError) as exc_info:
            _ = [row async for row in stream_csv_rows(client, CSV_URL)]
    assert isinstance(exc_info.value.__cause__, csv.Error)
    assert exc_info.value.url == CSV_URL
    assert body.closed


async def test_stream_csv_malformed_eof_after_valid_record():
    body = ChunkStream([b'ID;AD\n1;one\n2;"unfinished\n'])
    async with csv_client(lambda request: httpx.Response(200, stream=body)) as client:
        async with aclosing(stream_csv_rows(client, CSV_URL)) as rows:
            assert await anext(rows) == {"ID": 1, "AD": "one"}
            with pytest.raises(ParsingError):
                await anext(rows)
    assert body.closed


@pytest.mark.parametrize(
    ("error_type", "expected_error", "during_read", "timeout"),
    [
        (httpx.ConnectTimeout, TimeoutError, False, None),
        (httpx.ConnectError, NetworkError, False, None),
        (httpx.ReadTimeout, TimeoutError, True, 1.25),
        (httpx.ReadError, NetworkError, True, None),
        (httpx.RemoteProtocolError, NetworkError, True, None),
    ],
)
async def test_stream_csv_transport_errors(
    error_type, expected_error, during_read, timeout
):
    error = error_type("transport failure")
    body = ChunkStream([b"ID;AD\n1;one\n"], error=error)
    calls = []

    def handler(request):
        calls.append(str(request.url))
        if str(request.url) == CSV_URL:
            return httpx.Response(302, headers={"Location": REDIRECT_URL})
        if not during_read:
            raise error
        return httpx.Response(200, stream=body)

    async with csv_client(handler) as client:
        async with aclosing(stream_csv_rows(client, CSV_URL, timeout=timeout)) as rows:
            if during_read:
                assert await anext(rows) == {"ID": 1, "AD": "one"}
            with pytest.raises(expected_error) as exc_info:
                await anext(rows)

    assert exc_info.value.url == REDIRECT_URL
    assert exc_info.value.__cause__ is error
    if expected_error is TimeoutError:
        assert exc_info.value.timeout_ms == (4.0 if timeout is None else timeout) * 1000
    if during_read:
        assert body.closed
    assert calls == [CSV_URL, REDIRECT_URL]


async def test_stream_csv_http_error_preserves_retry_after():
    body = ChunkStream([b"error"])
    handler = Mock(
        return_value=httpx.Response(429, headers={"Retry-After": "2"}, stream=body)
    )
    async with csv_client(handler) as client:
        with pytest.raises(APIError) as exc_info:
            _ = [row async for row in stream_csv_rows(client, CSV_URL)]
    assert exc_info.value.status_code == 429
    assert exc_info.value.retry_after_ms == 2000
    assert exc_info.value.url == CSV_URL
    assert body.closed
    assert body.read_count == 0
    handler.assert_called_once()


async def test_stream_csv_cancellation_closes_response():
    waiting = asyncio.Event()
    body = ChunkStream([b'ID;AD\n1;one\n2;"partial\n'], waiting=waiting)
    async with csv_client(lambda request: httpx.Response(200, stream=body)) as client:
        async with aclosing(stream_csv_rows(client, CSV_URL)) as rows:
            assert await anext(rows) == {"ID": 1, "AD": "one"}
            task = asyncio.create_task(anext(rows))
            try:
                await asyncio.wait_for(waiting.wait(), timeout=1)
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
                assert body.closed
            finally:
                if not task.done():
                    task.cancel()
                    with pytest.raises(asyncio.CancelledError):
                        await task


async def test_stream_csv_explicit_close_stops_reading():
    body = ChunkStream([b"ID;AD\n1;one\n", b"2;two\n"])
    async with csv_client(lambda request: httpx.Response(200, stream=body)) as client:
        async with aclosing(stream_csv_rows(client, CSV_URL)) as rows:
            async for row in rows:
                assert row == {"ID": 1, "AD": "one"}
                break
        assert body.closed
        assert body.read_count == 1
