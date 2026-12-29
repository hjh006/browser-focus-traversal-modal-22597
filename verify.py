#!/usr/bin/env python3
"""Harbor-compatible verifier entrypoint delegating directly to check.py (Order #22597 / Bid #86437)."""
from __future__ import annotations

import check

if __name__ == "__main__":
    check.main()
