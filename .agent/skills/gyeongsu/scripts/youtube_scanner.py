import os
import time
import requests
import subprocess
import argparse
import re
import json
from dotenv import load_dotenv

# 사이버수사대 경수 요원 - 악플 감시 초소 (스킬용)

# 1. 특수 장비 장착 (환경 변수 로드)
# 상위 경로에 있는 .env 파일 위치를 명확히 찾기 위함
script_dir = os.path.dirname(os.path.abspath(__file__))
# scripts -> gyeongsu -> skills -> .agent -> project_root
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(script_dir))))
dotenv_path = os.path.join(project_root, '.env')
load_dotenv(dotenv_path)

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# 블랙리스트 구글 시트 ID (명령 수신 확인됨)
TARGET_SHEET_ID = "1w_uaS166UZh4JCPNQx0IIGQ4G-SSavtiV-dwPkU1Yew"

def check_for_malicious_content(text):
    """
    간단한 초기 룰베이스 악플 포렌식 엔진
    """
    bad_words = ["쓰레기", "사기", "최악", "뒤져라", "미친", "돌팔이", "개새", "씨발"]
    for word in bad_words:
        if word in text:
            return True, word
    return False, None

def log_to_google_sheet(author, text, keyword, video_url):
    """
    gws CLI를 통해 악플 증거를 구글 스프레드시트에 영구 박제합니다.
    """
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    clean_text = text.replace(",", " ").replace('"', "'")
    clean_author = author.replace(",", " ").replace('"', "'")
    
    values = f"{now_str},{clean_author},{clean_text},{video_url}"
    cmd = [
        "gws", "sheets", "+append",
        "--spreadsheet", TARGET_SHEET_ID,
        "--values", values
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True, shell=True)
        print("   ✅ 구글 시트 박제 완료 성공!")
    except subprocess.CalledProcessError as e:
        print(f"   ❌ 구글 시트 박제 실패: {e.stderr}")

