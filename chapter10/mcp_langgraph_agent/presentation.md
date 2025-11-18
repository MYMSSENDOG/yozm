# 챕터 10: LangGraph와 MCP를 활용한 고급 에이전트 개발
## 15분 발표 자료

---

## 📋 목차

1. **챕터 10 개요**
2. **핵심 기술 스택 분석**
3. **다른 챕터와의 연관성**
4. **주요 기능 하이라이트**
5. **아키텍처 설계**
6. **실전 활용 포인트**

---

## 1. 챕터 10 개요

### 🎯 학습 목표
- **LangGraph**와 **MCP(Model Context Protocol)**를 결합한 고급 에이전트 개발
- 도구를 서버로 분리하여 확장 가능한 에이전트 시스템 구축
- 실시간 스트리밍 웹 인터페이스 구현

### 📦 프로젝트 구조
```
chapter10/mcp_langgraph_agent/
├── mcp_server.py          # MCP 서버 (도구 제공, 포트 8000)
├── chat_agent.py          # LangGraph 에이전트 + FastAPI (포트 8001)
├── templates/index.html   # 웹 UI
└── static/                # 프론트엔드 리소스
```

---

## 2. 핵심 기술 스택 분석

### 🔧 주요 라이브러리

| 기술 | 용도 | 챕터 연관성 |
|------|------|------------|
| **LangGraph** | 에이전트 워크플로우 관리 | 챕터 6 |
| **MCP** | 도구 서버 프로토콜 | 챕터 7 |
| **FastAPI** | 웹 서버 프레임워크 | 챕터 2 |
| **LangChain** | LLM 통합 및 프롬프트 | 챕터 3 |
| **Gemini 2.5 Flash** | 생성형 AI 모델 | 챕터 1, 5 |

---

## 3. 다른 챕터와의 연관성

### 📚 챕터별 접목된 기능

#### **챕터 1: LLM API 기초**
- ✅ **스트리밍 응답**: `astream_events`를 통한 실시간 응답 전송
- ✅ **비동기 처리**: `async/await` 패턴 활용
- 📍 **코드 위치**: `chat_agent.py` 129-147줄

```python
async for event in agent_executor.astream_events(
    {"messages": [input_message]},
    config=config,
    version="v1",
):
    if kind == "on_chat_model_stream":
        yield content  # 실시간 스트리밍
```

#### **챕터 2: FastAPI 웹 UI**
- ✅ **웹 인터페이스**: HTML/CSS/JavaScript로 채팅 UI 구현
- ✅ **템플릿 렌더링**: Jinja2 템플릿 사용
- ✅ **정적 파일 서빙**: CSS, JavaScript 파일 제공
- 📍 **코드 위치**: `chat_agent.py` 112-115줄, `templates/index.html`

#### **챕터 3: LangChain 기초**
- ✅ **프롬프트 템플릿**: `ChatPromptTemplate.from_messages()` 사용
- ✅ **체인 연산자**: `prompt | chat_model` 패턴 (LCEL)
- ✅ **도구 바인딩**: MCP 도구를 LangChain 도구로 변환
- 📍 **코드 위치**: `chat_agent.py` 35-62줄, `mcp_server.py` 201-212줄

```python
# 챕터 3에서 학습한 LCEL 패턴
chain = prompt | chat_model | StrOutputParser()
response = chain.invoke({})
```

#### **챕터 6: LangGraph**
- ✅ **ReAct 에이전트**: `create_react_agent` 사용
- ✅ **상태 관리**: `InMemorySaver`로 대화 기록 저장
- ✅ **이벤트 스트리밍**: `astream_events`로 실시간 모니터링
- 📍 **코드 위치**: `chat_agent.py` 7-8줄, 65-80줄

```python
# 챕터 6에서 학습한 LangGraph 패턴
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import InMemorySaver

memory = InMemorySaver()
agent = create_react_agent(llm, tools, checkpointer=memory)
```

#### **챕터 7: MCP (Model Context Protocol)**
- ✅ **MCP 서버**: `FastMCP`로 도구 서버 구현
- ✅ **도구 등록**: `@mcp.tool()` 데코레이터 사용
- ✅ **HTTP 스트리밍**: `streamable-http` 전송 방식
- 📍 **코드 위치**: `mcp_server.py` 36-40줄, 44-255줄

```python
# 챕터 7에서 학습한 MCP 패턴
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Yozm-ai-agent")

@mcp.tool()
def get_weather(city_name: str) -> str:
    """날씨 정보 조회"""
    # ...
```

