# Architecture
Browser (hash-routed pages in frontend/) -> FastAPI (backend/routes) -> SQLite + uploads/.

Tables: users 1-n sessions, users 1-n products, products 1-n documents, products 1-n services.

- Passwords: salted PBKDF2-SHA256. Login: random token in an HttpOnly, SameSite cookie.
- Every product, file and report query checks the owner.
- Warranty status is calculated from today's date on each request (expiring = 30 days or less).
- Reminders are in-app only. PDF reports are generated on demand, not saved to reports/.
- Built for local use; public hosting would need HTTPS, a Secure cookie and login rate limiting.
