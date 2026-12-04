import base64
import io
import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from PIL import Image
from pydantic import SecretStr

from core.config import Settings
from core.container import build_image_extractor
from core.modules.evidence import (
    ClaudeImageDataExtractor,
    DocumentType,
    ImageExtractionError,
    OpenAICompatibleImageDataExtractor,
    UnconfiguredImageDataExtractor,
)
from core.modules.evidence.infrastructure.adapters.claude_extractor import OUTPUT_SCHEMA

BASE_URL = "https://gateway.test/v1"

PAYLOAD = {
    "document_type": "sales_notebook",
    "document_date": "2026-01-05",
    "currency": "s/",
    "total": 25.0,
    "confidence": "high",
    "warnings": [],
    "entries": [
        {
            "description": "Venta de pan",
            "amount": 25.0,
            "movement": "income",
            "entry_date": None,
            "quantity": None,
            "unit_price": None,
        }
    ],
}


def png(width: int, height: int) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(out, format="PNG")
    return out.getvalue()


def completion(
    *, arguments: str | None = None, content: str | None = None, finish: str = "tool_calls"
) -> dict[str, Any]:
    message: dict[str, Any] = {"role": "assistant", "content": content}
    if arguments is not None:
        message["tool_calls"] = [
            {
                "id": "call_1",
                "type": "function",
                "function": {"name": "record_document", "arguments": arguments},
            }
        ]
    return {"choices": [{"message": message, "finish_reason": finish}]}


def extractor(
    handler: Callable[[httpx.Request], httpx.Response],
) -> OpenAICompatibleImageDataExtractor:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return OpenAICompatibleImageDataExtractor(
        base_url=BASE_URL + "/", api_key="sk-gw", model="claude-sonnet-5-5", client=client
    )


async def test_extract_sends_the_image_and_the_schema_as_a_tool() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=completion(arguments=json.dumps(PAYLOAD)))

    data = await extractor(handler).extract(png(800, 600), "image/png")

    (request,) = requests
    assert str(request.url) == f"{BASE_URL}/chat/completions"
    assert request.headers["authorization"] == "Bearer sk-gw"
    body = json.loads(request.content)
    assert body["model"] == "claude-sonnet-5-5"
    (tool,) = body["tools"]
    assert tool["function"]["name"] == "record_document"
    assert tool["function"]["parameters"] == OUTPUT_SCHEMA
    assert body["tool_choice"] == "auto"
    image = body["messages"][1]["content"][0]["image_url"]["url"]
    prefix = "data:image/jpeg;base64,"
    assert image.startswith(prefix)
    assert base64.b64decode(image.removeprefix(prefix))[:2] == b"\xff\xd8"

    assert data.document_type is DocumentType.SALES_NOTEBOOK
    assert data.currency == "PEN"
    assert len(data.entries) == 1


async def test_json_written_as_text_is_accepted() -> None:
    fenced = "```json\n" + json.dumps(PAYLOAD) + "\n```"
    data = await extractor(
        lambda _: httpx.Response(200, json=completion(content=fenced, finish="stop"))
    ).extract(png(10, 10), "image/png")
    assert data.document_type is DocumentType.SALES_NOTEBOOK


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (completion(content=None, finish="content_filter"), "declined"),
        (completion(arguments="{", finish="length"), "too many lines"),
        (completion(content=None, finish="stop"), "no data"),
        (completion(content="No puedo leerlo", finish="stop"), "unexpected shape"),
        (completion(arguments='{"document_type": "boleta"}'), "unexpected shape"),
        ({"choices": []}, "no data"),
    ],
)
async def test_unusable_replies_become_extraction_errors(
    body: dict[str, Any], message: str
) -> None:
    with pytest.raises(ImageExtractionError, match=message):
        await extractor(lambda _: httpx.Response(200, json=body)).extract(png(10, 10), "image/png")


@pytest.mark.parametrize(
    ("status", "message"),
    [(401, "API key was rejected"), (429, "rate limited"), (502, r"failed \(502\)")],
)
async def test_http_errors_become_extraction_errors(status: int, message: str) -> None:
    with pytest.raises(ImageExtractionError, match=message):
        await extractor(lambda _: httpx.Response(status, json={"error": "x"})).extract(
            png(10, 10), "image/png"
        )


async def test_network_errors_become_extraction_errors() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    with pytest.raises(ImageExtractionError, match="Could not reach"):
        await extractor(handler).extract(png(10, 10), "image/png")


def test_a_gateway_url_and_key_select_the_openai_compatible_adapter() -> None:
    gateway = Settings(
        _env_file=None,
        image_extraction_base_url=BASE_URL,
        image_extraction_api_key=SecretStr("sk-gw"),
        anthropic_api_key=SecretStr("sk-ant"),
    )
    assert isinstance(build_image_extractor(gateway), OpenAICompatibleImageDataExtractor)
    # Without the gateway key, the Anthropic key still selects Claude.
    claude = Settings(
        _env_file=None, image_extraction_base_url=BASE_URL, anthropic_api_key=SecretStr("sk-ant")
    )
    assert isinstance(build_image_extractor(claude), ClaudeImageDataExtractor)
    blank = Settings(
        _env_file=None, image_extraction_base_url=BASE_URL, image_extraction_api_key=SecretStr("  ")
    )
    assert isinstance(build_image_extractor(blank), UnconfiguredImageDataExtractor)
