import uuid
from datetime import datetime, timezone


def generate_uuid() -> str:
    """Generate a unique string identifier."""
    return str(uuid.uuid4())


def current_iso_timestamp() -> str:
    """Return current UTC timestamp formatted as ISO string."""
    return datetime.now(timezone.utc).isoformat()


def format_bytes(size: int) -> str:
    """Format byte size into human readable string (KB, MB, GB)."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if abs(size) < 1024.0:
            return f"{size:3.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} PB"