---

## 4. 주요 기능 하이라이트

### ⭐ **1. MCP를 통한 도구 분리 아키텍처**

#### 🎯 핵심 개념
- **전통적 방식**: 도구가 에이전트 코드 안에 직접 포함
- **MCP 방식**: 도구를 별도 서버로 분리하여 독립적으로 관리

#### 💡 왜 중요한가?
```
┌─────────────────┐         ┌──────────────────┐         ┌──────────────┐
│   웹 브라우저    │ ◄─────► │   chat_agent.py   │ ◄─────► │  mcp_server.py│
│  (포트 8001)    │  HTTP   │   (FastAPI)      │  MCP    │  (포트 8000)  │
└─────────────────┘         └──────────────────┘         └──────────────┘
```

**장점**:
- ✅ **모듈화**: 도구와 에이전트를 독립적으로 개발/배포
- ✅ **재사용성**: 여러 에이전트가 같은 도구 서버 공유
- ✅ **확장성**: 도구 추가 시 에이전트 코드 수정 불필요
- ✅ **유지보수**: 도구 수정 시 서버만 업데이트

#### 📍 코드 위치
- `mcp_server.py` 39-40줄: MCP 서버 생성
- `chat_agent.py` 88-92줄: MCP 서버 연결 및 도구 로드

```python
# MCP 서버에서 도구 제공
@mcp.tool()
def get_weather(city_name: str) -> str:
    """날씨 정보 조회"""
    # ...

# 에이전트에서 도구 로드
async with streamablehttp_client("http://localhost:8000/mcp") as (read, write, _):
    async with ClientSession(read, write) as session:
        tools = await load_mcp_tools(session)  # MCP 도구를 LangChain 도구로 변환
```

---

### ⭐ **2. LangGraph ReAct 에이전트**

#### 🎯 ReAct 패턴이란?
- **Reasoning + Acting**: 추론과 행동을 결합한 에이전트 패턴
- 사용자 질문 분석 → 필요한 도구 선택 → 실행 → 결과 기반 응답 생성

#### 💡 동작 흐름
```
사용자: "서울 날씨 알려줘"
  ↓
에이전트: "get_weather 도구가 필요하네"
  ↓
MCP 서버: get_weather('서울') 실행
  ↓
결과: "서울, 15°C, 맑음"
  ↓
에이전트: "서울의 현재 날씨는 15°C이고 맑습니다."
```

#### 📍 코드 위치
- `chat_agent.py` 65-80줄: 에이전트 생성

```python
def create_agent(tools):
    memory = InMemorySaver()  # 대화 기록 저장
    prompt = create_prompt_template()
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
    return create_react_agent(llm, tools, checkpointer=memory, prompt=prompt)
```

---

### ⭐ **3. 실시간 스트리밍 응답**

#### 🎯 Server-Sent Events (SSE)
- 서버에서 클라이언트로 실시간 데이터 전송
- 사용자가 응답을 기다리는 시간 단축
- 긴 응답도 부드럽게 표시

#### 💡 기술 스택
- **백엔드**: `StreamingResponse` + `astream_events`
- **프론트엔드**: `fetch` API + `ReadableStream`

#### 📍 코드 위치
- `chat_agent.py` 118-151줄: 스트리밍 제너레이터
- `static/script.js` 85-118줄: 클라이언트 스트리밍 수신

```python
# 백엔드: 이벤트 스트리밍
async for event in agent_executor.astream_events(...):
    if kind == "on_chat_model_stream":
        yield content  # 실시간 전송

# 프론트엔드: 스트림 읽기
const reader = response.body.getReader();
while (true) {
    const { value, done } = await reader.read();
    content += decoder.decode(value);
    botMessageElement.innerHTML = marked.parse(content);  // 실시간 업데이트
}
```

---

### ⭐ **4. 세션 관리 및 메모리**

#### 🎯 세션 ID 기반 대화 기록
- 각 사용자/대화를 `thread_id`로 구분
- 같은 세션 ID 사용 시 이전 대화 맥락 유지
- `InMemorySaver`로 메모리에 저장

#### 📍 코드 위치
- `chat_agent.py` 125줄: 세션 설정
- `static/script.js` 20-24줄: 세션 ID 생성

```python
# 세션별 대화 기록 관리
config = {"configurable": {"thread_id": session_id}}
response = agent_executor.invoke({"messages": [message]}, config=config)
```

