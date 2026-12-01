import hmac
import os
from functools import wraps

from flask import jsonify, request


def camera_api_key_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        configured_key = os.environ.get("BEE_API_KEY", "")
        request_key = request.headers.get("X-API-Key", "")

        if not configured_key:
            return jsonify({"status": "Camera API key is not configured"}), 503
        if not request_key or not hmac.compare_digest(request_key, configured_key):
            return jsonify({"status": "Invalid camera API key"}), 401

        return view(*args, **kwargs)

    return wrapped_view
