"""Vercel entry point for POST /api/results. Reuses the logic in server.py."""
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from server import Handler  # noqa: E402


class handler(BaseHTTPRequestHandler):
    do_POST = Handler.do_POST
