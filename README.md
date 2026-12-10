# DIABLO IG INFO API — Vercel

Python serverless API for public Instagram profile information.

## Endpoint
- `/` — API status
- `/iginfo?username=instagram` — public profile lookup

## Lookup behavior
The API tries Instagram's public web profile response first and then falls back to Instaloader. It does not request an Instagram password or session from API users and does not expose private-account content.

## Deploy
Vercel automatically installs dependencies from `requirements.txt` and deploys `api/index.py`. The root `vercel.json` rewrites `/iginfo` to the function.

## Limitations
Instagram may rate-limit or block requests from serverless/cloud IP addresses, change its response format, or require authentication. The fallback improves compatibility but cannot guarantee availability. For a production service, use Meta's approved Instagram API where eligible.
