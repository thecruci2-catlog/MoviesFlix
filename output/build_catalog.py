import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


RAW_BASE_URL = (
    "https://raw.githubusercontent.com/thecruci2-catlog/MoviesFlix/refs/heads/main/output"
)


def build_sample_sources() -> List[Dict[str, Any]]:
    return [
        {
            "id": "auto-movie-001",
            "title": "Big Buck Bunny (Auto Catalog)",
            "type": "movie",
            "category": "movies",
            "language": "English",
            "year": 2008,
            "poster_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c5/Big_buck_bunny_poster_big.jpg/800px-Big_buck_bunny_poster_big.jpg",
            "streams": [
                {
                    "quality": "1080p",
                    "format": "mp4",
                    "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
                    "headers": {"User-Agent": "MoviesFlix-Android/1.0"},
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
                    "url": "https://example.com/subtitles/auto-movie-001-en.vtt",
                }
            ],
        },
        {
            "id": "auto-series-001",
            "title": "Sintel Episode 1 (Auto Catalog)",
            "type": "series",
            "category": "series",
            "language": "English",
            "year": 2010,
            "poster_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8f/Sintel_poster.jpg/800px-Sintel_poster.jpg",
            "streams": [
                {
                    "quality": "720p",
                    "format": "mp4",
                    "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/Sintel.mp4",
                    "headers": {"Referer": "https://example.com/"},
                }
            ],
            "subtitles": [],
        },
        {
            "id": "auto-anime-001",
            "title": "Tears of Steel OVA (Auto Catalog)",
            "type": "anime",
            "category": "anime",
            "language": "Japanese",
            "year": 2012,
            "poster_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a7/Tears_of_Steel_poster.jpg/800px-Tears_of_Steel_poster.jpg",
            "streams": [
                {
                    "quality": "720p",
                    "format": "mp4",
                    "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/TearsOfSteel.mp4",
                    "headers": {"User-Agent": "MoviesFlix-Android/1.0"},
                }
            ],
            "subtitles": [],
        },
    ]


def normalize_item(raw: Dict[str, Any]) -> Dict[str, Any]:
    streams: List[Dict[str, Any]] = []
    for s in raw.get("streams", []):
        streams.append(
            {
                "quality": str(s.get("quality", "720p")),
                "format": str(s.get("format", "mp4")),
                "url": str(s.get("url", "")),
                "headers": dict(s.get("headers") or {}),
            }
        )

    subtitles: List[Dict[str, Any]] = []
    for sub in raw.get("subtitles", []):
        subtitles.append(
            {
                "language": str(sub.get("language", "en")),
                "label": str(sub.get("label", "English")),
                "url": str(sub.get("url", "")),
            }
        )

    return {
        "id": str(raw.get("id", "")),
        "title": str(raw.get("title", "")),
        "type": str(raw.get("type", "movie")),
        "category": str(raw.get("category", "movies")),
        "language": str(raw.get("language", "English")),
        "year": int(raw.get("year", 2026)),
        "poster_url": str(raw.get("poster_url", "")),
        "streams": streams,
        "subtitles": subtitles,
    }


def chunk_items(items: List[Dict[str, Any]], chunk_size: int = 2) -> List[List[Dict[str, Any]]]:
    safe_size = max(1, chunk_size)
    return [items[i : i + safe_size] for i in range(0, len(items), safe_size)]


def write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def generate_catalog(output_dir: Path, chunk_size: int = 2) -> None:
    now_iso = datetime.now(timezone.utc).isoformat()
    normalized_items = [normalize_item(item) for item in build_sample_sources()]

    index_payload = {
        "version": 1,
        "updated_at": now_iso,
        "items": normalized_items[:2],
    }
    write_json(output_dir / "index.json", index_payload)

    chunks = chunk_items(normalized_items, chunk_size=chunk_size)
    parts_meta: List[Dict[str, Any]] = []

    for idx, chunk in enumerate(chunks, start=1):
        filename = f"catalog_part_{idx}.json"
        part_payload = {
            "part": idx,
            "version": 1,
            "updated_at": now_iso,
            "items": chunk,
        }
        write_json(output_dir / filename, part_payload)
        parts_meta.append(
            {
                "part": idx,
                "title": f"Catalog Part {idx}",
                "url": f"{RAW_BASE_URL}/{filename}",
            }
        )

    manifest_payload = {
        "catalog_name": "MoviesFlix Catalog",
        "package_name": "com.moviesflix.app",
        "version": 1,
        "updated_at": now_iso,
        "default_index_url": f"{RAW_BASE_URL}/index.json",
        "parts": parts_meta,
    }
    write_json(output_dir / "catalog_manifest.json", manifest_payload)


if __name__ == "__main__":
    script_dir = Path(__file__).resolve().parent
    generate_catalog(output_dir=script_dir, chunk_size=2)
    print(f"Generated catalog files in {script_dir}")
