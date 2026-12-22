from datetime import UTC, datetime

SOURCE = "attleboro-inbound"
FETCHED_AT = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
PAYLOAD = {"result": "Hello world"}
VALID_ENV = {
    "MBTA_API_KEY": "asdfasdfasdf",
    "DATABASE_URL": "postgresql://user:s3cret-pw@localhost:5432/mbta",
}
