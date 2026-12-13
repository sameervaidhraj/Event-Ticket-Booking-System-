# Test report

**Command:** `python -m pytest -q`  
**Result:** 7 passed, 0 failed  
**Date:** 2026-12-13

The suite covers registration and login, regular-user role enforcement and protected admin routes, unique event codes, invalid and oversubscribed ticket requests, atomic inventory updates, booking price snapshots, cancellation ownership and seat restoration, search filters, event updates, adding seats, rejecting bookings for past events, and preserving booking history on event deletion.

The run emitted seven upstream httpx deprecation warnings from the installed FastAPI TestClient integration; they did not affect the result.
