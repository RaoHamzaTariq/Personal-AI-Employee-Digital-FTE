"""
Retry Handler for HamzAI
Implements retry logic following the decorator pattern from the hackathon guide.
"""
import time
import logging
from functools import wraps
from typing import Callable, Any, Type


class TransientError(Exception):
    """Custom exception for transient errors that should be retried."""
    pass


class AuthenticationError(Exception):
    """Custom exception for authentication errors."""
    pass


class LogicError(Exception):
    """Custom exception for logic errors."""
    pass


class DataError(Exception):
    """Custom exception for data errors."""
    pass


class SystemError(Exception):
    """Custom exception for system errors."""
    pass


def with_retry(max_attempts: int = 3, base_delay: float = 1.0, max_delay: float = 60.0, backoff_factor: float = 2.0):
    """
    Decorator to add retry logic with exponential backoff.

    Args:
        max_attempts: Maximum number of retry attempts
        base_delay: Initial delay between retries in seconds
        max_delay: Maximum delay between retries in seconds
        backoff_factor: Multiplier for exponential backoff
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            logger = logging.getLogger(f"HamzAI.RetryHandler.{func.__name__}")

            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except TransientError as e:
                    if attempt == max_attempts - 1:
                        logger.error(f"Function {func.__name__} failed after {max_attempts} attempts: {e}")
                        raise
                    delay = min(base_delay * (backoff_factor ** attempt), max_delay)
                    logger.warning(f"Attempt {attempt + 1} failed with transient error, retrying in {delay:.2f}s: {e}")
                    time.sleep(delay)
                except AuthenticationError as e:
                    logger.error(f"Authentication error in {func.__name__}, not retrying: {e}")
                    raise
                except (LogicError, DataError, SystemError) as e:
                    logger.error(f"Non-retryable error in {func.__name__}, not retrying: {e}")
                    raise
                except Exception as e:
                    # For generic exceptions, we'll implement a safety mechanism
                    if "timeout" in str(e).lower() or "network" in str(e).lower():
                        if attempt == max_attempts - 1:
                            logger.error(f"Function {func.__name__} failed after {max_attempts} attempts: {e}")
                            raise
                        delay = min(base_delay * (backoff_factor ** attempt), max_delay)
                        logger.warning(f"Attempt {attempt + 1} failed with network error, retrying in {delay:.2f}s: {e}")
                        time.sleep(delay)
                    else:
                        # Re-raise non-transient errors immediately
                        logger.error(f"Non-transient error in {func.__name__}, not retrying: {e}")
                        raise

            # This line should never be reached due to the return/raise logic above
            raise RuntimeError(f"Unexpected execution path in retry handler for {func.__name__}")
        return wrapper
    return decorator


def retry_with_exponential_backoff(
    func: Callable = None,
    *,
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 60.0,
    backoff_factor: float = 2.0,
    retryable_exceptions: tuple = (TransientError, TimeoutError)
):
    """
    Alternative retry decorator with more explicit control.

    Args:
        func: The function to wrap
        max_attempts: Maximum number of attempts
        initial_delay: Initial delay in seconds
        max_delay: Maximum delay in seconds
        backoff_factor: Factor by which to multiply delay after each attempt
        retryable_exceptions: Tuple of exceptions that should trigger a retry
    """
    if func is None:
        # Called with arguments
        return lambda f: retry_with_exponential_backoff(
            f,
            max_attempts=max_attempts,
            initial_delay=initial_delay,
            max_delay=max_delay,
            backoff_factor=backoff_factor,
            retryable_exceptions=retryable_exceptions
        )

    @wraps(func)
    def wrapper(*args, **kwargs):
        logger = logging.getLogger(f"HamzAI.RetryHandler.{func.__name__}")

        last_exception = None
        delay = initial_delay

        for attempt in range(max_attempts):
            try:
                result = func(*args, **kwargs)
                if attempt > 0:
                    logger.info(f"Function {func.__name__} succeeded after {attempt + 1} attempts")
                return result
            except retryable_exceptions as e:
                if attempt == max_attempts - 1:
                    logger.error(f"Function {func.__name__} failed after {max_attempts} attempts: {e}")
                    raise
                last_exception = e
                logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay:.2f}s...")
                time.sleep(delay)
                delay = min(delay * backoff_factor, max_delay)

        # This line should not be reached, but included for completeness
        if last_exception:
            raise last_exception

    return wrapper


# Example usage:
# @with_retry(max_attempts=5, base_delay=2)
# def example_api_call():
#     # Your API call logic here
#     pass