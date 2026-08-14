"""문체 정제 에이전트 (Style Refiner Agent)

초안을 받아 아래 규격에 맞게 다듬는다.
- 분량: 공백 포함 800~1000자
- 독자: AI에 관심 있는 직장인 (친근하되 신뢰감 있는 존댓말 톤)
- 구성 유지: 한 줄 요약 + 핵심 트렌드 3가지 + 실무 팁
"""
from __future__ import annotations

import os
import re

from anthropic import Anthropic

MODEL = os.environ.get("NEWSLETTER_MODEL", "claude-sonnet-4-5")
MIN_CHARS = 800
MAX_CHARS = 1000
MAX_REFINE_ATTEMPTS = 3

SYSTEM_PROMPT = """당신은 뉴스레터 문체를 다듬는 전문 카피 에디터입니다.
독자는 AI에 관심 있는 직장인입니다. 간결하고 명확한 문장, 신뢰감 있는 존댓말 톤을 사용하세요.
불필요한 수식어와 과장된 표현은 제거하세요."""


def _char_count(text: str) -> int:
    """공백 포함 글자 수 (마크다운 기호 제외하지 않음, 표시 기준 그대로)."""
    return len(text)


def _refine_prompt(draft: str, attempt_hint: str = "") -> str:
    return f"""다음은 AI 트렌드 뉴스레터 초안입니다. 아래 규칙에 맞게 다듬어주세요.

[규칙]
1. 전체 분량은 공백 포함 800~1000자 사이여야 합니다. (마크다운 기호 포함 글자 수 기준)
2. 구성은 그대로 유지하세요: 한 줄 요약 → 이번 주 핵심 트렌드 3가지 → 실무 팁
3. 문체는 간결하고 신뢰감 있는 존댓말로 통일하세요.
4. 마크다운 헤딩(#, ##, ###) 구조는 유지하세요.
5. 결과물에는 다듬어진 뉴스레터 본문만 출력하세요. 설명이나 메타 코멘트는 포함하지 마세요.
{attempt_hint}

[초안]
{draft}
"""


def refine_style(draft: str, log=print) -> str:
    """초안을 분량/문체 규격에 맞게 정제한다. 필요 시 여러 번 재시도한다."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY 환경변수가 설정되어 있지 않습니다. .env 파일을 확인하세요."
        )

    client = Anthropic(api_key=api_key)
    current = draft
    hint = ""

    for attempt in range(1, MAX_REFINE_ATTEMPTS + 1):
        log(f"[정제] {attempt}차 문체/분량 정제 요청 중...")
        response = client.messages.create(
            model=MODEL,
            max_tokens=2000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": _refine_prompt(current, hint)}],
        )
        current = "".join(block.text for block in response.content if block.type == "text").strip()
        count = _char_count(current)
        log(f"[정제] {attempt}차 결과 분량: {count}자")

        if MIN_CHARS <= count <= MAX_CHARS:
            log("[정제] 목표 분량(800~1000자) 충족")
            return current

        if count < MIN_CHARS:
            hint = f"\n[추가 지시] 현재 분량이 {count}자로 부족합니다. 내용을 더 풍부하게 보강해 800~1000자로 맞춰주세요."
        else:
            hint = f"\n[추가 지시] 현재 분량이 {count}자로 초과되었습니다. 핵심만 남기고 압축해 800~1000자로 맞춰주세요."

    log(f"[정제] {MAX_REFINE_ATTEMPTS}차 시도 후에도 목표 분량에 완전히 맞지 않아 마지막 결과를 사용합니다 ({_char_count(current)}자).")
    return current


def strip_markdown_for_count(text: str) -> str:
    """참고용: 마크다운 기호를 제외한 순수 텍스트 글자 수 계산."""
    plain = re.sub(r"[#*_`\-\[\]()]", "", text)
    plain = re.sub(r"\s+", "", plain)
    return len(plain)
