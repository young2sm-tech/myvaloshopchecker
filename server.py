import re
import os
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Flask 앱 초기화 및 CORS 허용
app = Flask(__name__, static_folder='.')
CORS(app)

# 발로란트 비공식 API 및 라이엇 인증 엔드포인트
AUTH_URL = "https://auth.riotgames.com/api/v1/authorization"
ENTITLEMENTS_URL = "https://entitlements.auth.riotgames.com/api/token/v1"
USERINFO_URL = "https://auth.riotgames.com/userinfo"
SKINS_API_URL = "https://valorant-api.com/v1/weapons/skins?language=ko-KR"
VERSION_API_URL = "https://valorant-api.com/v1/version"

# 스킨 정보 메모리 캐시
SKIN_CACHE = {}

def get_riot_client_version():
    """최신 발로란트 클라이언트 버전 문자열을 가져옵니다."""
    try:
        res = requests.get(VERSION_API_URL, timeout=10)
        if res.status_code == 200:
            return res.json()["data"]["riotClientVersion"]
    except Exception:
        pass
    return "release-09.00-shipping-10-2600000"

def load_skin_database():
    """valorant-api.com에서 한글 스킨 이름, 이미지, 등급 정보를 캐싱합니다."""
    global SKIN_CACHE
    if SKIN_CACHE:
        return SKIN_CACHE

    try:
        res = requests.get(SKINS_API_URL, timeout=15)
        if res.status_code == 200:
            data = res.json()["data"]
            for skin in data:
                levels = skin.get("levels", [])
                if levels:
                    level_uuid = levels[0].get("uuid")
                    SKIN_CACHE[level_uuid] = {
                        "name": skin.get("displayName", "알 수 없는 스킨"),
                        "icon": levels[0].get("displayIcon") or skin.get("displayIcon"),
                        "tier_uuid": skin.get("contentTierUuid")
                    }
    except Exception as e:
        print(f"[경고] 스킨 데이터베이스 로드 실패: {e}")
    return SKIN_CACHE

def authenticate_riot(username, password):
    """라이엇 계정에 로그인하여 Access Token과 Entitlements Token을 발급받습니다."""
    session = requests.Session()
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "RiotClient/63.0.9.4909983.4789131 rso-auth (Windows;10;;Professional, x64)"
    }

    init_data = {
        "client_id": "play-valorant-web-prod",
        "nonce": "1",
        "redirect_uri": "https://playvalorant.com/opt_in",
        "response_type": "token id_token",
        "scope": "account openid"
    }
    res = session.post(AUTH_URL, json=init_data, headers=headers, timeout=10)
    if res.status_code != 200:
        raise Exception("라이엇 인증 서버 초기화에 실패했습니다.")

    auth_data = {
        "type": "auth",
        "username": username,
        "password": password,
        "remember": True,
        "language": "ko_KR"
    }
    res = session.put(AUTH_URL, json=auth_data, headers=headers, timeout=10)
    data = res.json()

    if data.get("type") == "multifactor":
        raise Exception("2단계 인증(MFA)이 설정된 계정입니다. 현재 버전에서는 2단계 인증을 지원하지 않습니다.")

    if "error" in data:
        raise Exception("아이디 또는 비밀번호가 올바르지 않습니다.")

    uri = data["response"]["parameters"]["uri"]
    pattern = re.compile(r"access_token=((?:[a-zA-Z]|\d|\.|-|_)*)")
    access_token = pattern.findall(uri)[0]

    headers["Authorization"] = f"Bearer {access_token}"
    ent_res = session.post(ENTITLEMENTS_URL, json={}, headers=headers, timeout=10)
    entitlements_token = ent_res.json()["entitlements_token"]

    user_res = session.get(USERINFO_URL, headers=headers, timeout=10)
    user_info = user_res.json()
    puuid = user_info["sub"]
    game_name = user_info.get("acct", {}).get("game_name", username)
    tag_line = user_info.get("acct", {}).get("tag_line", "")

    return {
        "access_token": access_token,
        "entitlements_token": entitlements_token,
        "puuid": puuid,
        "display_name": f"{game_name}#{tag_line}" if tag_line else game_name
    }

