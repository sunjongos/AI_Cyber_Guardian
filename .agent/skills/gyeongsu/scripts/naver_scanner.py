import os
import time
import requests
import subprocess
import argparse
import re
from dotenv import load_dotenv

# 사이버수사대 경수 요원 - 네이버 전용 악플 감시 초소 (스킬용)

# 1. 환경 변수 로드
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(script_dir))))
dotenv_path = os.path.join(project_root, '.env')
load_dotenv(dotenv_path)

NAVER_CLIENT_ID = os.getenv("NAVER_CLIENT_ID")
NAVER_CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

TARGET_SHEET_ID = "1w_uaS166UZh4JCPNQx0IIGQ4G-SSavtiV-dwPkU1Yew"

# 문맥 필터: 이 단어들 중 하나라도 있어야 병원 관련 '진짜 후기'로 간주 (부동산/당구장 스팸 방지)
MEDICAL_KEYWORDS = ["수술", "진료", "간호사", "의사", "입원", "원무과", "원장", "병원", "엑스레이", "대기", "처방"]

# 포렌식 엔진: 악플 판별 룰
MALICIOUS_WORDS = ["쓰레기", "사기", "최악", "뒤져라", "미친", "돌팔이", "개새", "씨발"]

def is_hospital_context(text):
    """
    네이버 API는 스팸이 너무 많으므로, 무조건 1차 필터링을 거쳐야 합니다.
    """
    text_clean = str(text).replace("<b>", "").replace("</b>", "")
    for mw in MEDICAL_KEYWORDS:
        if mw in text_clean:
            return True
    return False

def check_for_malicious_content(text):
    text_clean = str(text).replace("<b>", "").replace("</b>", "")
    for word in MALICIOUS_WORDS:
        if word in text_clean:
            return True, word
    return False, None

def log_to_google_sheet(author, text, keyword, link, source_type):
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    clean_text = text.replace(",", " ").replace('"', "'").replace("<b>", "").replace("</b>", "")
    clean_author = author.replace(",", " ").replace('"', "'")
    
    # 네이버는 출처도 같이 로깅합니다. (예: Cafe, Blog)
    values = f"{now_str},[Naver {source_type}] {clean_author},{clean_text},{link}"
    cmd = [
        "gws", "sheets", "+append",
        "--spreadsheet", TARGET_SHEET_ID,
        "--values", values
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True, shell=True)
        print(f"   ✅ [네이버 {source_type}] 구글 시트 박제 완료!")
    except subprocess.CalledProcessError as e:
        print(f"   ❌ [네이버 {source_type}] 구글 시트 박제 실패: {e.stderr}")

def send_telegram_alert(author, text, link, source_type):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return

    text_clean = text.replace("<b>", "").replace("</b>", "")
    message = f"🚨 [네이버 폭격 경보] 악플 발생!\n\n"
    message += f"📍 출처: 네이버 {source_type} ({author})\n"
    message += f"📝 내용: {text_clean[:100]}...\n"
    message += f"🔗 링크: {link}\n\n"
    message += f"✅ 구글 블랙리스트 시트에 영구 박제되었습니다."

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message}
    
    try:
        requests.post(url, json=payload)
    except Exception as e:
        print(f"   ❌ 텔레그램 긴급 보고 실패: {e}")

def search_naver(api_type="cafearticle", query="남양주백병원", display=50):
    print(f"\n📡 [경수 요원] 네이버 {api_type}에서 '{query}' 심층 스캔 시작...")
    url = f"https://openapi.naver.com/v1/search/{api_type}.json"
    headers = {
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET
    }
    params = {"query": query, "display": display, "sort": "date"}
    
    total_fetched = 0
    hospital_context_passed = 0
    malicious_found = 0

    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        items = data.get("items", [])
        total_fetched = len(items)
        
        print(f"   👉 1차 포망망에 {total_fetched}개의 글이 잡혔습니다. 스팸 거름망 가동!")
        
        for item in items:
            title = item.get("title", "")
            desc = item.get("description", "")
            link = item.get("link", "")
            
            # 카페명 또는 블로거 이름 반환
            author = item.get("cafename") if api_type == "cafearticle" else item.get("bloggername")
            
            full_text = f"{title} {desc}"
            
            # 1. 의료 문맥 필터
            if is_hospital_context(full_text):
                hospital_context_passed += 1
                
                # 2. 악플 검사
                is_malicious, keyword = check_for_malicious_content(full_text)
                if is_malicious:
                    malicious_found += 1
                    print(f"🚨 [적발] 네이버 {api_type} 악플 발견! (출처: {author})")
                    print(f"   - 적발 내용: {title}")
                    print(f"   - 적발 키워드: {keyword}")
                    
                    log_to_google_sheet(author, full_text.strip(), keyword, link, api_type)
                    send_telegram_alert(author, full_text.strip(), link, api_type)
        
        return total_fetched, hospital_context_passed, malicious_found

    except requests.exceptions.HTTPError as e:
        print(f"❌ 네이버 API 에러: {e}")
        return 0, 0, 0

if __name__ == "__main__":
    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        print("❌ 네이버 API 키가 .env에 없습니다.")
        exit(1)
        
    print("\n==================================================")
    print(" 🚨 [사이버수사대 경수] 네이버 카페/블로그 감시 가동")
    print("==================================================\n")
    
    # 카페와 블로그 동시에 50개씩 검사
    c_total, c_passed, c_mal = search_naver(api_type="cafearticle", query="남양주백병원", display=50)
    b_total, b_passed, b_mal = search_naver(api_type="blog", query="남양주백병원", display=50)
    
    total_fetched = c_total + b_total
    total_passed = c_passed + b_passed
    total_mal = c_mal + b_mal
    
    print("\n📊 [네이버 수사 결과 요약]")
    print(f" - 전체 스크래핑 문서: {total_fetched}건")
    print(f" - 스팸 필터 통과(진짜 병원글): {total_passed}건")
    print(f" - 최종 적발 악플: {total_mal}건\n")
    
    # 텔레그램 요약 보고
    if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
        summary_msg = f"📊 [경수 요원] 네이버 블로그/카페 순찰 완료\n\n"
        summary_msg += f"✅ API 스크래핑: 총 {total_fetched}건\n"
        summary_msg += f"✅ 필터링 통과(순수 글): {total_passed}건\n"
        summary_msg += f"🚨 적발된 악플: {total_mal}건\n\n"
        
        if total_mal == 0:
            summary_msg += "네이버 구역도 이상 무! ✨"
        else:
            summary_msg += "네이버 악플 발생! 시트(박제) 확인 요망!"
            
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": summary_msg})
