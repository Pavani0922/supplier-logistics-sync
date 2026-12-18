
import unittest
from unittest.mock import patch, AsyncMock

from app.services.retry_service import RetryService


class TestRetryService(unittest.IsolatedAsyncioTestCase):

    async def test_successful_task(self):
        service = RetryService(max_retries=3)

        async def task():
            return "Success"

        result = await service.execute_with_retry(task)

        self.assertEqual(result, "Success")
        self.assertEqual(len(service.dead_letter_queue), 0)

    async def test_retry_then_success(self):
        service = RetryService(max_retries=3)
        attempts = {"count": 0}

        async def task():
            attempts["count"] += 1

            if attempts["count"] < 3:
                raise Exception("Temporary failure")

            return "Success"

        with patch(
            "app.services.retry_service.asyncio.sleep",
            new_callable=AsyncMock
        ) as mock_sleep:

            result = await service.execute_with_retry(task)

        self.assertEqual(result, "Success")
        self.assertEqual(attempts["count"], 3)
        self.assertEqual(mock_sleep.call_count, 2)

    async def test_failed_task_moves_to_dlq(self):
        service = RetryService(max_retries=2)

        async def failing_task():
            raise Exception("Supplier API unavailable")

        with patch(
            "app.services.retry_service.asyncio.sleep",
            new_callable=AsyncMock
        ) as mock_sleep:

            result = await service.execute_with_retry(failing_task)

        self.assertEqual(result["status"], "failed")
        self.assertEqual(len(service.dead_letter_queue), 1)
        self.assertEqual(mock_sleep.call_count, 2)


if __name__ == "__main__":
    unittest.main()
