import json
from typing import Any, Callable, Dict
from functools import wraps
import time
import requests


def standardize_tool_response(func: Callable) -> Callable:
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            result = func(*args, **kwargs)
            
            return json.dumps({
                "success": True,
                "data": result,
                "error": None,
                "error_type": None
            }, indent=2)
            
        except requests.exceptions.RequestException as e:
            return json.dumps({
                "success": False,
                "data": None,
                "error": str(e),
                "error_type": "network_error"
            }, indent=2)
            
        except ValueError as e:
            return json.dumps({
                "success": False,
                "data": None,
                "error": str(e),
                "error_type": "validation_error"
            }, indent=2)
            
        except Exception as e:
            return json.dumps({
                "success": False,
                "data": None,
                "error": str(e),
                "error_type": "unexpected_error"
            }, indent=2)
    
    return wrapper


def with_retry(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0):
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_error = None
            current_delay = delay
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    if attempt < max_attempts - 1:
                        time.sleep(current_delay)
                        current_delay *= backoff
                    else:
                        raise
            
            raise last_error
        
        return wrapper
    
    return decorator


def parse_tool_response(response: str) -> Dict[str, Any]:
    try:
        data = json.loads(response)
        if isinstance(data, dict) and "success" in data:
            return data
        else:
            return {
                "success": True,
                "data": data,
                "error": None,
                "error_type": None
            }
    except json.JSONDecodeError:
        return {
            "success": True,
            "data": response,
            "error": None,
            "error_type": None
        }
