# retry_decorator_wth_exponential_backoff_and_jitter

A small, practical Python utility that provides a `retry` decorator with
exponential backoff and jitter. It's handy for retrying transient failures
when calling flaky network services, APIs, or other operations that can
occasionally fail and succeed again.

This repository contains:

- `retry.py`: The retry decorator (supports sync & async functions).
- `example.py`: A tiny script that demonstrates how to use the decorator.
- `requirements.txt`: Optional test dependencies.

Usage (quick):

```python
from retry import retry

@retry(tries=5, delay=0.5, backoff=2, jitter=0.25)
def my_function():
		...
```

Warnings and notes
- Be careful applying retries to non-idempotent operations (e.g. payments).
	Retrying can cause duplicate effects unless you handle idempotency.
- Exponential backoff increases total latency — design your timeouts and
	monitoring accordingly.
- Use sensible limits for `tries` and `max_delay` to avoid excessively long
	retry loops.

If you find bugs or want improvements, feel free to open an issue or a PR.

Created by Dreams — good luck, and happy retrying! :)

