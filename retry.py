"""Retry decorator with exponential backoff and jitter.

This module provides a flexible `retry` decorator that supports both
sync and async callables. Use it to retry transient failures with
exponential backoff and a configurable jitter to avoid thundering-herd
effects.

Example:
	@retry(tries=5, delay=0.5, backoff=2, jitter=0.25)
	def flaky():
		...

The decorator logs retries by default; pass your own `logger` to control the
destination or set it to `None` to disable logging.
"""

import time
import random
import logging
import functools
import asyncio
from typing import Callable, Optional, Tuple, Type, Any

__all__ = ["retry"]

ExceptionTypes = Tuple[Type[BaseException], ...]

def _default_logger() -> logging.Logger:
	logger = logging.getLogger("retry")
	if not logger.handlers:
		# Basic configuration if user hasn't configured logging
		handler = logging.StreamHandler()
		formatter = logging.Formatter("%(asctime)s %(levelname)s: %(message)s")
		handler.setFormatter(formatter)
		logger.addHandler(handler)
		logger.setLevel(logging.WARNING)
	return logger


def retry(
	tries: int = 3,
	exceptions: ExceptionTypes = (Exception,),
	delay: float = 1.0,
	max_delay: float = 60.0,
	backoff: float = 2.0,
	jitter: float = 0.1,
	logger: Optional[logging.Logger] = None,
	on_retry: Optional[Callable[[int, BaseException, float], None]] = None,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
	"""Return a decorator that retries a function on specified exceptions.

	Args:
		tries: Maximum attempts (including the first call). Must be >= 1.
		exceptions: Exception types that should trigger a retry.
		delay: Initial delay in seconds before the first retry.
		max_delay: Upper bound on the delay between retries.
		backoff: Multiplier applied to the delay after each failed attempt.
		jitter: Fractional jitter to apply to computed delay (0..1). The
			actual sleep is `delay * (1 + uniform(-jitter, jitter))`.
		logger: Optional `logging.Logger` used to log retry attempts. If None
			the module default logger is used.
		on_retry: Optional callback called before sleeping with signature
			`(attempt_number, exception, next_delay)`.

	Returns:
		A decorator that can be applied to sync or async functions.
	"""

	if tries < 1:
		raise ValueError("tries must be >= 1")
	if delay < 0:
		raise ValueError("delay must be non-negative")
	if backoff < 1:
		raise ValueError("backoff must be >= 1")
	if not (0 <= jitter <= 1):
		raise ValueError("jitter must be between 0 and 1")

	log = logger if logger is not None else _default_logger()

	def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
		is_coro = asyncio.iscoroutinefunction(func)

		@functools.wraps(func)
		def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
			attempt = 1
			current_delay = delay
			while True:
				try:
					return func(*args, **kwargs)
				except exceptions as exc:  # type: ignore[misc]
					if attempt >= tries:
						# re-raise the last exception
						raise
					# compute delay with jitter
					jitter_factor = random.uniform(-jitter, jitter)
					sleep_time = min(max_delay, current_delay)
					sleep_time = max(0.0, sleep_time * (1.0 + jitter_factor))
					try:
						log.warning(
							"Attempt %d/%d failed with %s; retrying in %.2fs",
							attempt,
							tries,
							exc,
							sleep_time,
						)
					except Exception:
						# Logging should never break retry logic
						pass
					if on_retry:
						try:
							on_retry(attempt, exc, sleep_time)
						except Exception:
							pass
					time.sleep(sleep_time)
					attempt += 1
					current_delay = current_delay * backoff

		@functools.wraps(func)
		async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
			attempt = 1
			current_delay = delay
			while True:
				try:
					return await func(*args, **kwargs)
				except exceptions as exc:  # type: ignore[misc]
					if attempt >= tries:
						raise
					jitter_factor = random.uniform(-jitter, jitter)
					sleep_time = min(max_delay, current_delay)
					sleep_time = max(0.0, sleep_time * (1.0 + jitter_factor))
					try:
						log.warning(
							"Attempt %d/%d failed with %s; retrying in %.2fs",
							attempt,
							tries,
							exc,
							sleep_time,
						)
					except Exception:
						pass
					if on_retry:
						try:
							on_retry(attempt, exc, sleep_time)
						except Exception:
							pass
					await asyncio.sleep(sleep_time)
					attempt += 1
					current_delay = current_delay * backoff

		return async_wrapper if is_coro else sync_wrapper

	return decorator

