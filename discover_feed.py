import os
import json
import urllib.request
import urllib.parse
from functools import lru_cache
from time import time

STYLES = {
    "all": "women fashion street style outfit",
    "korean": "Korean women fashion outfit",
    "minimalist": "minimalist women fashion outfit",
    "streetwear": "women streetwear outfit",
    "old-money": "elegant classic women fashion",
    "casual": "casual women outfit",
    "date-night": "women evening outfit",
    "athleisure": "women athleisure outfit",
    "winter": "women winter fashion outfit",
    "summer": "women summer fashion outfit",
}

@lru_cache(maxsize=128)
def _fetch(query, page, cache_window):
    key = os.environ.get("UNSPLASH_ACCESS_KEY")
    if not key:
        raise RuntimeError("Unsplash key is missing.")

    params = urllib.parse.urlencode({
        "query": query,
        "page": page,
        "per_page": 12,
        "orientation": "portrait",
        "content_filter": "high",
    })

    req = urllib.request.Request(
        "https://api.unsplash.com/search/photos?" + params,
        headers={"Authorization": "Client-ID " + key}
    )

    with urllib.request.urlopen(req, timeout=15) as response:
        data = json.load(response)

    return {
        "page": page,
        "has_more": page < data["total_pages"],
        "photos": [
            {
                "id": photo["id"],
                "image": photo["urls"]["regular"],
                "description": photo.get("alt_description")
                    or "Fashion inspiration",
                "photographer": photo["user"]["name"],
                "profile": photo["user"]["links"]["html"],
                "source": photo["links"]["html"],
            }
            for photo in data["results"]
        ],
    }

def get_photos(style="all", page=1, search=""):
    query = search.strip()[:100] or STYLES.get(
        style, STYLES["all"]
    )
    return _fetch(query, max(1, page), int(time() // 600))
