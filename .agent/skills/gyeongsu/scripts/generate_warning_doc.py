import os
import argparse
from datetime import datetime

def generate_warning_doc(author, platform, content):
    """
    악플러에 대한 정보통신망법 위반 법적 조치 사전 경고장(HTML)을 생성합니다.
    """
    today = datetime.now().strftime("%Y년 %m월 %d일")
    
    html_template = f"""
    <!DOCTYPE html>
    <html lang="ko">
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: 'Malgun Gothic', sans-serif; padding: 50px; line-height: 1.6; color: #333; }}
            .header {{ text-align: center; font-size: 24px; font-weight: bold; margin-bottom: 40px; color: #d32f2f; }}
            .info-box {{ border: 2px solid #333; padding: 20px; background-color: #f9f9f9; margin-bottom: 30px; }}
            .content {{ font-size: 16px; margin-bottom: 40px; text-align: justify; }}
            .footer {{ text-align: right; font-size: 18px; font-weight: bold; margin-top: 50px; }}
            .highlight {{ color: #d32f2f; font-weight: bold; }}
            .signature {{ margin-top: 40px; text-align: center; border-top: 2px solid #333; padding-top: 20px; }}
        </style>
    </head>
    <body>
        <div class="header">정보통신망 이용촉진 및 정보보호 등에 관한 법률 위반 조치 (사전 경고)</div>
        
        <div class="info-box">
            <p><strong>발신:</strong> 남양주백병원 사이버대응팀 (대리인: 사이버수사대 경수 요원)</p>
            <p><strong>수신:</strong> {author} 님 (플랫폼: {platform})</p>
            <p><strong>적발 일자:</strong> {today}</p>
        </div>

        <div class="content">
            <p>귀하께서 <strong>{platform}</strong> 상에 작성하신 아래의 게시물(또는 댓글)은 당 병원(남양주백병원)의 명예를 심각하게 훼손하고 허위사실을 유포하여 병원의 정상적인 업무를 방해하는 행위로 간주되었습니다.</p>
            
            <div style="padding: 15px; border-left: 5px solid #d32f2f; background-color: #ffebee; margin: 20px 0;">
                <em>" {content} "</em>
            </div>

            <p>해당 행위는 <strong>정보통신망 이용촉진 및 정보보호 등에 관한 법률 제70조 (사이버 명예훼손)</strong> 및 <strong>형법 제314조 (업무방해)</strong>에 의거하여 형사 처벌의 대상이 될 수 있으며, 향후 무관용 원칙에 따른 민/형사상의 법적 조치가 진행될 수 있음을 엄중히 경고합니다.</p>
            
            <p class="highlight">본 경고문을 수신한 즉시 해당 게시물을 자진 삭제하시길 권고합니다.</p>
            <p>본 통보 이후에도 게시물이 유지되거나 유사한 비방 행위가 지속/확산될 경우, 당 병원은 기 확보된 채증 자료(IP, 로그 기록, 캡처본 등 구글 시트 징수본)를 바탕으로 관할 수사 기관에 정식 고소장을 제출할 예정입니다.</p>
        </div>

        <div class="footer">
            2026년 {datetime.now().strftime("%m월 %d일")}<br>
            <strong>남양주백병원 원무과 및 홍보팀</strong>
        </div>
        
        <div class="signature">
            ※ 본 문서는 사이버 방어 시스템에 의해 자동 채증되어 발송된 공식 법적 경고문 초안입니다. (담당 요원: 경수)
        </div>
    </body>
    </html>
    """
    
    # 바탕화면에 저장
    desktop = os.path.join(os.path.join(os.environ['USERPROFILE']), 'Desktop')
    filename = f"[경고장]_남양주백병원_{author}_{datetime.now().strftime('%H%M%S')}.html"
    filepath = os.path.join(desktop, filename)
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html_template)
        
    print(f"\n✅ [경수 요원] 바탕화면에 악플러({author})를 향한 법적 경고장(HTML)이 생성되었습니다!")
    print(f"👉 파일 위치: {filepath}")
    print("👉 해당 파일을 열어 크롬에서 'PDF로 인쇄'를 누르시면 완벽한 경고장 PDF가 완성됩니다.\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Legal Warning Document against Malicious Commenters")
    parser.add_argument("--author", help="악플러 닉네임 또는 아이디", default="악플러(성명불상)")
    parser.add_argument("--platform", help="플랫폼 명 (유튜브, 네이버 카페 등)", default="유튜브/네이버")
    parser.add_argument("--content", help="적발된 악성 댓글 내용", required=True)
    
    args = parser.parse_args()
    
    generate_warning_doc(args.author, args.platform, args.content)
