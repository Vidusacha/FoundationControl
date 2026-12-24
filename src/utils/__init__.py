import time
import functools
import logging
import threading
from typing import Any, Callable, TypeVar, Optional

from .environment import validate_environment

T = TypeVar("T")

logger = logging.getLogger(__name__)

def run_with_timeout(func: Callable[..., T], timeout: float, *args: Any, **kwargs: Any) -> T:
    """
    Runs a function in a separate thread and enforces a timeout.
    Returns the function's result if successful, or raises TimeoutError.
    """
    result: list[Any] = [None]
    exception: list[Exception] = [None]
    
    def wrapper():
        try:
            result[0] = func(*args, **kwargs)
        except Exception as e:
            exception[0] = e
    
    thread = threading.Thread(target=wrapper)
    thread.start()
    thread.join(timeout)
    
    if thread.is_alive():
        raise TimeoutError(f"Function {func.__name__} timed out after {timeout}s")
    
    if exception[0]:
        raise exception[0]
        
    return result[0]

def retry_call(func: Callable[..., T], max_retries: int, delay: float, exceptions: tuple[type[Exception], ...] = (Exception,), timeout: Optional[float] = None, *args: Any, **kwargs: Any) -> T:
    """
    Executes a function with retries.
    
    :param func: The function to call.
    :param max_retries: Maximum number of retries.
    :param delay: Delay between retries in seconds.
    :param exceptions: Tuple of exception types to catch and retry.
    :param timeout: Optional timeout in seconds for each attempt.
    :param args: Positional arguments for func.
    :param kwargs: Keyword arguments for func.
    """
    last_exception = None
    for attempt in range(max_retries + 1):
        try:
            if timeout is not None:
                return run_with_timeout(func, timeout, *args, **kwargs)
            else:
                return func(*args, **kwargs)
        except exceptions as e:
            last_exception = e
            if attempt < max_retries:
                logger.warning(
                    "Attempt %d/%d failed for %s: %s. Retrying in %.1fs...",
                    attempt + 1, max_retries, func.__name__, e, delay
                )
                time.sleep(delay)
            else:
                logger.error(
                    "All %d attempts failed for %s: %s",
                    max_retries, func.__name__, e
                )
        except TimeoutError as e:
            last_exception = e
            if attempt < max_retries:
                logger.warning(
                    "Attempt %d/%d timed out for %s. Retrying in %.1fs...",
                    attempt + 1, max_retries, func.__name__, delay
                )
                time.sleep(delay)
            else:
                logger.error(
                    "All %d attempts timed out for %s",
                    max_retries, func.__name__
                )
        except Exception as e:
            # If it's not in the specified exceptions, and not a TimeoutError, re-raise immediately
            # unless we want to retry everything. The default is (Exception,) so it's usually everything.
            # But if we want to be strict:
            if not isinstance(e, exceptions) and not isinstance(e, TimeoutError):
                 raise e
            last_exception = e
            if attempt < max_retries:
                logger.warning(
                    "Attempt %d/%d failed for %s: %s. Retrying in %.1fs...",
                    attempt + 1, max_retries, func.__name__, e, delay
                )
                time.sleep(delay)
            else:
                logger.error(
                    "All %d attempts failed for %s: %s",
                    max_retries, func.__name__, e
                )
    if last_exception:
        raise last_exception
    raise RuntimeError(f"Unexpected failure in retry_call for {func.__name__}")

def retry(max_retries: int = 3, delay: float = 2.0, exceptions: tuple[type[Exception], ...] = (Exception,)):
    """
    A simple retry decorator.
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            return retry_call(func, max_retries, delay, exceptions, *args, **kwargs)
        return wrapper
    return decorator

# Re-export environment validation if needed
validate_environment = validate_environment
