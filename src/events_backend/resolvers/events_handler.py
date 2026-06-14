"""Lambda resolver for event management GraphQL operations."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

import boto3
from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError

MAX_TITLE_LENGTH = 255
MAX_DESCRIPTION_LENGTH = 1000
MAX_LOCATION_LENGTH = 255
TABLE_NAME_ENV = "EVENTS_TABLE_NAME"
TYPE_INDEX_NAME = "type-startDate-index"
ALLOWED_EVENT_TYPES = {"SPORTS", "GENERIC"}


class ValidationError(Exception):
    """Raised when client input fails validation."""


@dataclass
class EventRepository:
    """Persistence adapter for event records."""

    table: Any

    def create_event(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Persist an event item."""
        self.table.put_item(Item=item)
        return item

    def get_event(self, event_id: str) -> Optional[Dict[str, Any]]:
        """Load a single event by identifier."""
        response = self.table.get_item(Key={"id": event_id})
        return response.get("Item")

    def _scan_all(self, **scan_kwargs: Any) -> List[Dict[str, Any]]:
        """Return all scan results across DynamoDB pages."""
        items: List[Dict[str, Any]] = []
        response = self.table.scan(**scan_kwargs)
        items.extend(response.get("Items", []))

        while "LastEvaluatedKey" in response:
            response = self.table.scan(
                ExclusiveStartKey=response["LastEvaluatedKey"],
                **scan_kwargs,
            )
            items.extend(response.get("Items", []))

        return items

    def _query_all(self, **query_kwargs: Any) -> List[Dict[str, Any]]:
        """Return all query results across DynamoDB pages."""
        items: List[Dict[str, Any]] = []
        response = self.table.query(**query_kwargs)
        items.extend(response.get("Items", []))

        while "LastEvaluatedKey" in response:
            response = self.table.query(
                ExclusiveStartKey=response["LastEvaluatedKey"],
                **query_kwargs,
            )
            items.extend(response.get("Items", []))

        return items

    def list_events(self) -> List[Dict[str, Any]]:
        """Return all events."""
        return self._scan_all()

    def query_events(
        self,
        event_type: Optional[str],
        start_date_from: Optional[str],
        start_date_to: Optional[str],
    ) -> List[Dict[str, Any]]:
        """Query events by type and date range."""
        if event_type:
            key_condition = Key("type").eq(event_type)
            if start_date_from and start_date_to:
                key_condition = key_condition & Key("startDate").between(
                    start_date_from, start_date_to
                )
            elif start_date_from:
                key_condition = key_condition & Key("startDate").gte(start_date_from)
            elif start_date_to:
                key_condition = key_condition & Key("startDate").lte(start_date_to)

            return self._query_all(
                IndexName=TYPE_INDEX_NAME,
                KeyConditionExpression=key_condition,
            )

        filter_expression = None
        if start_date_from:
            filter_expression = Attr("startDate").gte(start_date_from)
        if start_date_to:
            upper_bound = Attr("startDate").lte(start_date_to)
            filter_expression = (
                upper_bound
                if filter_expression is None
                else filter_expression & upper_bound
            )

        scan_kwargs: Dict[str, Any] = {}
        if filter_expression is not None:
            scan_kwargs["FilterExpression"] = filter_expression

        return self._scan_all(**scan_kwargs)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_iso8601(value: str, field_name: str) -> datetime:
    try:
        normalized = value.replace("Z", "+00:00")
        return datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be a valid ISO 8601 datetime") from exc


def _normalize_iso8601(value: str, field_name: str) -> str:
    parsed = _parse_iso8601(value, field_name)
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _validate_length(value: Optional[str], field_name: str, max_length: int) -> None:
    if value is not None and len(value) > max_length:
        raise ValidationError(f"{field_name} must be {max_length} characters or fewer")


