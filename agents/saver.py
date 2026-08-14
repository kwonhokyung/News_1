"""저장 에이전트 (Markdown Saver Agent)

최종 완성된 뉴스레터를 output/ 디렉터리에 마크다운 파일로 저장한다.
파일명: newsletter_YYYY-MM-DD.md (파이프라인 실행일 기준)
"""
from __future__ import annotations

import os
from datetime import date

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")


def save_newsletter(content: str, run_date: date | None = None, log=print) -> str:
    """뉴스레터 본문을 마크다운 파일로 저장하고 파일 경로를 반환한다."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    run_date = run_date or date.today()
    filename = f"newsletter_{run_date.isoformat()}.md"
    filepath = os.path.join(OUTPUT_DIR, filename)

    header = f"<!-- 발행일: {run_date.isoformat()} -->\n\n"
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(header + content.strip() + "\n")

    log(f"[저장] 뉴스레터를 저장했습니다: output/{filename}")
    return filepath


def list_newsletters() -> list[dict]:
    """저장된 뉴스레터 목록을 최신순으로 반환한다."""
    if not os.path.isdir(OUTPUT_DIR):
        return []

    files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith(".md")]
    files.sort(reverse=True)
    return [{"filename": f, "path": os.path.join(OUTPUT_DIR, f)} for f in files]


def read_newsletter(filename: str) -> str:
    """파일명으로 저장된 뉴스레터 본문을 읽어온다. 경로 탈출을 방지한다."""
    safe_name = os.path.basename(filename)
    filepath = os.path.join(OUTPUT_DIR, safe_name)
    if not os.path.isfile(filepath):
        raise FileNotFoundError(safe_name)
    with open(filepath, encoding="utf-8") as f:
        return f.read()
