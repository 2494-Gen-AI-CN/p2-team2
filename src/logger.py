import json
from datetime import datetime, timezone
from pathlib import Path

from src.masking import mask

LOG_PATH = Path(__file__).resolve().parents[1] /"logs"/"requests.jsonl"

def log_request(
        request_id:str,
        message:str,
        route: str | None,
        retrieved_ids: list[str],
        outcome: str | None,
) -> None:
    """Append one masked request reqord as a JSON line"""
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "request_id": request_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "message":mask(message),
        "route": route,
        "retrieved_documents": retrieved_ids,
        "outcome":outcome,
    }

    with LOG_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record)+ "\n")

        