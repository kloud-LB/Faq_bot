import json
import time
import httpx

from app.core.config import get_settings

_token_cache: dict = {"token": "", "expires_at": 0}


def get_access_token() -> str:
    """Get DingTalk API access token with simple cache."""
    if _token_cache["token"] and time.time() < _token_cache["expires_at"] - 60:
        return _token_cache["token"]

    settings = get_settings()
    url = "https://oapi.dingtalk.com/gettoken"
    resp = httpx.get(url, params={
        "appkey": settings.dingtalk_app_key,
        "appsecret": settings.dingtalk_app_secret,
    })
    data = resp.json()
    if data.get("errcode") != 0:
        raise RuntimeError(f"Failed to get DingTalk token: {data}")

    _token_cache["token"] = data["access_token"]
    _token_cache["expires_at"] = time.time() + data.get("expires_in", 7200)
    return _token_cache["token"]


def get_user_info_by_code(auth_code: str) -> dict:
    """Exchange DingTalk OAuth auth_code for user info (免登)."""
    token = get_access_token()
    url = "https://oapi.dingtalk.com/topapi/v2/user/getuserinfo"
    resp = httpx.post(url, json={"code": auth_code}, params={
        "access_token": token,
    })
    data = resp.json()
    if data.get("errcode") != 0:
        raise RuntimeError(f"Failed to get user info: {data}")
    result = data.get("result", {})
    userid = result.get("userid", "")
    if userid:
        detail = get_user_detail(userid)
        result.update(detail)
    return result


def get_user_detail(user_id: str) -> dict:
    token = get_access_token()
    url = "https://oapi.dingtalk.com/topapi/v2/user/get"
    resp = httpx.post(url, json={"userid": user_id}, params={
        "access_token": token,
    })
    data = resp.json()
    if data.get("errcode") != 0:
        return {}
    return data.get("result", {})


def send_message_via_webhook(session_webhook: str, message: dict) -> bool:
    """Reply to a conversation via session webhook."""
    try:
        resp = httpx.post(session_webhook, json=message, timeout=10)
        data = resp.json()
        return data.get("errcode") == 0
    except Exception:
        return False


def send_text_via_webhook(session_webhook: str, text: str) -> bool:
    return send_message_via_webhook(session_webhook, {
        "msgtype": "text",
        "text": {"content": text},
    })


def send_markdown_via_webhook(session_webhook: str, title: str, text: str) -> bool:
    return send_message_via_webhook(session_webhook, {
        "msgtype": "markdown",
        "markdown": {"title": title, "text": text},
    })


def send_action_card(
    session_webhook: str,
    title: str,
    text: str,
    buttons: list[dict],
    orientation: str = "0",
) -> bool:
    """
    Send an action card with buttons.
    Each button: {"title": "按钮文字", "actionURL": "https://..."}
    """
    return send_message_via_webhook(session_webhook, {
        "msgtype": "action_card",
        "action_card": {
            "title": title,
            "text": text,
            "btn_orientation": orientation,
            "btns": buttons,
        },
    })


def send_work_notification(user_id: str, title: str, content: str, url: str = "") -> bool:
    """Send a work notification to a specific user."""
    token = get_access_token()
    msg = {
        "msgtype": "text",
        "text": {"content": f"{title}\n\n{content}"},
    }
    body = {
        "agent_id": get_settings().dingtalk_app_key,
        "userid_list": user_id,
        "msg": msg,
    }
    try:
        url_api = "https://oapi.dingtalk.com/topapi/message/corpconversation/asyncsend_v2"
        resp = httpx.post(url_api, json=body, params={"access_token": token}, timeout=10)
        data = resp.json()
        return data.get("errcode") == 0
    except Exception:
        return False
