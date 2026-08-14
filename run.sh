#!/usr/bin/env bash
# AI 트렌드 뉴스레터 자동화 파이프라인 - 웹 UI 실행 스크립트
#
# 사용법:
#   ./run.sh            웹 서버 실행 (기본 포트 5000)
#   PORT=8080 ./run.sh  다른 포트로 실행
#
# 최초 실행 시 .venv 가상환경을 만들고 의존성을 설치합니다.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

VENV_DIR="$SCRIPT_DIR/.venv"
PORT="${PORT:-5000}"

if [ ! -d "$VENV_DIR" ]; then
  echo "[setup] 가상환경을 생성합니다 ($VENV_DIR)"
  python3 -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "[setup] 의존성을 확인/설치합니다..."
pip install --quiet --disable-pip-version-check -r requirements.txt

if [ ! -f ".env" ]; then
  if [ -f ".env.example" ]; then
    cp .env.example .env
    echo "[setup] .env 파일이 없어 .env.example로부터 생성했습니다."
    echo "        ANTHROPIC_API_KEY 값을 반드시 채워주세요: $SCRIPT_DIR/.env"
  fi
fi

if grep -q "your_anthropic_api_key_here" .env 2>/dev/null; then
  echo ""
  echo "⚠️  경고: .env 파일의 ANTHROPIC_API_KEY가 아직 설정되지 않았습니다."
  echo "    초안 작성/문체 정제 단계가 실패할 수 있습니다."
  echo ""
fi

echo ""
echo "AI 트렌드 뉴스레터 자동화 웹 UI를 시작합니다."
echo "브라우저에서 다음 주소로 접속하세요: http://localhost:${PORT}"
echo "(원격 환경이라면 포트 포워딩 후 접속하세요.)"
echo ""

export PORT
export FLASK_APP=web/app.py

python -m web.app