---

### ⭐ **5. 다양한 도구 통합**

#### 🛠️ 제공되는 도구 (총 7개)

| 도구 | 기능 | 특징 |
|------|------|------|
| `scrape_page_text` | 웹페이지 스크래핑 | BeautifulSoup 사용 |
| `get_weather` | 날씨 정보 조회 | Open-Meteo API 연동 |
| `get_news_headlines` | 구글 뉴스 수집 | RSS 피드 파싱 |
| `get_kbo_rank` | 프로야구 랭킹 | Daum Sports API |
| `today_schedule` | 일정 확인 | 하드코딩된 예시 |
| `daily_quote` | 명언 생성 | **LLM을 도구로 사용** |
| `brief_today` | 종합 브리핑 | **다른 도구들을 조합** |

#### 💡 특별한 도구들

**1. `daily_quote` - LLM을 도구로 사용**
```python
@mcp.tool()
def daily_quote() -> str:
    """명언 생성"""
    chat_model = ChatGoogleGenerativeAI(...)
    prompt = ChatPromptTemplate.from_messages([...])
    chain = prompt | chat_model
    return chain.invoke({}).content
```
- 도구 내부에서 LLM을 호출하는 패턴
- 챕터 3의 LCEL 패턴 활용

**2. `brief_today` - 메타 도구**
```python
@mcp.tool()
def brief_today() -> str:
    """종합 브리핑 가이드"""
    return """
    다음을 순서대로 실행하세요:
    1. get_weather 호출
    2. get_news_headlines 호출
    3. get_kbo_rank 호출
    ...
    """
```
- 다른 도구들을 조합하는 가이드 제공
- 에이전트가 여러 도구를 순차적으로 호출하도록 지시

---

## 5. 아키텍처 설계

### 🏗️ 전체 시스템 구조

```
┌─────────────────────────────────────────────────────────────┐
│                        사용자 (브라우저)                        │
└───────────────────────┬───────────────────────────────────────┘
                        │ HTTP (포트 8001)
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                    chat_agent.py (FastAPI)                   │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  LangGraph ReAct 에이전트                              │  │
│  │  - create_react_agent()                               │  │
│  │  - InMemorySaver (세션 관리)                          │  │
│  │  - astream_events (스트리밍)                          │  │
│  └───────────────────┬──────────────────────────────────┘  │
│                      │ MCP Protocol                          │
│                      │ (HTTP 스트리밍)                        │
└──────────────────────┼───────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                    mcp_server.py (MCP 서버)                   │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  도구들 (@mcp.tool())                                 │  │
│  │  - scrape_page_text                                   │  │
│  │  - get_weather                                        │  │
│  │  - get_news_headlines                                 │  │
│  │  - get_kbo_rank                                       │  │
│  │  - today_schedule                                    │  │
│  │  - daily_quote (LLM 사용)                             │  │
│  │  - brief_today (메타 도구)                            │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 🔄 실행 흐름

1. **서버 시작**
   ```
   mcp_server.py 실행 (포트 8000)
   → chat_agent.py 실행 (포트 8001)
   → MCP 서버 연결
   → 도구 로드
   → 에이전트 생성
   ```

2. **사용자 요청 처리**
   ```
   사용자 메시지 입력
   → POST /chat
   → LangGraph 에이전트가 메시지 분석
   → 필요시 MCP 도구 호출
   → Gemini 모델이 응답 생성
   → 스트리밍으로 실시간 전송
   → 브라우저에 표시
   ```

---

## 6. 실전 활용 포인트

### 🎓 학습 포인트

#### **1. 모듈화 설계**
- 도구와 에이전트를 분리하여 독립적으로 개발
- MCP 프로토콜로 표준화된 인터페이스 제공

#### **2. 확장 가능한 아키텍처**
- 새로운 도구 추가 시 MCP 서버만 수정
- 에이전트 코드 변경 없이 기능 확장 가능

#### **3. 실시간 사용자 경험**
- 스트리밍을 통한 즉각적인 피드백
- 긴 응답도 부드럽게 표시

#### **4. 세션 관리**
- `thread_id`로 대화 맥락 유지
- 멀티 사용자 환경에서도 안정적 동작

### 🚀 확장 가능성

#### **추가 가능한 기능**
1. **영구 메모리 저장**
   - `InMemorySaver` → 데이터베이스 연동
   - PostgreSQL, MongoDB 등 활용

2. **인증 및 권한 관리**
   - 사용자 로그인
   - 도구별 접근 권한 제어

3. **추가 도구 통합**
   - 데이터베이스 쿼리
   - 외부 API 연동
   - 파일 처리

4. **모니터링 및 로깅**
   - 요청 로그 저장
   - 성능 모니터링
   - 에러 추적

---

## 7. 코드 하이라이트

### 🔥 핵심 코드 스니펫

#### **1. MCP 서버 연결 및 도구 로드**
```python
# chat_agent.py 88-92줄
async with streamablehttp_client("http://localhost:8000/mcp") as (read, write, _):
    async with ClientSession(read, write) as session:
        await session.initialize()
        tools = await load_mcp_tools(session)  # MCP → LangChain 변환
        app.state.agent_executor = create_agent(tools)
