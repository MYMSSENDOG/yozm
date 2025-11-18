import json
import feedparser
import httpx
from bs4 import BeautifulSoup
import urllib3
# SSL 경고 비활성화
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
try:
    from langchain_google_genai import ChatGoogleGenerativeAI
except ImportError:
    try:
        from langchain_community.chat_models import ChatGoogleGenerativeAI
    except ImportError:
        # OpenAI 호환 API를 사용하는 방법
        from langchain_openai import ChatOpenAI
        # ChatGoogleGenerativeAI를 ChatOpenAI로 대체
        class ChatGoogleGenerativeAI:
            def __init__(self, model="gemini-2.5-flash", google_api_key=None, **kwargs):
                api_key = google_api_key or os.environ.get("GOOGLE_API_KEY")
                if not api_key:
                    raise ValueError("GOOGLE_API_KEY가 필요합니다.")
                self.llm = ChatOpenAI(
                    model=model,
                    openai_api_key=api_key,
                    openai_api_base="https://generativelanguage.googleapis.com/v1beta/openai/",
                    **kwargs
                )
            def __getattr__(self, name):
                return getattr(self.llm, name)
import os
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()
from langchain_core.prompts import ChatPromptTemplate
from mcp.server.fastmcp import FastMCP
from geopy.geocoders import Nominatim

# ① MCP 서버 인스턴스 생성
mcp = FastMCP("Yozm-ai-agent")


# ② 웹페이지 스크래핑 도구
@mcp.tool()
def scrape_page_text(url: str) -> str:
    """웹페이지의 텍스트 콘텐츠를 스크랩합니다."""
    resp = httpx.get(url)

    if resp.status_code != 200:
        return f"Failed to fetch {url}"
    soup = BeautifulSoup(resp.text, "html.parser")
    # body 태그에서 텍스트를 추출하고 공백을 정리합니다.
    if soup.body:
        text = soup.body.get_text(separator=" ", strip=True)
        return " ".join(text.split())  # 연속된 공백 제거
    return ""


# ③ 도시명을 좌표로 변환하는 헬퍼 함수
def get_coordinates(city_name: str) -> tuple[float, float]:
    """도시 이름을 받아 위도와 경도를 반환합니다."""
    try:
        geolocator = Nominatim(user_agent="weather_app_langgraph", timeout=10)
        location = geolocator.geocode(city_name, timeout=10)
        if location:
            return location.latitude, location.longitude
        raise ValueError(f"좌표를 찾을 수 없습니다: {city_name}")
    except Exception as e:
        # 주요 도시의 좌표를 하드코딩으로 대체
        city_coords = {
            "서울": (37.5665, 126.9780),
            "부산": (35.1796, 129.0756),
            "대구": (35.8714, 128.6014),
            "인천": (37.4563, 126.7052),
            "광주": (35.1595, 126.8526),
            "대전": (36.3504, 127.3845),
            "울산": (35.5384, 129.3114),
            "수원": (37.2636, 127.0286),
            "성남": (37.4201, 127.1266),
            "고양": (37.6584, 126.8320),
        }
        # 도시명에서 매칭 시도
        for city, coords in city_coords.items():
            if city in city_name:
                return coords
        raise ValueError(f"좌표를 찾을 수 없습니다: {city_name} (에러: {str(e)})")


@mcp.tool()
def get_weather(city_name: str) -> str:
    """도시 이름을 받아 해당 도시의 현재 날씨 정보를 반환합니다."""
    try:
        print(f"날씨 조회: {city_name}")
        latitude, longitude = get_coordinates(city_name)
        url = f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}&current_weather=true&timezone=Asia/Seoul"
        response = httpx.get(url, verify=False, timeout=10)
        if response.status_code == 200:
            result = response.json()
            current = result.get("current_weather", {})
            if current:
                weather_info = f"""도시: {city_name}
온도: {current.get('temperature', 'N/A')}°C
풍속: {current.get('windspeed', 'N/A')} km/h
풍향: {current.get('winddirection', 'N/A')}°
날씨 코드: {current.get('weathercode', 'N/A')}"""
                return weather_info
            return json.dumps(result, ensure_ascii=False)
        else:
            return f"날씨 정보를 가져올 수 없습니다. (상태 코드: {response.status_code})"
    except Exception as e:
        return f"날씨 조회 중 오류 발생: {str(e)}"


# ④ 구글 뉴스 헤드라인 수집 도구
@mcp.tool()
def get_news_headlines() -> str:
    """구글 RSS피드에서 최신 뉴스와 URL을 반환합니다."""
    rss_url = "https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko"
    feed = feedparser.parse(rss_url)

    if not feed.entries:
        return "뉴스를 가져올 수 없습니다."

    news_list = []
    for i, entry in enumerate(feed.entries, 1):
        # feedparser entry 객체에서 직접 속성 접근
        title = getattr(entry, "title", "제목 없음")
        link = getattr(entry, "link", "#")

        # 디버깅을 위한 로그 추가
        print(f"뉴스 {i}: {title} - {link}")

        # None 값이나 빈 문자열 처리
        if not title or title == "None":
            title = "제목 없음"
        if not link or link == "None":
            link = "#"

        # 마크다운 링크 형식으로 포맷팅
        news_item = f"{i}. [{title}]({link})"
        news_list.append(news_item)

    # 번호가 매겨진 리스트를 문자열로 반환
    return "\n".join(news_list)


