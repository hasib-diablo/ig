from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json, re

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)

        # Vercel may preserve the requested path or expose the rewrite target.
        if parsed.path in ("/", "/api/index", "/api/index.py"):
            username = parse_qs(parsed.query).get("username", [""])[0].strip().lstrip("@")
            if not username:
                return self.respond(200, {
                    "name": "DIABLO IG INFO API",
                    "status": "online",
                    "version": "1.1.0",
                    "usage": "/iginfo?username=instagram"
                })
        elif parsed.path == "/iginfo":
            username = parse_qs(parsed.query).get("username", [""])[0].strip().lstrip("@")
            if not username:
                return self.respond(400, {"status": "error", "message": "username is required"})
        else:
            return self.respond(404, {"status": "error", "message": "Not found"})

        if not re.fullmatch(r"[A-Za-z0-9._]{1,30}", username):
            return self.respond(400, {"status": "error", "message": "Invalid Instagram username"})

        try:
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
            return self.respond(200, {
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
            })
        except instaloader.exceptions.ProfileNotExistsException:
            return self.respond(404, {"status": "error", "message": "Instagram profile not found"})
        except instaloader.exceptions.PrivateProfileNotFollowedException:
            return self.respond(403, {"status": "error", "message": "Private profile details are unavailable"})
        except instaloader.exceptions.TooManyRequestsException:
            return self.respond(429, {"status": "error", "message": "Instagram rate limit reached; try later"})
        except Exception as exc:
            self.log_error("Instagram lookup failed: %s", type(exc).__name__)
            return self.respond(503, {
                "status": "error",
                "message": "Instagram lookup unavailable or temporarily blocked; try later"
            })

    def respond(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
