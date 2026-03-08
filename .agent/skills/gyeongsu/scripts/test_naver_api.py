import os
import requests
import json
from dotenv import load_dotenv

script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(script_dir))))
load_dotenv(os.path.join(project_root, '.env'))

client_id = os.getenv("NAVER_CLIENT_ID")
client_secret = os.getenv("NAVER_CLIENT_SECRET")

def test_naver_cafe_search():
    print("Testing Naver Cafe Search API...")
    url = "https://openapi.naver.com/v1/search/cafearticle.json"
    headers = {
        "X-Naver-Client-Id": client_id,
        "X-Naver-Client-Secret": client_secret
    }
    params = {
        "query": "남양주백병원",
        "display": 5,
        "sort": "date"
    }

    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        print(f"Total results found: {data.get('total')}")
        
        for item in data.get("items", []):
            print(f"- Title: {item.get('title')}")
            print(f"  Link: {item.get('link')}")
            print(f"  Cafe Name: {item.get('cafename')}")
            # print(f"  Description: {item.get('description')}")
            print("-" * 30)
            
    except requests.exceptions.HTTPError as e:
        print(f"HTTP Error: {e}")
        print(response.text)

if __name__ == "__main__":
    test_naver_cafe_search()
