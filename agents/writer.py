"""초안 작성 에이전트 (Draft Writer Agent)

수집 에이전트가 모은 트렌드 후보들을 바탕으로 Claude API를 호출해
뉴스레터 초안을 작성한다. 이 단계에서는 내용과 구성(핵심 트렌드 3가지 +
한 줄 요약 + 실무 팁)을 갖추는 데 집중하고, 분량/문체 다듬기는
문체 정제 에이전트(refiner)가 담당한다.
"""
from __future__ import annotations

import os

from anthropic import Anthropic

from agents.collector import CollectorResult

MODEL = os.environ.get("NEWSLETTER_MODEL", "claude-sonnet-4-5")

SYSTEM_PROMPT = """당신은 AI 트렌드 뉴스레터를 작성하는 전문 에디터입니다.
독자는 AI에 관심 있는 직장인이며, 매주 월요일 아침 짧은 시간에 핵심만 파악하고 싶어합니다.
과장된 표현이나 광고성 문구 없이, 신뢰할 수 있는 정보 전달에 집중하세요."""


def _build_source_block(candidates: CollectorResult) -> str:
    lines = []
    for item in candidates.items:
        line = f"- [{item.source}] {item.title}"
        if item.link:
            line += f" ({item.link})"
        lines.append(line)
    return "\n".join(lines) if lines else "(수집된 후보 없음 - 일반적인 최신 AI 업계 동향으로 대체 작성)"


def write_draft(candidates: CollectorResult, log=print) -> str:
    """수집된 트렌드 후보로부터 뉴스레터 초안(마크다운)을 생성한다."""
    log("[초안] Claude에게 초안 작성을 요청하는 중...")

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY 환경변수가 설정되어 있지 않습니다. .env 파일을 확인하세요."
        )

    client = Anthropic(api_key=api_key)
    source_block = _build_source_block(candidates)

    user_prompt = f"""아래는 이번 주 수집된 AI 관련 뉴스 헤드라인 후보 목록입니다.

{source_block}

이 후보들 중 실제로 직장인 독자에게 의미 있는 핵심 트렌드 3가지를 골라
다음 구성으로 뉴스레터 초안을 마크다운으로 작성해주세요.

# 이번 주 AI 트렌드

## 한 줄 요약
(이번 주 트렌드를 관통하는 한 문장)

## 이번 주 핵심 트렌드 3가지
### 1. (트렌드 제목)
(트렌드 설명, 왜 중요한지)

### 2. (트렌드 제목)
(트렌드 설명, 왜 중요한지)

### 3. (트렌드 제목)
(트렌드 설명, 왜 중요한지)

## 실무 팁
(직장인이 오늘 업무에 바로 적용할 수 있는 구체적인 팁 1~2개)

작성 시 유의사항:
- 아직 분량은 신경 쓰지 말고, 내용을 충실히 채우는 데 집중하세요. (분량 조정은 다음 단계에서 처리합니다)
- 사실 관계가 불확실한 내용은 단정적으로 쓰지 마세요.
- 각 트렌드 제목은 간결하고 구체적으로 작성하세요.
"""

    response = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    draft = "".join(block.text for block in response.content if block.type == "text")
    log(f"[초안] 초안 작성 완료 ({len(draft)}자)")
    return draft
