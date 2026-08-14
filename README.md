# AI 트렌드 뉴스레터 자동화 파이프라인

매주 월요일 발송할 AI 트렌드 뉴스레터를 4개의 에이전트가 순차적으로 협업해
자동 생성하는 파이프라인입니다.

- **독자**: AI에 관심 있는 직장인
- **분량**: 800~1000자
- **구성**: 한 줄 요약 + 이번 주 핵심 트렌드 3가지 + 실무 팁

## 에이전트 구성

| 순서 | 에이전트 | 파일 | 역할 |
|---|---|---|---|
| 1 | 키워드 수집 에이전트 | `agents/collector.py` | TechCrunch, VentureBeat, MIT Tech Review, The Verge, Google AI Blog 등 RSS 피드에서 최근 AI 뉴스 헤드라인을 수집 |
| 2 | 초안 작성 에이전트 | `agents/writer.py` | 수집된 후보 중 의미 있는 트렌드 3가지를 골라 Claude API로 구성에 맞는 초안 작성 |
| 3 | 문체 정제 에이전트 | `agents/refiner.py` | 초안을 800~1000자(공백 포함)에 맞추고 직장인 독자에게 맞는 톤으로 다듬음. 분량 미달/초과 시 최대 3회 재시도 |
| 4 | 저장 에이전트 | `agents/saver.py` | 최종본을 `output/newsletter_YYYY-MM-DD.md`로 저장 |

`pipeline.py`가 4개 에이전트를 순서대로 호출하는 오케스트레이터이며, 각 단계의
진행 상황은 `state/state.json`에 기록되어 웹 UI가 실시간으로 읽어갑니다.

## 실행 방법 (웹 UI)

```bash
./run.sh
```

- 최초 실행 시 `.venv` 가상환경을 만들고 `requirements.txt`의 의존성을 설치합니다.
- `.env` 파일이 없으면 `.env.example`을 복사해 생성합니다. `ANTHROPIC_API_KEY`를 반드시 채워주세요.
- 기본 포트는 5000번입니다. `PORT=8080 ./run.sh` 처럼 다른 포트를 지정할 수 있습니다.
- 브라우저에서 `http://localhost:5000` 에 접속하면:
  - **▶ 지금 실행** 버튼으로 파이프라인을 수동 실행하고 4단계 진행 상황을 실시간으로 확인
  - 완성된 뉴스레터를 우측 패널에서 바로 미리보기
  - 하단에서 지난 뉴스레터 아카이브를 열람

## 헤드리스 실행 (자동화용)

웹 UI 없이 파이프라인만 실행하려면:

```bash
source .venv/bin/activate
python pipeline.py
```

성공 시 `output/newsletter_YYYY-MM-DD.md` 파일이 생성됩니다.

## 매주 월요일 자동 발송 설정 (cron)

리눅스/맥 환경에서 crontab으로 매주 월요일 오전 8시에 자동 실행하려면:

```bash
crontab -e
```

아래 줄을 추가합니다 (경로는 실제 프로젝트 경로로 수정):

```
0 8 * * 1 cd /path/to/News_1 && .venv/bin/python pipeline.py >> logs/cron.log 2>&1
```

- `.venv`가 없다면 먼저 `./run.sh`를 한 번 실행해 가상환경과 의존성을 준비하세요.
- 생성된 뉴스레터는 `output/` 폴더에 쌓이며, 이후 별도의 이메일 발송 연동(예: SMTP, ESP API)과
  연결하면 완전 자동 발송까지 확장할 수 있습니다.

## 환경 변수

`.env` 파일에 아래 값을 설정합니다.

```
ANTHROPIC_API_KEY=sk-ant-...
```

선택적으로 사용할 Claude 모델을 지정할 수 있습니다 (기본값: `claude-sonnet-4-5`).

```
NEWSLETTER_MODEL=claude-sonnet-4-5
```

## 디렉터리 구조

```
News_1/
├── agents/
│   ├── collector.py   # 1. 키워드 수집
│   ├── writer.py      # 2. 초안 작성
│   ├── refiner.py     # 3. 문체 정제
│   └── saver.py       # 4. 마크다운 저장
├── web/
│   ├── app.py         # Flask 웹 UI
│   ├── templates/
│   └── static/
├── pipeline.py         # 오케스트레이터
├── run.sh              # 웹 UI 실행 스크립트
├── output/              # 생성된 뉴스레터 (.md)
└── state/                # 실행 상태 (state.json)
```
