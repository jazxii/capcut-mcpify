"""UUID generation matching CapCut's format (uppercase UUID4 with hyphens)."""

import uuid


def new_id() -> str:
    """Generate a CapCut-compatible ID (uppercase UUID4)."""
    return str(uuid.uuid4()).upper()
