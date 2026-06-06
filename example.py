"""Example usage for the retry decorator.

This script demonstrates both sync and async usage of the `retry` decorator
implemented in `retry.py`.
"""

import random
import logging
import asyncio

from retry import retry


logging.basicConfig(level=logging.INFO)


@retry(tries=5, delay=0.5, backoff=2, max_delay=5, jitter=0.3, exceptions=(ValueError,))
def flaky_sync() -> str:
	"""A sync function that fails randomly to demonstrate retries."""
	if random.random() < 0.7:
		raise ValueError("simulated transient error (sync)")
	return "sync success"


@retry(tries=4, delay=0.2, backoff=2, jitter=0.25, exceptions=(ValueError,))
async def flaky_async() -> str:
	"""An async function that fails randomly to demonstrate async retries."""
	if random.random() < 0.7:
		raise ValueError("simulated transient error (async)")
	return "async success"


def main() -> None:
	print("Running sync example...")
	try:
		result = flaky_sync()
		print("Result:", result)
	except Exception as exc:
		print("Sync failed after retries:", exc)

	print("\nRunning async example...")
	try:
		result = asyncio.run(flaky_async())
		print("Result:", result)
	except Exception as exc:
		print("Async failed after retries:", exc)


if __name__ == "__main__":
	main()

