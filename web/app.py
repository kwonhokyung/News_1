"""AI 트렌드 뉴스레터 자동화 파이프라인 - 웹 UI

파이프라인 실행 상태를 실시간으로 확인하고, 완성된 뉴스레터를 미리보기하며,
지난 뉴스레터 아카이브를 열람할 수 있는 대시보드.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import markdown
from flask import Flask, jsonify, render_template, request

import pipeline
from agents.saver import list_newsletters, read_newsletter

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def api_status():
    state = pipeline.read_state()
    if state.get("final"):
        state["final_html"] = markdown.markdown(state["final"])
    return jsonify(state)


@app.route("/api/run", methods=["POST"])
def api_run():
    if pipeline.is_running():
        return jsonify({"ok": False, "message": "이미 파이프라인이 실행 중입니다."}), 409
    pipeline.run_pipeline_async()
    return jsonify({"ok": True, "message": "파이프라인 실행을 시작했습니다."})


@app.route("/api/newsletters")
def api_newsletters():
    items = list_newsletters()
    return jsonify([{"filename": i["filename"]} for i in items])


@app.route("/api/newsletters/<path:filename>")
def api_newsletter_detail(filename: str):
    try:
        content = read_newsletter(filename)
    except FileNotFoundError:
        return jsonify({"ok": False, "message": "파일을 찾을 수 없습니다."}), 404
    html = markdown.markdown(content)
    return jsonify({"ok": True, "filename": filename, "content": content, "html": html})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
