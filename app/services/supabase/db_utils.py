from ...core.errors import NotFoundError

def row_to_dict(row):
    """Convert asyncpg row to dict safely."""
    return dict(row) if row else None

def format_datetime_fields(record, fields):
    """Format specified fields as ISO date strings."""
    for field in fields:
        if record.get(field):
            record[field] = record[field].isoformat()
    return record

def handle_not_found(record, message):
    """Raise NotFoundError if record is missing."""
    if not record:
        raise NotFoundError(message)
    return record
