"""키워드 수집 에이전트 (Trend Collector Agent)

RSS 피드를 통해 최근 1주일 내 AI 관련 뉴스 헤드라인을 모아
초안 작성 에이전트가 참고할 '이번 주 트렌드 후보' 목록을 만든다.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import feedparser

FEEDS = [
    ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("VentureBeat AI", "https://venturebeat.com/category/ai/feed/"),
    ("MIT Technology Review AI", "https://www.technologyreview.com/topic/artificial-intelligence/feed"),
    ("The Verge AI", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("Google AI Blog", "https://blog.google/technology/ai/rss/"),
]

MAX_ITEMS_PER_FEED = 8
MAX_TOTAL_ITEMS = 25
FEED_TIMEOUT_SECONDS = 10


@dataclass
class TrendItem:
    title: str
    source: str
    link: str
    published: str = ""


@dataclass
class CollectorResult:
    items: list[TrendItem] = field(default_factory=list)
    failed_feeds: list[str] = field(default_factory=list)


def collect_trends(log=print) -> CollectorResult:
    """등록된 RSS 피드를 순회하며 최신 AI 뉴스 헤드라인을 모은다."""
    result = CollectorResult()

    for source_name, url in FEEDS:
        try:
            log(f"[수집] {source_name} 피드 조회 중...")
            parsed = feedparser.parse(url, request_headers={"User-Agent": "Mozilla/5.0"})
            if parsed.bozo and not parsed.entries:
                raise RuntimeError(str(parsed.get("bozo_exception", "unknown parse error")))

            for entry in parsed.entries[:MAX_ITEMS_PER_FEED]:
                title = getattr(entry, "title", "").strip()
                link = getattr(entry, "link", "").strip()
                published = getattr(entry, "published", "") or getattr(entry, "updated", "")
                if not title:
                    continue
                result.items.append(
                    TrendItem(title=title, source=source_name, link=link, published=published)
                )
            log(f"[수집] {source_name} 완료 ({len(parsed.entries[:MAX_ITEMS_PER_FEED])}건)")
        except Exception as exc:  # noqa: BLE001 - 피드 하나 실패해도 파이프라인은 계속 진행
            log(f"[수집] {source_name} 실패: {exc}")
            result.failed_feeds.append(source_name)

    # 중복 제목 제거 (대소문자 무시)
    seen = set()
    deduped: list[TrendItem] = []
    for item in result.items:
        key = item.title.lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)

    result.items = deduped[:MAX_TOTAL_ITEMS]
    log(f"[수집] 최종 {len(result.items)}건의 후보 키워드 확보 (실패 피드 {len(result.failed_feeds)}건)")
    return result


if __name__ == "__main__":
    res = collect_trends()
    for it in res.items:
        print(f"- ({it.source}) {it.title}")
