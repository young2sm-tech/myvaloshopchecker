import re
import os
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Flask 앱 초기화 및 CORS 허용
app = Flask(__name__, static_folder='.')
CORS(app)

# 발로란트 비공식 API 및 라이엇 인증 엔드포인트
ENTITLEMENTS_URL = "https://entitlements.auth.riotgames.com/api/token/v1"
USERINFO_URL = "https://auth.riotgames.com/userinfo"
PAS_GEO_URL = "https://riot-geo.pas.si.riotgames.com/pas/v1/product/valorant"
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

def authenticate_with_token(token_input):
    """사용자가 붙여넣은 리다이렉트 URL(또는 토큰)에서 인증 정보를 추출합니다."""
    # URL 안에 포함된 access_token 추출 (직접 토큰만 붙여넣은 경우도 지원)
    access_match = re.search(r"access_token=([^&\s]+)", token_input)
    access_token = access_match.group(1) if access_match else token_input.strip()

    if not access_token or not access_token.startswith("eyJ"):
        raise Exception("올바른 로그인 주소가 아닙니다. 로그인 완료 후 주소창의 전체 주소를 복사해 붙여넣어 주세요.")

    id_match = re.search(r"id_token=([^&\s]+)", token_input)
    id_token = id_match.group(1) if id_match else None

    session = requests.Session()
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}",
        "User-Agent": "RiotClient/63.0.9.4909983.4789131 rso-auth (Windows;10;;Professional, x64)"
    }

    # 1. Entitlements Token 발급
    ent_res = session.post(ENTITLEMENTS_URL, json={}, headers=headers, timeout=10)
    if ent_res.status_code != 200 or "entitlements_token" not in ent_res.json():
        raise Exception("토큰이 만료되었거나 유효하지 않습니다. 1단계 로그인을 다시 진행해 주세요.")
    entitlements_token = ent_res.json()["entitlements_token"]

    # 2. 유저 PUUID 및 닉네임#태그 조회
    user_res = session.get(USERINFO_URL, headers=headers, timeout=10)
    if user_res.status_code != 200:
        raise Exception("유저 정보를 불러오지 못했습니다.")
    user_info = user_res.json()
    puuid = user_info["sub"]
    game_name = user_info.get("acct", {}).get("game_name", "Player")
    tag_line = user_info.get("acct", {}).get("tag_line", "")

    # 3. 계정 실제 서버 지역(kr, ap 등) 자동 감지
    detected_region = "kr"
    if id_token:
        try:
            geo_res = session.put(PAS_GEO_URL, json={"id_token": id_token}, headers=headers, timeout=10)
            if geo_res.status_code == 200:
                live_shard = geo_res.json().get("affinities", {}).get("live")
                if live_shard:
                    detected_region = live_shard
        except Exception:
            pass

    return {
        "access_token": access_token,
        "entitlements_token": entitlements_token,
        "puuid": puuid,
        "region": detected_region,
        "display_name": f"{game_name}#{tag_line}" if tag_line else game_name
    }

def fetch_storefront(auth_info, region="auto"):
    """실제 계정의 일일 상점 및 야시장 데이터를 조회합니다."""
    client_version = get_riot_client_version()
    puuid = auth_info["puuid"]
    shard = auth_info.get("region", "kr") if region == "auto" else region
    
    headers = {
        "Authorization": f"Bearer {auth_info['access_token']}",
        "X-Riot-Entitlements-JWT": auth_info["entitlements_token"],
        "X-Riot-ClientPlatform": "ew0KCSJwbGF0Zm9ybVR5cGUiOiAiUEMiLA0KCSJwbGF0Zm9ybU9TIjogIldpbmRvd3MiLA0KCSJwbGF0Zm9ybU9TVmVyc2lvbiI6ICIxMC4wLjE5MDQyLjEuMjU2LjY0Yml0IiwNCgkicGxhdGZvcm1DaGlwc2V0IjogIlVua25vd24iDQp9",
        "X-Riot-ClientVersion": client_version
    }

    # Storefront v3 POST 호출 (실패 시 v2 GET 폴백)
    store_v3_url = f"https://pd.{shard}.a.pvp.net/store/v3/storefront/{puuid}"
    res = requests.post(store_v3_url, headers=headers, json={}, timeout=10)
    if res.status_code != 200:
        store_v2_url = f"https://pd.{shard}.a.pvp.net/store/v2/storefront/{puuid}"
        res = requests.get(store_v2_url, headers=headers, timeout=10)

    if res.status_code != 200:
        raise Exception(f"상점 데이터를 불러오지 못했습니다. 서버 지역({shard})을 확인해 주세요. (HTTP {res.status_code})")

    return res.json()

@app.route('/')
def index():
    """프론트엔드 HTML 파일 제공"""
    return send_from_directory('.', 'valorant_shop.html')

@app.route('/api/store', methods=['POST'])
def get_store_api():
    """프론트엔드로부터 토큰 URL을 받아 실제 상점 데이터를 반환"""
    body = request.get_json() or {}
    token_url = body.get("token_url", "").strip()
    region = body.get("region", "auto").strip()

    if not token_url:
        return jsonify({"success": False, "error": "복사한 로그인 주소를 붙여넣어 주세요."}), 400

    try:
        skin_db = load_skin_database()
        auth_info = authenticate_with_token(token_url)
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
