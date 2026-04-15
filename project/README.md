# baseball-topic-masker-bot

Discord 서버에서 야구 관련 대화를 자동으로 가리는 로컬 우선 봇입니다.

## 핵심 특징
- 키워드(Exact/Alias/Regex) 기반 1차 필터
- 로컬 Ollama + Gemma4 기반 2차 분류(생성 아님, JSON 분류)
- **기본 동작은 원문 삭제 + 가림 메시지 재전송** (`delete_and_replace`)
- 서버별 설정 (keyword/llm threshold, mask mode, allowed channels, log channel)
- 처벌(밴/킥/타임아웃) 없음, 경고/로그만 누적

## 프로젝트 구조

```text
project/
  app/
    __init__.py
    bot.py
    config.py
    settings.py
    db.py
    logger.py
    filters/
      __init__.py
      keyword_filter.py
      llm_classifier.py
      masking.py
    commands/
      __init__.py
      admin.py
    prompts/
      baseball_classifier.txt
  data/
    keywords.json
    app.db
  tests/
    test_keyword_filter.py
    test_masking.py
    test_llm_parser.py
  .env.example
  requirements.txt
  README.md
```

## 로컬 실행
1. Python 3.11+ 설치
2. 의존성 설치
   ```bash
   pip install -r requirements.txt
   ```
3. 환경변수 준비
   ```bash
   cp .env.example .env
   ```
4. 봇 실행
   ```bash
   python main.py
   ```

## Discord Bot 생성 및 설정
1. Discord Developer Portal에서 Bot 생성
2. Bot Token 발급 후 `.env`에 `DISCORD_TOKEN` 설정
3. **Privileged Gateway Intents**에서 **Message Content Intent** 활성화
4. 서버에 봇 초대 (applications.commands + bot scope)

## Ollama 설치 및 모델 준비
```bash
# Ollama 실행 후
ollama pull gemma4
```

기본 `.env` 값:
- `OLLAMA_BASE_URL=http://localhost:11434`
- `OLLAMA_MODEL=gemma4`
- `DEFAULT_KEYWORD_SCORE_THRESHOLD=3.0`
- `DEFAULT_LLM_CONFIDENCE_THRESHOLD=0.75`

## Slash Commands
- `/status`
- `/set_log_channel`
- `/set_mask_mode`
- `/set_keyword_threshold`
- `/set_threshold` (LLM confidence threshold)
- `/set_original_action` (`keep_original`, `delete_and_replace`)
- `/set_store_original`
- `/allow_channel`
- `/deny_channel`
- `/reload_keywords`

## Mask 모드
- `replace_notice`: "이 메시지는 주제 제한으로 가려졌습니다."
- `spoiler_echo`: 원문(또는 span 부분 마스킹 반영)을 `||text||`로 재전송
- `masked_echo`: 기본은 전체 `███`, LLM `mask_spans`가 있으면 해당 span만 부분 치환

## 원문 처리 정책
- `keep_original`: 원문 유지 + 가림 메시지 추가
- `delete_and_replace` (기본): 원문 삭제 + 가림 메시지 전송

## Known Limitations
- LLM 응답이 JSON 포맷을 지키지 않으면 `unknown`으로 기록하고 no-action 처리
- 한국어 은어/새 유행어는 키워드 업데이트 필요
- 네트워크/로컬 모델 상태에 따라 LLM 지연 가능

## Future Improvements
- 채널별 threshold
- 사용자별 예외 목록
- 메시지 수정 이벤트(`on_message_edit`) 지원
- 다국어 스포츠 분류 확장