def fetch_storefront(auth_info, region="kr"):
    """실제 계정의 일일 상점 및 야시장 데이터를 조회합니다."""
    client_version = get_riot_client_version()
    puuid = auth_info["puuid"]
    
    store_url = f"https://pd.{region}.a.pvp.net/store/v3/storefront/{puuid}"
    headers = {
        "Authorization": f"Bearer {auth_info['access_token']}",
        "X-Riot-Entitlements-JWT": auth_info["entitlements_token"],
        "X-Riot-ClientPlatform": "ew0KCSJwbGF0Zm9ybVR5cGUiOiAiUEMiLA0KCSJwbGF0Zm9ybU9TIjogIldpbmRvd3MiLA0KCSJwbGF0Zm9ybU9TVmVyc2lvbiI6ICIxMC4wLjE5MDQyLjEuMjU2LjY0Yml0IiwNCgkicGxhdGZvcm1DaGlwc2V0IjogIlVua25vd24iDQp9",
        "X-Riot-ClientVersion": client_version
    }

    res = requests.post(store_url, headers=headers, json={}, timeout=10)
    if res.status_code != 200:
        raise Exception(f"상점 데이터를 불러오지 못했습니다. (HTTP {res.status_code})")

    return res.json()

@app.route('/')
def index():
    """프론트엔드 HTML 파일 제공"""
    return send_from_directory('.', 'valorant_shop.html')

@app.route('/api/store', methods=['POST'])
def get_store_api():
    """프론트엔드로부터 로그인 정보를 받아 실제 상점 데이터를 반환"""
    body = request.get_json() or {}
    username = body.get("username", "").strip()
    password = body.get("password", "").strip()
    region = body.get("region", "kr").strip()

    if not username or not password:
        return jsonify({"success": False, "error": "아이디와 비밀번호를 모두 입력해 주세요."}), 400

    try:
        skin_db = load_skin_database()
        auth_info = authenticate_riot(username, password)
        store_data = fetch_storefront(auth_info, region)

        daily_offers = store_data.get("SkinsPanelLayout", {}).get("SingleItemStoreOffers", [])
        remaining_seconds = store_data.get("SkinsPanelLayout", {}).get("SingleItemOffersRemainingDurationInSeconds", 0)
        
        daily_skins = []
        for offer in daily_offers:
            item_uuid = offer["OfferID"]
            vp_cost = offer["Cost"].get("85ad13f7-3d1b-5128-9eb2-7cd8ee0b5741", 0)
            info = skin_db.get(item_uuid, {"name": "알 수 없는 스킨", "icon": None})
            daily_skins.append({
                "id": item_uuid,
                "name": info["name"],
                "icon": info["icon"],
                "vp": vp_cost,
                "tier": "Daily"
            })

        night_market_skins = []
        bonus_store = store_data.get("BonusStore")
        if bonus_store and "BonusStoreOffers" in bonus_store:
            for offer in bonus_store["BonusStoreOffers"]:
                inner_offer = offer["Offer"]
                item_uuid = inner_offer["OfferID"]
                original_vp = inner_offer["Cost"].get("85ad13f7-3d1b-5128-9eb2-7cd8ee0b5741", 0)
                discount_percent = offer.get("DiscountPercent", 0)
                discount_vp = offer.get("DiscountCosts", {}).get("85ad13f7-3d1b-5128-9eb2-7cd8ee0b5741", original_vp)
                info = skin_db.get(item_uuid, {"name": "알 수 없는 스킨", "icon": None})
                
                night_market_skins.append({
                    "id": item_uuid,
                    "name": info["name"],
                    "icon": info["icon"],
                    "vp": original_vp,
                    "discount": discount_percent,
                    "discounted_vp": discount_vp,
                    "tier": "Night Market"
                })

        return jsonify({
            "success": True,
            "user": auth_info["display_name"],
            "remaining_seconds": remaining_seconds,
            "daily_skins": daily_skins,
            "night_market_skins": night_market_skins
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 401

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    load_skin_database()
    app.run(host='0.0.0.0', port=port, debug=False)
