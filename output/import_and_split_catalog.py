import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.request import Request, urlopen


def fetch_source_records(source_url: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Fetches raw media records from an external JSON feed URL if provided,
    or falls back to structured sample entries modeled after MovieBox-Tui stream metadata.
    """
    if source_url:
        req = Request(
            source_url,
            headers={
                "User-Agent": "MoviesFlix-Catalog-Importer/1.0",
                "Accept": "application/json",
            },
        )
        with urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if isinstance(payload, dict) and isinstance(payload.get("items"), list):
            return payload["items"]
        if isinstance(payload, list):
            return payload
        raise ValueError("Source JSON must be a list or an object containing an 'items' list.")

    return [
        {
            "id": "imported-movie-001",
            "title": "Orbital Drift (Imported 1080p)",
            "type": "movie",
            "category": "movies",
            "language": "English",
            "year": 2026,
            "poster_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c5/Big_buck_bunny_poster_big.jpg/800px-Big_buck_bunny_poster_big.jpg",
            "streams": [
                {
                    "quality": "1080p",
                    "format": "mp4",
                    "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
                    "headers": {
                        "User-Agent": "MoviesFlix-Android/1.0"
                    },
                },
                {
                    "quality": "720p",
                    "format": "mp4",
                    "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBlender.mp4",
                    "headers": {},
                },
            ],
            "subtitles": [
                {
                    "language": "en",
                    "label": "English",
                    "url": "https://example.com/subtitles/imported-movie-001-en.vtt",
                }
            ],
        },
        {
            "id": "imported-series-001",
            "title": "Crimson Signal Ep. 1 (Imported)",
            "type": "series",
            "category": "series",
            "language": "Hindi",
            "year": 2026,
            "poster_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8f/Sintel_poster.jpg/800px-Sintel_poster.jpg",
            "streams": [
                {
                    "quality": "720p",
                    "format": "mp4",
                    "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/Sintel.mp4",
                    "headers": {
                        "Referer": "https://example.com/"
                    },
                }
            ],
            "subtitles": [],
        },
    ]


def normalize_media_item(raw: Dict[str, Any], index: int) -> Dict[str, Any]:
    raw_streams = raw.get("streams") if isinstance(raw.get("streams"), list) else []
    streams: List[Dict[str, Any]] = []
    for stream in raw_streams:
        if not isinstance(stream, dict):
            continue
        url = str(stream.get("url") or "").strip()
        if not url:
            continue
        headers = stream.get("headers") if isinstance(stream.get("headers"), dict) else {}
        clean_headers = {str(k): str(v) for k, v in headers.items() if k and v is not None}
        streams.append(
            {
                "quality": str(stream.get("quality") or "720p"),
                "format": str(stream.get("format") or "mp4"),
                "url": url,
                "headers": clean_headers,
            }
        )

    raw_subs = raw.get("subtitles") if isinstance(raw.get("subtitles"), list) else []
    subtitles: List[Dict[str, Any]] = []
    for sub in raw_subs:
        if not isinstance(sub, dict):
            continue
        sub_url = str(sub.get("url") or "").strip()
        if not sub_url:
            continue
        subtitles.append(
            {
                "language": str(sub.get("language") or "en"),
                "label": str(sub.get("label") or "English"),
                "url": sub_url,
            }
        )

    return {
        "id": str(raw.get("id") or f"part-item-{index}"),
        "title": str(raw.get("title") or f"Untitled Media {index}"),
        "type": str(raw.get("type") or "movie"),
        "category": str(raw.get("category") or "movies"),
        "language": str(raw.get("language") or "English"),
        "year": int(raw.get("year") or 2026),
        "poster_url": str(raw.get("poster_url") or ""),
        "streams": streams,
        "subtitles": subtitles,
    }


def find_next_part_number(output_dir: Path) -> int:
    highest = 0
    for path in output_dir.glob("catalog_part_*.json"):
        stem = path.stem  # e.g. catalog_part_7
        suffix = stem.removeprefix("catalog_part_")
        if suffix.isdigit():
            highest = max(highest, int(suffix))
    return highest + 1


def create_next_catalog_parts(
    output_dir: Path,
    items_per_part: int = 3,
    source_url: Optional[str] = None,
) -> List[Path]:
    """
    Creates ONLY new catalog_part_X.json files starting after existing catalog_part_N.json files.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_records = fetch_source_records(source_url=source_url)
    normalized = [
        normalize_media_item(record, idx)
        for idx, record in enumerate(raw_records, start=1)
        if isinstance(record, dict)
    ]

    safe_size = max(1, items_per_part)
    chunks = [normalized[i : i + safe_size] for i in range(0, len(normalized), safe_size)]
    next_part_num = find_next_part_number(output_dir)
    now_iso = datetime.now(timezone.utc).isoformat()

    created_files: List[Path] = []
    for offset, chunk in enumerate(chunks):
        part_number = next_part_num + offset
        target_file = output_dir / f"catalog_part_{part_number}.json"
        part_payload = {
            "part": part_number,
            "version": 1,
            "updated_at": now_iso,
            "items": chunk,
        }
        target_file.write_text(
            json.dumps(part_payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        created_files.append(target_file)

    return created_files


if __name__ == "__main__":
    script_dir = Path(__file__).resolve().parent
    # Set source_url="https://..." if importing from an external JSON feed URL
    written = create_next_catalog_parts(
        output_dir=script_dir,
        items_per_part=3,
        source_url=None,
    )
    for file_path in written:
        print(f"Created {file_path.name}")