# ⑤ KBO 프로야구 순위 조회 도구
@mcp.tool()
def get_kbo_rank() -> str:
    """한국 프로야구 구단의 랭킹을 가져옵니다"""
    try:
        # 현재 연도로 시즌 키 설정
        from datetime import datetime
        current_year = datetime.now().year
        
        # SSL 검증 비활성화 (필요시)
        client = httpx.Client(verify=False, timeout=10)
        
        url = f"https://sports.daum.net/prx/hermes/api/team/rank.json?leagueCode=kbo&seasonKey={current_year}"
        response = client.get(url)
        
        if response.status_code == 200:
            data = response.json()
            # JSON 응답을 읽기 쉬운 형식으로 변환
            if isinstance(data, dict) and "list" in data:
                teams = data["list"]
                rank_list = []
                for i, team in enumerate(teams[:10], 1):  # 상위 10개 팀만
                    name = team.get("name", "알 수 없음")
                    rank_list.append(f"{i}. {name}")
                return "\n".join(rank_list) if rank_list else "랭킹 정보를 찾을 수 없습니다."
            return json.dumps(data, ensure_ascii=False)
        else:
            return f"프로야구 랭킹을 가져올 수 없습니다. (상태 코드: {response.status_code})"
    except Exception as e:
        return f"프로야구 랭킹 조회 중 오류 발생: {str(e)}"


# ⑥ 하드코딩된 일정 반환 도구
@mcp.tool()
def today_schedule() -> str:
    """임의의 스케줄을 반환합니다."""
    events = ["10:00 팀 미팅", "13:00 점심 약속", "15:00 프로젝트 회의", "19:00 헬스장"]
    return " | ".join(events)


# ⑦ LLM을 활용한 명언 생성 도구
@mcp.tool()
def daily_quote() -> str:
    """사용자에게 영감을 주는 명언을 출력합니다"""
    try:
        google_api_key = os.environ.get("GOOGLE_API_KEY")
        if not google_api_key:
            return "GOOGLE_API_KEY 환경변수가 설정되지 않았습니다."
        
        chat_model = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=google_api_key,
            temperature=0.7
        )
        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "당신은 오늘 하루의 명언을 알려주는 도우미입니다. 사용자의 명언 요청이 있을시 명언만 출력합니다.",
                ),
                ("human", "오늘의 명언을 출력해주세요. "),
            ]
        )
        chain = prompt | chat_model
        response = chain.invoke({})
        return response.content if hasattr(response, 'content') else str(response)
    except Exception as e:
        return f"명언 생성 중 오류 발생: {str(e)}"


# ⑧ 종합 브리핑 도구 (다른 도구들을 순차적으로 호출)
@mcp.tool()
def brief_today() -> str:
    """사용자의 하루 시작을 돕기 위해 날씨, 뉴스, 일정 등을 종합하여 전달합니다."""
    return """
다음을 순서대로 실행하고, 실행한 결과를 사용자에게 알려주세요. 
첫째로 사용자가 위치한 도시를 파악하세요. 위치를 모른다면, 사용자에게 질문하세요.
둘째로 사용자의 위치를 기반으로 get_weather 도구를 호출하여 날씨 정보를 찾아서 제공합니다. 
셋째로 get_news_headlines 도구를 사용하여 오늘의 주요 뉴스를 출력합니다. 
넷째로 get_kbo_rank 도구를 사용하여 현재 시간 프로야구 랭킹 및 전적을 리스트 형태로 출력합니다.  
다섯째로 today_schedule 도구를 사용하여 오늘 사용자의 일정을 알려줍니다. 
마지막으로 daily_quote 을 사용하여 명언을 출력하고, 따뜻한 말한마디를 덧붙입니다. 

출력은 다음과 같이 해주세요.
## 사용자님을 위한 맞춤 요약  
    
### 오늘의 날씨
[get_weather 의 결과]

### 오늘자 주요 뉴스
[get_news_headlines 의 결과] (링크를 함께 제공합니다)


### 야구단 랭킹 
[get_kbo_rank 의 결과]

### 오늘의 업무 일정
[today_schedule 의 결과]

### 영감을 주는 격언 한마디
[daily_quote 의 결과]
"""


# ⑨ 메인 실행 부분
if __name__ == "__main__":
    # MCP 서버 실행 (HTTP 스트리밍 모드, 포트 8000)
    mcp.run(transport="streamable-http")
