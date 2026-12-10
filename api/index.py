from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json
import re
import html
import logging

USERNAME_RE = re.compile(r"^[A-Za-z0-9._]{1,30}$")


def normalize_user(user):
    if not isinstance(user, dict):
        return None

    user = user.get("user", user)
    if not isinstance(user, dict):
        return None

    username = user.get("username")
    if not username:
        return None

    edge_followed_by = user.get("edge_followed_by") or {}
    edge_follow = user.get("edge_follow") or {}
    edge_media = user.get("edge_owner_to_timeline_media") or {}

    def count(value, fallback):
        if isinstance(value, dict):
            return value.get("count", fallback)
        return value if isinstance(value, int) else fallback

    return {
        "status": "success",
        "platform": "Instagram",
        "username": username,
        "full_name": user.get("full_name", ""),
        "user_id": str(user.get("id") or user.get("pk") or ""),
        "profile_pic": user.get("profile_pic_url_hd") or user.get("profile_pic_url"),
        "bio": user.get("biography") or user.get("bio") or "",
        "external_url": user.get("external_url"),
        "followers": count(edge_followed_by, user.get("follower_count", 0)),
        "following": count(edge_follow, user.get("following_count", 0)),
        "posts": count(edge_media, user.get("media_count", 0)),
        "is_verified": bool(user.get("is_verified", False)),
        "is_private": bool(user.get("is_private", False)),
        "is_business_account": bool(user.get("is_business_account", False)),
        "business_category": user.get("category_name") or user.get("business_category_name")
    }


def lookup_with_instagram_web(username):
    import requests

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "X-IG-App-ID": "936619743392459",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://www.instagram.com/"
    }
    response = requests.get(
        "https://www.instagram.com/api/v1/users/web_profile_info/",
        params={"username": username},
        headers=headers,
        timeout=12
    )
    if response.status_code == 404:
        return None, "not_found"
    if response.status_code == 429:
        return None, "rate_limited"
    response.raise_for_status()

    payload = response.json()
    user = (
        payload.get("data", {}).get("user")
        or payload.get("user")
        or payload.get("graphql", {}).get("user")
    )
    result = normalize_user(user)
    return (result, None) if result else (None, "unavailable")


def lookup_with_instaloader(username):
    import instaloader

    loader = instaloader.Instaloader(
        quiet=True,
        download_pictures=False,
        download_videos=False,
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False
    )
    profile = instaloader.Profile.from_username(loader.context, username)
    return {
        "status": "success",
        "platform": "Instagram",
        "username": profile.username,
        "full_name": profile.full_name,
        "user_id": str(profile.userid),
        "profile_pic": profile.profile_pic_url,
        "bio": profile.biography,
        "external_url": profile.external_url or None,
        "followers": profile.followers,
        "following": profile.followees,
        "posts": profile.mediacount,
        "is_verified": profile.is_verified,
        "is_private": profile.is_private,
        "is_business_account": profile.is_business_account,
        "business_category": profile.business_category_name or None
    }


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/api/index", "/api/index.py"):
            username = parse_qs(parsed.query).get("username", [""])[0].strip().lstrip("@")
            if not username:
                return self.respond(200, {
                    "name": "DIABLO IG INFO API",
                    "status": "online",
                    "version": "2.0.0",
                    "usage": "/iginfo?username=instagram",
                    "methods": ["Instagram public web endpoint", "Instaloader fallback"]
                })
        elif parsed.path == "/iginfo":
            username = parse_qs(parsed.query).get("username", [""])[0].strip().lstrip("@")
            if not username:
                return self.respond(400, {"status": "error", "message": "username is required"})
        else:
            return self.respond(404, {"status": "error", "message": "Not found"})

        if not USERNAME_RE.fullmatch(username):
            return self.respond(400, {"status": "error", "message": "Invalid Instagram username"})

        # Try Instagram's public web profile response first, then Instaloader.
        errors = []
        try:
            result, reason = lookup_with_instagram_web(username)
            if result:
                return self.respond(200, result)
            if reason == "not_found":
                return self.respond(404, {"status": "error", "message": "Instagram profile not found"})
            if reason == "rate_limited":
                errors.append("web_rate_limited")
            else:
                errors.append("web_unavailable")
        except Exception as exc:
            logging.warning("Instagram web lookup failed: %s", type(exc).__name__)
            errors.append(type(exc).__name__)

        try:
            return self.respond(200, lookup_with_instaloader(username))
        except Exception as exc:
            try:
                import instaloader
                if isinstance(exc, instaloader.exceptions.ProfileNotExistsException):
                    return self.respond(404, {"status": "error", "message": "Instagram profile not found"})
                if isinstance(exc, instaloader.exceptions.PrivateProfileNotFollowedException):
                    return self.respond(403, {"status": "error", "message": "Private profile details are unavailable"})
                if isinstance(exc, instaloader.exceptions.TooManyRequestsException):
                    errors.append("instaloader_rate_limited")
                else:
                    errors.append(type(exc).__name__)
            except ImportError:
                errors.append("instaloader_not_installed")

            logging.warning("All Instagram lookup methods failed: %s", ",".join(errors))
            return self.respond(503, {
                "status": "error",
                "message": "Instagram blocked or unavailable from this server; try again later",
                "code": "INSTAGRAM_UNAVAILABLE"
            })

    def respond(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
