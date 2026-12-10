# DIABLO IG INFO API — Vercel

Python serverless Instagram public-profile lookup.

## Endpoints
- `/` — API status and usage
- `/iginfo?username=instagram` — public profile lookup

## Deploy
Vercel deploys the Python function at `api/index.py`. The root `vercel.json` explicitly rewrites `/iginfo` and `/` to that function.

## Limitations
No Instagram password or session is requested from API users. Instaloader access is not guaranteed: Instagram can throttle requests, require authentication, or change its site. Private profile details are not exposed. For production reliability, use Meta's approved API where eligible.