def validate_create_event_input(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and normalize event creation input."""
    for field_name in ("title", "type", "startDate", "endDate"):
        if not input_data.get(field_name):
            raise ValidationError(f"{field_name} is required")

    _validate_length(input_data.get("title"), "title", MAX_TITLE_LENGTH)
    _validate_length(
        input_data.get("description"), "description", MAX_DESCRIPTION_LENGTH
    )
    _validate_length(input_data.get("location"), "location", MAX_LOCATION_LENGTH)

    if input_data["type"] not in ALLOWED_EVENT_TYPES:
        raise ValidationError("type must be one of SPORTS or GENERIC")

    normalized_start_date = _normalize_iso8601(input_data["startDate"], "startDate")
    normalized_end_date = _normalize_iso8601(input_data["endDate"], "endDate")
    start_date = _parse_iso8601(normalized_start_date, "startDate")
    end_date = _parse_iso8601(normalized_end_date, "endDate")
    if end_date <= start_date:
        raise ValidationError("endDate must be later than startDate")

    return {
        "title": input_data["title"],
        "description": input_data.get("description"),
        "type": input_data["type"],
        "startDate": normalized_start_date,
        "endDate": normalized_end_date,
        "location": input_data.get("location"),
    }


def build_event_record(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Construct a validated event record ready for persistence."""
    validated = validate_create_event_input(input_data)
    return {
        "id": str(uuid4()),
        "createdAt": _utc_now_iso(),
        **validated,
    }


def get_repository(table_name: Optional[str] = None) -> EventRepository:
    """Create the repository using the configured DynamoDB table."""
    resolved_table_name = table_name or os.environ.get(TABLE_NAME_ENV)
    if not resolved_table_name:
        raise RuntimeError(f"{TABLE_NAME_ENV} environment variable is required")

    dynamodb = boto3.resource("dynamodb")
    table = dynamodb.Table(resolved_table_name)
    return EventRepository(table=table)


def _normalize_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(items, key=lambda item: _parse_iso8601(item["startDate"], "startDate"))


def _handle_create_event(repository: EventRepository, arguments: Dict[str, Any]) -> Dict[str, Any]:
    input_data = arguments.get("input") or {}
    event_record = build_event_record(input_data)
    return repository.create_event(event_record)


def _handle_query_events_by_date(
    repository: EventRepository, arguments: Dict[str, Any]
) -> List[Dict[str, Any]]:
    input_data = arguments.get("input") or {}
    event_type = input_data.get("type")
    start_date_from = input_data.get("startDateFrom")
    start_date_to = input_data.get("startDateTo")

    if event_type and event_type not in ALLOWED_EVENT_TYPES:
        raise ValidationError("type must be one of SPORTS or GENERIC")
    if start_date_from:
        start_date_from = _normalize_iso8601(start_date_from, "startDateFrom")
    if start_date_to:
        start_date_to = _normalize_iso8601(start_date_to, "startDateTo")
    if start_date_from and start_date_to:
        if _parse_iso8601(start_date_to, "startDateTo") < _parse_iso8601(
            start_date_from, "startDateFrom"
        ):
            raise ValidationError("startDateTo must be later than or equal to startDateFrom")

    items = repository.query_events(event_type, start_date_from, start_date_to)
    return _normalize_items(items)


def _handle_list_events(repository: EventRepository) -> List[Dict[str, Any]]:
    return _normalize_items(repository.list_events())


def _handle_get_event(repository: EventRepository, arguments: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    event_id = arguments.get("id")
    if not event_id:
        raise ValidationError("id is required")
    return repository.get_event(event_id)


def lambda_handler(event: Dict[str, Any], context: Any) -> Any:
    """Handle AppSync Lambda resolver invocations."""
    del context
    field_name = event.get("fieldName")
    arguments = event.get("arguments") or {}
    repository = get_repository()

    try:
        if field_name == "createEvent":
            return _handle_create_event(repository, arguments)
        if field_name == "listEvents":
            return _handle_list_events(repository)
        if field_name == "queryEventsByDate":
            return _handle_query_events_by_date(repository, arguments)
        if field_name == "getEvent":
            return _handle_get_event(repository, arguments)
        raise ValidationError(f"Unsupported fieldName: {field_name}")
    except ValidationError:
        raise
    except ClientError as exc:
        raise RuntimeError("DynamoDB operation failed") from exc
