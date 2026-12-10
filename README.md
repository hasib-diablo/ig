# IG INFO API — Vercel

Deploy this folder as a Vercel project. Vercel detects the Python function in `api/index.py`.

Test:
- `/`
- `/iginfo?username=instagram`

No Instagram login is requested from API users. The lookup uses Instaloader and Instagram may throttle, block, or require authentication, so results are not guaranteed. Private profile details are not exposed. For reliable production use, use Meta's approved API where eligible.
