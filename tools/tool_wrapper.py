import json
import time
from functools import wraps

import requests


def standardize_tool_response(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return json.dumps({"success": True, "data": func(*args, **kwargs), "error": None}, indent=2)
        except requests.exceptions.RequestException as e:
            return json.dumps({"success": False, "data": None, "error": str(e), "error_type": "network_error"}, indent=2)
        except ValueError as e:
            return json.dumps({"success": False, "data": None, "error": str(e), "error_type": "validation_error"}, indent=2)
        except Exception as e:
            return json.dumps({"success": False, "data": None, "error": str(e), "error_type": "unexpected_error"}, indent=2)
    return wrapper


def with_retry(max_attempts=3, delay=1.0, backoff=2.0):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            current_delay = delay
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception:
                    if attempt < max_attempts - 1:
                        time.sleep(current_delay)
                        current_delay *= backoff
                    else:
                        raise
        return wrapper
    return decorator