def send_telegram_alert(author, text, video_url):
    """
    텔레그램 봇 API를 사용하여 악플 경고 알림을 전송합니다.
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("   ⚠️ 텔레그램 설정이 없어 봇 알림은 생략되었습니다. (.env 확인 필요)")
        return

    message = f"🚨 [사이버수사대 경수] 악플 발생 보고!\n\n"
    message += f"👤 작성자: {author}\n"
    message += f"📝 내용: {text}\n"
    message += f"🔗 영상 링크: {video_url}\n\n"
    message += f"✅ 구글 블랙리스트 시트에 증거로 자동 박제되었습니다."

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        print("   📱 텔레그램 긴급 보고 완료!")
    except requests.exceptions.HTTPError as e:
        print(f"   ❌ 텔레그램 긴급 보고 실패: {e}")

def send_emergency_email(total_malicious):
    """
    gws CLI를 통해 지정된 이메일로 비상 사태(DEFCON 1)를 보고합니다.
    """
    subject = "🚨 [긴급] 남양주백병원 유튜브 악플 폭주 감지!"
    body = f"대표님,\n\n현재 유튜브 채널 순찰 중 {total_malicious}건 이상의 악플이 연속 감지되었습니다.\n즉각 구글 시트를 확인하시고 대응 방향을 결정해주십시오.\n\n- 사이버수사대 경수 올림"
    
    cmd = [
        "gws", "gmail", "+send",
        "--to", "sunjongos@gmail.com",
        "--subject", subject,
        "--body", body
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True, shell=True)
        print("   📧 긴급 이메일(sunjongos@gmail.com) 발송 완료!")
    except subprocess.CalledProcessError as e:
        print(f"   ❌ 긴급 이메일 발송 실패: {e.stderr}")

def send_emergency_sms(total_malicious):
    """
    SMS 발송 로직 (임시 뼈대). 
    .env에 COOLSMS 키 등이 세팅되어 있다면 실제 발송되도록 짤 수 있습니다.
    """
    target_number = "01062095699"
    # 지금은 환경변수 SMS 키가 없으므로 로그만 남깁니다.
    print(f"   💬 긴급 문자(SMS) 수신처: {target_number} 발송 대기 (API 키 연동 필요)")
    print(f"   [문자내용] 백병원 유튜브 악플 {total_malicious}건 폭주! 시트 확인 요망!")

def extract_video_id(url_or_id):
    """
    URL이 들어오면 비디오 ID를 추출하고, ID 인 것 같으면 그대로 반환.
    """
    # youtube.com/watch?v=ID format
    match = re.search(r"v=([a-zA-Z0-9_-]{11})", url_or_id)
    if match:
        return match.group(1)
    # youtu.be/ID format
    match = re.search(r"youtu\.be/([a-zA-Z0-9_-]{11})", url_or_id)
    if match:
        return match.group(1)
    
    # 11자리 문자열이면 보통 ID로 취급
    if len(url_or_id) == 11:
        return url_or_id
    
    return url_or_id

def get_recent_videos(channel_id, max_results=5):
    """
    주어진 채널 ID의 최근 업로드된 영상 ID 목록을 가져옵니다.
    """
    print(f"📡 [경수 요원] 채널 ID '{channel_id}'의 최신 영상 탐지 중...")
    
    # 채널 정보에서 uploads 플레이리스트 ID를 먼저 가져옵니다.
    channel_url = f"https://www.googleapis.com/youtube/v3/channels?part=contentDetails&id={channel_id}&key={YOUTUBE_API_KEY}"
    try:
        req = requests.get(channel_url)
        req.raise_for_status()
        data = req.json()
        if not data.get("items"):
            print(f"   ❌ 오류: 채널({channel_id})을 찾을 수 없습니다.")
            return []
            
        uploads_playlist_id = data["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        
        # uploads 플레이리스트에서 최신 영상을 가져옵니다.
        playlist_url = f"https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId={uploads_playlist_id}&maxResults={max_results}&key={YOUTUBE_API_KEY}"
        
        req2 = requests.get(playlist_url)
        req2.raise_for_status()
        playlist_data = req2.json()
        
        video_ids = []
        for item in playlist_data.get("items", []):
            video_ids.append(item["snippet"]["resourceId"]["videoId"])
            
        print(f"   ✅ 탐지 완료! 최근 영상 {len(video_ids)}개를 확보했습니다.")
        return video_ids
    except Exception as e:
        print(f"   ❌ 채널 영상 확보 실패: {e}")
        return []

def scan_video_comments(video_id):
    """
    특정 유튜브 영상의 최신 댓글을 스캔합니다.
    """
    total_scanned = 0
    malicious_found = 0
    
    print(f"👮‍♂️ [경수 요원] 영상 ID '{video_id}' 수사 착수!")
    
    url = f"https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&videoId={video_id}&key={YOUTUBE_API_KEY}&maxResults=100"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        
        items = data.get("items", [])
        if not items:
            print("👮‍♂️ [경수 요원] 특이사항 없음. 해당 영상에 댓글이 없습니다.")
            return total_scanned, malicious_found

        for item in items:
            total_scanned += 1
            comment_snippet = item["snippet"]["topLevelComment"]["snippet"]
            author = comment_snippet["authorDisplayName"]
            text = comment_snippet["textDisplay"]
            published_at = comment_snippet["publishedAt"]
            
            # 포렌식 엔진 가동
            is_malicious, keyword = check_for_malicious_content(text)
            
            if is_malicious:
                malicious_found += 1
                print(f"🚨 [경보 발령] 악플 발견!")
                print(f"   - 작성자: {author}")
                print(f"   - 시간: {published_at}")
                print(f"   - 내용: {text}")
                print(f"   - 적발 키워드: {keyword}")
                
                video_url = f"https://www.youtube.com/watch?v={video_id}"
                print("   👉 블랙리스트 구글 시트에 로깅(박제) 시작...")
                log_to_google_sheet(author, text, keyword, video_url)
                
                print("   👉 텔레그램 알림 발송 중...")
                send_telegram_alert(author, text, video_url)
            else:
                pass
                
        print("👮‍♂️ [경수 요원] 1차 순찰 완료. 이상 무!")
        return total_scanned, malicious_found

    except requests.exceptions.HTTPError as e:
        print(f"❌ [시스템 에러] YouTube API 접근 실패: {e}")
        print("API 키가 유효한지 다시 확인해 주십시오.")
        return total_scanned, malicious_found
    except Exception as e:
        print(f"❌ 알 수 없는 오류 발생: {e}")
        return total_scanned, malicious_found

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YouTube Comment Scanner for Gyeongsu Cyber Guardian")
    parser.add_argument("--video-id", "--url", dest="video_id", help="단일 유튜브 영상 ID 또는 URL 검사 시 사용")
    parser.add_argument("--channel", dest="channel_id", help="특정 채널 ID의 최근 영상 5개 검사 시 사용")
    parser.add_argument("--all", action="store_true", help="watchlist.json에 등록된 모든 채널을 순찰할 때 사용")
    parser.add_argument("--defcon1", action="store_true", help="24시간 무한 루프 집중 감시 모드 활성화")
    
    args = parser.parse_args()
    
    if not YOUTUBE_API_KEY:
        print("❌ [경보] YOUTUBE_API_KEY 환경 변수가 없습니다. 수사를 진행할 수 없습니다.")
        exit(1)
        
    print("\n==================================================")
    print(" 🚨 [사이버수사대 경수] 유튜브 악플 순찰 시스템 가동")
    print("==================================================\n")
    
    if args.defcon1:
        print("🔥 [DEFCON 1 발령] 24시간 집중 감시 모드(무한 루프)를 가동합니다. (10분 간격 순찰)")
        print("   (경고: 이 모드는 터미널을 종료하기 전까지 멈추지 않습니다.)\n")
    
    # 랩퍼 함수(루프용) 정의
    def run_full_scan():
        watchlist_path = os.path.join(script_dir, "watchlist.json")
        try:
            with open(watchlist_path, "r", encoding="utf-8") as f:
                watchlist = json.load(f)
            
            channels = watchlist.get("channels", [])
            print(f"🚀 [경수 요원] 총 {len(channels)}개의 감시 대상(Risk List) 채널 일제 순찰을 시작합니다!\n")
            
            total_vid_count = 0
            total_comment_count = 0
            total_malicious_count = 0

            for channel in channels:
                print(f"🎯 [타겟] {channel['name']} ({channel['handle']})")
                recent_videos = get_recent_videos(channel["id"], max_results=5)
                
                for vid in recent_videos:
                    total_vid_count += 1
                    c_scanned, c_malicious = scan_video_comments(vid)
                    total_comment_count += c_scanned
                    total_malicious_count += c_malicious
                print("-" * 50)
                
            # 에스컬레이션(폭주 감지) 로직 - 예: 한 번 스캔에 3건 이상 나오면 폭주로 간주
            if total_malicious_count >= 3:
                print(f"\n🚨🚨🚨 [DEFCON 1] 악플 폭주 감지!! ({total_malicious_count}건) 🚨🚨🚨")
                send_emergency_email(total_malicious_count)
                send_emergency_sms(total_malicious_count)
            
            # 최종 요약 텔레그램 발송
            summary_msg = f"📊 [경수 요원 순찰 종료 보고]\n\n"
            summary_msg += f"✅ 타겟 채널: {len(channels)}개\n"
            summary_msg += f"✅ 검사 영상: {total_vid_count}개\n"
            summary_msg += f"🔍 스캔 댓글: 총 {total_comment_count}개\n"
            summary_msg += f"🚨 적발 악플: {total_malicious_count}건\n\n"
            
            if total_malicious_count == 0:
                summary_msg += f"방어선 이상 무! 클린합니다. ✨"
            else:
                summary_msg += f"악플이 적발되어 구글 시트에 모두 박제되었습니다."
            
            if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
                url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
                payload = {"chat_id": TELEGRAM_CHAT_ID, "text": summary_msg}
                requests.post(url, json=payload)
                print("   📱 텔레그램 요약 보고 발송 완료!")

        except Exception as e:
            print(f"❌ [에러] watchlist.json 파일을 읽거나 순찰 중 오류 발생: {e}")

    # 실행 분기
    if args.defcon1:
        while True:
            run_full_scan()
            print("\n💤 [경수 요원] 다음 순찰까지 대기합니다... (10분 뒤 재가동)\n")
            time.sleep(600)  # 10분 대기
    elif args.all:
        run_full_scan()
            
    elif args.channel_id:
        # 특정 채널 하나만 검사
        recent_videos = get_recent_videos(args.channel_id, max_results=5)
        for vid in recent_videos:
            scan_video_comments(vid)
            
    elif args.video_id:
        # 단일 비디오 검사
        extracted_id = extract_video_id(args.video_id)
        scan_video_comments(extracted_id)
    else:
        print("❌ [오류] 감시 대상이 지정되지 않았습니다. --video-id, --channel, --all, 또는 --defcon1을 사용하세요.")
        parser.print_help()
        parser.print_help()

