"""파이프라인 오케스트레이터

키워드 수집 -> 초안 작성 -> 문체 정제 -> 마크다운 저장을 순차 실행한다.
- 웹 UI(web/app.py)가 백그라운드 스레드로 이 모듈의 run_pipeline()을 호출한다.
- crontab 등에서 headless로 실행할 때는 `python pipeline.py`로 바로 사용할 수 있다.

진행 상태는 state/state.json 파일에 기록되어 웹 UI가 폴링으로 읽어간다.
"""
from __future__ import annotations

import json
import os
import threading
import traceback
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()

from agents.collector import collect_trends
from agents.writer import write_draft
from agents.refiner import refine_style
from agents.saver import save_newsletter

STATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state")
STATE_PATH = os.path.join(STATE_DIR, "state.json")

STAGES = ["collecting", "drafting", "refining", "saving"]

_lock = threading.Lock()


def _init_state() -> dict:
    return {
        "status": "idle",  # idle | running | done | error
        "current_stage": None,
        "stages": {s: "pending" for s in STAGES},  # pending | running | done | error
        "logs": [],
        "trends": [],
        "draft": None,
        "final": None,
        "output_file": None,
        "error": None,
        "started_at": None,
        "finished_at": None,
    }


def _write_state(state: dict) -> None:
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def read_state() -> dict:
    if not os.path.isfile(STATE_PATH):
        return _init_state()
    with open(STATE_PATH, encoding="utf-8") as f:
        return json.load(f)


def _make_logger(state: dict):
    def log(message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        state["logs"].append(f"[{timestamp}] {message}")
        _write_state(state)
        print(message)

    return log


def is_running() -> bool:
    return read_state().get("status") == "running"


def run_pipeline() -> dict:
    """파이프라인을 동기적으로 실행한다. 이미 실행 중이면 즉시 반환한다."""
    with _lock:
        if is_running():
            return read_state()
        state = _init_state()
        state["status"] = "running"
        state["started_at"] = datetime.now().isoformat()
        _write_state(state)

    log = _make_logger(state)

    try:
        # 1. 키워드 수집
        state["current_stage"] = "collecting"
        state["stages"]["collecting"] = "running"
        _write_state(state)
        candidates = collect_trends(log=log)
        state["trends"] = [
            {"title": i.title, "source": i.source, "link": i.link} for i in candidates.items
        ]
        state["stages"]["collecting"] = "done"
        _write_state(state)

        # 2. 초안 작성
        state["current_stage"] = "drafting"
        state["stages"]["drafting"] = "running"
        _write_state(state)
        draft = write_draft(candidates, log=log)
        state["draft"] = draft
        state["stages"]["drafting"] = "done"
        _write_state(state)

        # 3. 문체 정제
        state["current_stage"] = "refining"
        state["stages"]["refining"] = "running"
        _write_state(state)
        final_text = refine_style(draft, log=log)
        state["final"] = final_text
        state["stages"]["refining"] = "done"
        _write_state(state)

        # 4. 마크다운 저장
        state["current_stage"] = "saving"
        state["stages"]["saving"] = "running"
        _write_state(state)
        filepath = save_newsletter(final_text, log=log)
        state["output_file"] = os.path.basename(filepath)
        state["stages"]["saving"] = "done"
        _write_state(state)

        state["status"] = "done"
        state["current_stage"] = None
        state["finished_at"] = datetime.now().isoformat()
        _write_state(state)
        log("[완료] 뉴스레터 자동화 파이프라인이 성공적으로 끝났습니다.")

    except Exception as exc:  # noqa: BLE001
        state["status"] = "error"
        state["error"] = str(exc)
        if state.get("current_stage"):
            state["stages"][state["current_stage"]] = "error"
        state["finished_at"] = datetime.now().isoformat()
        log(f"[오류] 파이프라인 실행 중 문제가 발생했습니다: {exc}")
        log(traceback.format_exc())
        _write_state(state)

    return state


def run_pipeline_async() -> None:
    thread = threading.Thread(target=run_pipeline, daemon=True)
    thread.start()


if __name__ == "__main__":
    result = run_pipeline()
    if result["status"] == "done":
        print(f"\n완료: output/{result['output_file']}")
    else:
        print(f"\n실패: {result.get('error')}")
        raise SystemExit(1)
