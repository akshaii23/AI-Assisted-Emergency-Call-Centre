"""
Shared slowapi Limiter instance for CallDesk AI.

Import `limiter` in route modules to apply per-endpoint rate limits.
The limiter must also be registered on `app.state.limiter` in main.py
(already done in create_app).
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
