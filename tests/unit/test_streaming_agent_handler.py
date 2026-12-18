"""
Unit tests for the streaming agent Lambda.

The streaming agent must only serve connections that passed authentication on the
$connect route, which is recorded in the connections table. These tests cover the
defense in depth check that fails closed.
"""
import importlib.util
import json
import os
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

HANDLER_PATH = (
    Path(__file__).resolve().parents[2] / "lambda" / "streaming_agent" / "handler.py"
)


def _load_handler(table_name="test-connections", item=None, get_item_error=None):
    """Load handler.py fresh with a stubbed agent module and mocked DynamoDB."""
    agent_stub = types.ModuleType("agent")
    agent_stub.stream_agent_response = MagicMock(return_value=iter(["hello", " world"]))

    table = MagicMock()
    if get_item_error:
        table.get_item.side_effect = get_item_error
    else:
        table.get_item.return_value = {"Item": item} if item is not None else {}
    resource = MagicMock()
    resource.Table.return_value = table

    env = {"AWS_DEFAULT_REGION": "us-east-1"}
    if table_name:
        env["CONNECTIONS_TABLE_NAME"] = table_name
    with patch.dict(os.environ, env, clear=False):
        if not table_name:
            os.environ.pop("CONNECTIONS_TABLE_NAME", None)
        with patch.dict(sys.modules, {"agent": agent_stub}):
            with patch("boto3.resource", return_value=resource):
                spec = importlib.util.spec_from_file_location("sa_handler_under_test", HANDLER_PATH)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
    module.send_to_connection = MagicMock()
    # The handler creates its table lazily, so inject the mock table directly
    module._connections_table = table
    return module, table, agent_stub


def _event(connection_id="conn-1", message="hi"):
    return {
        "requestContext": {
            "routeKey": "$default",
            "connectionId": connection_id,
            "domainName": "abc.execute-api.us-east-1.amazonaws.com",
            "stage": "prod",
        },
        "body": json.dumps({"message": message}),
    }


@pytest.mark.unit
def test_authenticated_connection_is_served():
    module, table, agent = _load_handler(item={"connectionId": "conn-1", "userId": "user-1"})
    resp = module.lambda_handler(_event(), None)
    assert resp["statusCode"] == 200
    table.get_item.assert_called_once_with(Key={"connectionId": "conn-1"}, ConsistentRead=True)
    agent.stream_agent_response.assert_called_once_with("hi")


@pytest.mark.unit
def test_unknown_connection_is_rejected():
    module, table, agent = _load_handler(item=None)
    resp = module.lambda_handler(_event(), None)
    assert resp["statusCode"] == 401
    agent.stream_agent_response.assert_not_called()


@pytest.mark.unit
@pytest.mark.parametrize("user_id", ["", None, "temp-user"])
def test_connection_without_a_verified_user_is_rejected(user_id):
    item = {"connectionId": "conn-1"}
    if user_id is not None:
        item["userId"] = user_id
    module, table, agent = _load_handler(item=item)
    resp = module.lambda_handler(_event(), None)
    assert resp["statusCode"] == 401
    agent.stream_agent_response.assert_not_called()


@pytest.mark.unit
def test_missing_connection_id_is_rejected():
    module, table, agent = _load_handler(item={"connectionId": "conn-1", "userId": "user-1"})
    event = _event()
    event["requestContext"].pop("connectionId")
    resp = module.lambda_handler(event, None)
    assert resp["statusCode"] == 401
    agent.stream_agent_response.assert_not_called()


@pytest.mark.unit
def test_fails_closed_when_table_name_not_configured():
    module, table, agent = _load_handler(table_name=None, item={"userId": "user-1"})
    resp = module.lambda_handler(_event(), None)
    assert resp["statusCode"] == 401
    agent.stream_agent_response.assert_not_called()


@pytest.mark.unit
def test_fails_closed_when_dynamodb_errors():
    module, table, agent = _load_handler(get_item_error=RuntimeError("boom"))
    resp = module.lambda_handler(_event(), None)
    assert resp["statusCode"] == 401
    agent.stream_agent_response.assert_not_called()