```

#### **2. ReAct 에이전트 생성**
```python
# chat_agent.py 65-80줄
def create_agent(tools):
    memory = InMemorySaver()  # 대화 기록 저장
    prompt = create_prompt_template()
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
    return create_react_agent(llm, tools, checkpointer=memory, prompt=prompt)
```

#### **3. 스트리밍 응답**
```python
# chat_agent.py 129-139줄
async for event in agent_executor.astream_events(
    {"messages": [input_message]},
    config=config,
    version="v1",
):
    if kind == "on_chat_model_stream":
        content = event["data"]["chunk"].content
        if content:
            yield content  # 실시간 전송
```

#### **4. MCP 도구 정의**
```python
# mcp_server.py 44-56줄
@mcp.tool()
def scrape_page_text(url: str) -> str:
    """웹페이지의 텍스트 콘텐츠를 스크랩합니다."""
    resp = httpx.get(url)
    soup = BeautifulSoup(resp.text, "html.parser")
    if soup.body:
        text = soup.body.get_text(separator=" ", strip=True)
        return " ".join(text.split())
    return ""
```

---

## 8. 실행 방법

### 📝 실행 순서

```bash
# 터미널 1: MCP 서버 실행
cd chapter10/mcp_langgraph_agent
python mcp_server.py
# → 포트 8000에서 실행

# 터미널 2: 채팅 에이전트 실행
python chat_agent.py
# → 포트 8001에서 실행

# 브라우저에서 접속
http://localhost:8001
```

### ⚙️ 환경 설정

```bash
# .env 파일에 설정 필요
GOOGLE_API_KEY=your-google-api-key-here
```

---

## 9. 요약 및 핵심 메시지

### ✅ 챕터 10의 핵심 가치

1. **통합적 접근**
   - LangGraph + MCP + FastAPI를 결합한 실전 시스템
   - 이전 챕터에서 학습한 기술들을 종합적으로 활용

2. **확장 가능한 설계**
   - MCP로 도구를 분리하여 모듈화
   - 새로운 기능 추가가 용이한 아키텍처

3. **실용적인 구현**
   - 실시간 스트리밍 웹 인터페이스
   - 세션 관리 및 메모리 기능
   - 다양한 도구 통합

4. **학습 가치**
   - 고급 에이전트 개발 패턴 학습
   - 프로덕션 수준의 코드 구조 이해

---

## 10. Q&A 및 토론

### 🤔 예상 질문

**Q1: MCP를 사용하지 않고 직접 도구를 정의하면 안 되나요?**
- A: 가능하지만, 모듈화와 재사용성이 떨어집니다. MCP는 표준 프로토콜로 여러 에이전트가 같은 도구를 공유할 수 있습니다.

**Q2: 왜 두 개의 서버로 분리했나요?**
- A: 관심사의 분리(Separation of Concerns) 원칙에 따라 도구 제공과 에이전트 로직을 분리했습니다. 이렇게 하면 각각 독립적으로 개발/배포/확장이 가능합니다.

**Q3: 스트리밍이 꼭 필요한가요?**
- A: 필수는 아니지만, 사용자 경험(UX)을 크게 향상시킵니다. 긴 응답을 기다리는 시간을 줄이고 실시간 피드백을 제공합니다.

---

## 📚 참고 자료

- **LangGraph 문서**: https://langchain-ai.github.io/langgraph/
- **MCP 문서**: https://modelcontextprotocol.io/
- **FastAPI 문서**: https://fastapi.tiangolo.com/
- **LangChain 문서**: https://python.langchain.com/

---

**발표 끝**

