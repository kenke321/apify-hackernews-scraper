from __future__ import annotations

import asyncio
import html
import re
from typing import Any

import httpx
from apify import Actor

ALGOLIA_BASE = "https://hn.algolia.com/api/v1"
HTML_TAG_RE = re.compile(r"<[^>]+>")


def strip_html(raw: str) -> str:
    if not raw:
        return ""
    text = re.sub(r"<p>", "\n\n", raw, flags=re.I)
    text = HTML_TAG_RE.sub("", text)
    return html.unescape(text).strip()


async def safe_charge(event_name: str, count: int) -> None:
    if count <= 0:
        return
    try:
        if hasattr(Actor, "charge"):
            await Actor.charge(event_name=event_name, count=count)
    except Exception as exc:
        Actor.log.debug(f"PPE charge skipped/local mode ({event_name} x{count}): {exc}")


async def main() -> None:
    async with Actor:
        actor_input = await Actor.get_input() or {}

        queries = [
            str(q).strip() for q in (actor_input.get("queries") or []) if str(q).strip()
        ]
        if not queries:
            queries = [""]
        content_type = str(actor_input.get("contentType") or "story")
        sort_by = str(actor_input.get("sortBy") or "date")
        min_points = max(0, int(actor_input.get("minPoints") or 0))
        max_items = max(1, min(5000, int(actor_input.get("maxItems") or 30)))

        endpoint = f"{ALGOLIA_BASE}/search_by_date" if sort_by == "date" else f"{ALGOLIA_BASE}/search"
        seen_ids: set[str] = set()
        total_pushed = 0

        async with httpx.AsyncClient(timeout=20.0) as client:
            for q in queries:
                if total_pushed >= max_items:
                    break
                page = 0
                while total_pushed < max_items and page < 20:
                    params: dict[str, Any] = {
                        "query": q,
                        "tags": content_type,
                        "hitsPerPage": min(100, max_items - total_pushed),
                        "page": page,
                    }
                    if min_points > 0 and content_type != "comment":
                        params["numericFilters"] = f"points>={min_points}"

                    try:
                        resp = await client.get(endpoint, params=params)
                        if resp.status_code != 200:
                            break
                        data = resp.json()
                    except Exception as exc:
                        Actor.log.warning(f"HN Algolia request failed: {exc}")
                        break

                    hits = data.get("hits") or []
                    if not hits:
                        break

                    batch: list[dict[str, Any]] = []
                    for h in hits:
                        oid = str(h.get("objectID") or "")
                        if not oid or oid in seen_ids:
                            continue
                        seen_ids.add(oid)
                        title = str(h.get("title") or h.get("story_title") or "").strip()
                        body = strip_html(str(h.get("story_text") or h.get("comment_text") or ""))
                        hn_url = f"https://news.ycombinator.com/item?id={oid}"
                        target_url = str(h.get("url") or h.get("story_url") or hn_url)
                        points = int(h.get("points") or 0)
                        num_comments = int(h.get("num_comments") or 0)
                        author = str(h.get("author") or "")
                        created_at = str(h.get("created_at") or "")

                        item = {
                            "objectId": oid,
                            "contentType": content_type,
                            "title": title,
                            "text": body,
                            "author": author,
                            "points": points,
                            "numComments": num_comments,
                            "createdAt": created_at,
                            "url": target_url,
                            "hnUrl": hn_url,
                            "matchedQuery": q or content_type,
                            "markdown": (
                                f"# {title or 'Hacker News Comment'}\n"
                                f"- **Author:** {author} | **Points:** {points} | **Comments:** {num_comments}\n"
                                f"- **Date:** {created_at} | **Link:** {target_url} | **HN:** {hn_url}\n\n"
                                f"{body}"
                            ).strip(),
                        }
                        batch.append(item)
                        total_pushed += 1
                        if total_pushed >= max_items:
                            break

                    if batch:
                        await Actor.push_data(batch)
                        await safe_charge("result", len(batch))
                        Actor.log.info(f"Pushed {len(batch)} HN items (total={total_pushed}/{max_items})")

                    nb_pages = int(data.get("nbPages") or 0)
                    page += 1
                    if page >= nb_pages:
                        break
                    await asyncio.sleep(0.2)

        Actor.log.info(f"Done! Total Hacker News items extracted: {total_pushed}")
