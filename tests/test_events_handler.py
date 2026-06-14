"""Unit tests for the event resolver."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List, Optional

import pytest

from src.events_backend.resolvers import events_handler


class FakeRepository:
    """In-memory repository for resolver testing."""

    def __init__(self) -> None:
        self.items: List[Dict[str, Any]] = []
        self.last_query_args: Optional[tuple[Optional[str], Optional[str], Optional[str]]] = None

    def create_event(self, item: Dict[str, Any]) -> Dict[str, Any]:
        self.items.append(deepcopy(item))
        return item

    def get_event(self, event_id: str) -> Optional[Dict[str, Any]]:
        for item in self.items:
            if item["id"] == event_id:
                return deepcopy(item)
        return None

    def list_events(self) -> List[Dict[str, Any]]:
        return deepcopy(self.items)

    def query_events(
        self,
        event_type: Optional[str],
        start_date_from: Optional[str],
        start_date_to: Optional[str],
    ) -> List[Dict[str, Any]]:
        self.last_query_args = (event_type, start_date_from, start_date_to)
        filtered = []
        for item in self.items:
            if event_type and item["type"] != event_type:
                continue
            if start_date_from and item["startDate"] < start_date_from:
                continue
            if start_date_to and item["startDate"] > start_date_to:
                continue
            filtered.append(deepcopy(item))
        return filtered


@pytest.fixture
def repository(monkeypatch: pytest.MonkeyPatch) -> FakeRepository:
    fake_repository = FakeRepository()
    monkeypatch.setattr(events_handler, "get_repository", lambda: fake_repository)
    return fake_repository


def test_create_event_returns_persisted_event(repository: FakeRepository) -> None:
    event = events_handler.lambda_handler(
        {
            "fieldName": "createEvent",
            "arguments": {
                "input": {
                    "title": "City Marathon",
                    "description": "Annual race",
                    "type": "SPORTS",
                    "startDate": "2026-07-01T09:00:00Z",
                    "endDate": "2026-07-01T12:00:00Z",
                    "location": "Downtown",
                }
            },
        },
        None,
    )

    assert event["id"]
    assert event["createdAt"].endswith("Z")
    assert repository.list_events()[0]["title"] == "City Marathon"


def test_create_event_normalizes_offset_datetimes_to_utc(
    repository: FakeRepository,
) -> None:
    event = events_handler.lambda_handler(
        {
            "fieldName": "createEvent",
            "arguments": {
                "input": {
                    "title": "Breakfast Meetup",
                    "type": "GENERIC",
                    "startDate": "2026-07-01T10:00:00+02:00",
                    "endDate": "2026-07-01T11:30:00+02:00",
                }
            },
        },
        None,
    )

    assert event["startDate"] == "2026-07-01T08:00:00Z"
    assert event["endDate"] == "2026-07-01T09:30:00Z"


def test_create_event_rejects_invalid_dates(repository: FakeRepository) -> None:
    with pytest.raises(events_handler.ValidationError, match="endDate must be later"):
        events_handler.lambda_handler(
            {
                "fieldName": "createEvent",
                "arguments": {
                    "input": {
                        "title": "Bad Event",
                        "type": "GENERIC",
                        "startDate": "2026-07-01T12:00:00Z",
                        "endDate": "2026-07-01T12:00:00Z",
                    }
                },
            },
            None,
        )


def test_list_events_returns_start_date_order(repository: FakeRepository) -> None:
    repository.create_event(
        {
            "id": "2",
            "title": "Later",
            "type": "GENERIC",
            "startDate": "2026-08-01T10:00:00Z",
            "endDate": "2026-08-01T11:00:00Z",
            "createdAt": "2026-06-01T00:00:00Z",
            "description": None,
            "location": None,
        }
    )
    repository.create_event(
        {
            "id": "1",
            "title": "Sooner",
            "type": "SPORTS",
            "startDate": "2026-07-01T10:00:00Z",
            "endDate": "2026-07-01T11:00:00Z",
            "createdAt": "2026-06-01T00:00:00Z",
            "description": None,
            "location": None,
        }
    )

    result = events_handler.lambda_handler({"fieldName": "listEvents"}, None)

    assert [item["id"] for item in result] == ["1", "2"]


def test_query_events_by_date_filters_by_range_and_type(
    repository: FakeRepository,
) -> None:
    repository.items = [
        {
            "id": "1",
            "title": "Run",
            "type": "SPORTS",
            "startDate": "2026-07-01T10:00:00Z",
            "endDate": "2026-07-01T11:00:00Z",
            "createdAt": "2026-06-01T00:00:00Z",
            "description": None,
            "location": None,
        },
        {
            "id": "2",
            "title": "Expo",
            "type": "GENERIC",
            "startDate": "2026-07-02T10:00:00Z",
            "endDate": "2026-07-02T11:00:00Z",
            "createdAt": "2026-06-01T00:00:00Z",
            "description": None,
            "location": None,
        },
        {
            "id": "3",
            "title": "Final",
            "type": "SPORTS",
            "startDate": "2026-07-03T10:00:00Z",
            "endDate": "2026-07-03T11:00:00Z",
            "createdAt": "2026-06-01T00:00:00Z",
            "description": None,
            "location": None,
        },
    ]

    result = events_handler.lambda_handler(
        {
            "fieldName": "queryEventsByDate",
            "arguments": {
                "input": {
                    "type": "SPORTS",
                    "startDateFrom": "2026-07-02T00:00:00Z",
                    "startDateTo": "2026-07-04T00:00:00Z",
                }
            },
        },
        None,
    )

    assert [item["id"] for item in result] == ["3"]


def test_query_events_by_date_normalizes_offset_filters(
    repository: FakeRepository,
) -> None:
    repository.items = []

    events_handler.lambda_handler(
        {
            "fieldName": "queryEventsByDate",
            "arguments": {
                "input": {
                    "type": "SPORTS",
                    "startDateFrom": "2026-07-02T02:00:00+02:00",
                    "startDateTo": "2026-07-04T02:00:00+02:00",
                }
            },
        },
        None,
    )

    assert repository.last_query_args == (
        "SPORTS",
        "2026-07-02T00:00:00Z",
        "2026-07-04T00:00:00Z",
    )


def test_list_events_sorts_by_datetime_not_raw_string(
    repository: FakeRepository,
) -> None:
    repository.items = [
        {
            "id": "later-lexically",
            "title": "Offset Event",
            "type": "GENERIC",
            "startDate": "2026-07-01T10:00:00+02:00",
            "endDate": "2026-07-01T11:00:00+02:00",
            "createdAt": "2026-06-01T00:00:00Z",
            "description": None,
            "location": None,
        },
        {
            "id": "earlier-utc",
            "title": "UTC Event",
            "type": "GENERIC",
            "startDate": "2026-07-01T09:00:00Z",
            "endDate": "2026-07-01T10:00:00Z",
            "createdAt": "2026-06-01T00:00:00Z",
            "description": None,
            "location": None,
        },
    ]

    result = events_handler.lambda_handler({"fieldName": "listEvents"}, None)

    assert [item["id"] for item in result] == ["later-lexically", "earlier-utc"]


def test_get_event_returns_matching_item(repository: FakeRepository) -> None:
    repository.items = [
        {
            "id": "abc",
            "title": "Meetup",
            "type": "GENERIC",
            "startDate": "2026-07-02T10:00:00Z",
            "endDate": "2026-07-02T11:00:00Z",
            "createdAt": "2026-06-01T00:00:00Z",
            "description": None,
            "location": None,
        }
    ]

    result = events_handler.lambda_handler(
        {"fieldName": "getEvent", "arguments": {"id": "abc"}}, None
    )

    assert result is not None
    assert result["title"] == "Meetup"


def test_repository_list_events_reads_all_scan_pages() -> None:
    class FakePagedTable:
        def __init__(self) -> None:
            self.calls: List[Dict[str, Any]] = []

        def scan(self, **kwargs: Any) -> Dict[str, Any]:
            self.calls.append(kwargs)
            if "ExclusiveStartKey" not in kwargs:
                return {
                    "Items": [{"id": "1"}],
                    "LastEvaluatedKey": {"id": "1"},
                }
            return {"Items": [{"id": "2"}]}

    repository = events_handler.EventRepository(FakePagedTable())

    result = repository.list_events()

    assert [item["id"] for item in result] == ["1", "2"]


def test_repository_query_events_reads_all_query_pages() -> None:
    class FakePagedTable:
        def __init__(self) -> None:
            self.calls: List[Dict[str, Any]] = []

        def query(self, **kwargs: Any) -> Dict[str, Any]:
            self.calls.append(kwargs)
            if "ExclusiveStartKey" not in kwargs:
                return {
                    "Items": [{"id": "1", "type": "SPORTS"}],
                    "LastEvaluatedKey": {"id": "1"},
                }
            return {"Items": [{"id": "2", "type": "SPORTS"}]}

    repository = events_handler.EventRepository(FakePagedTable())

    result = repository.query_events("SPORTS", None, None)

    assert [item["id"] for item in result] == ["1", "2"]