"""
AI Service client for task creation and query.
"""
import hashlib
import time
from typing import Optional, Dict, Any
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from app.config import get_settings
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class AIServiceClient:
    """Client for AI service API calls with connection pooling."""

    def __init__(self):
        """Initialize AI service client with connection pool."""
        self.base_url = settings.AI_SERVER_URL
        self.app_key = settings.AI_APP_KEY
        self.app_secret = settings.AI_APP_SECRET

        # Create session for connection reuse
        self._session = requests.Session()

        # Configure retry strategy
        retry_strategy = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[502, 503, 504],
            allowed_methods=["POST"],
        )

        # Configure connection pool
        adapter = HTTPAdapter(
            pool_connections=10,   # Number of connection pools to cache
            pool_maxsize=100,      # Maximum connections per pool
            max_retries=retry_strategy,
        )

        self._session.mount("http://", adapter)
        self._session.mount("https://", adapter)

    def _get_headers(self) -> Dict[str, str]:
        """Generate authentication headers."""
        timestamp = int(time.time())
        sign_str = self.app_key + self.app_secret + str(timestamp)
        signature = hashlib.md5(sign_str.encode('utf-8')).hexdigest()

        return {
            "Content-Type": "application/json",
            "x-key": self.app_key,
            "x-signature": signature,
            "x-timestamp": str(timestamp),
        }

    def create_task(
        self,
        task_id: str,
        model_name: str,
        task_type: str,
        params: Dict[str, Any],
        user_name: str,
    ) -> Dict[str, Any]:
        """Create an AI task."""
        url = f"{self.base_url}/aigc/v1/task/createAiTask"
        body = {
            "taskId": task_id,
            "modelName": model_name,
            "taskType": task_type,
            "params": params,
            "userName": user_name,
            "taskPriority": -1,
        }

        headers = self._get_headers()
        response = self._session.post(url, json=body, headers=headers, timeout=30)
        response.raise_for_status()

        result = response.json()
        logger.info(
            "AI task created",
            task_id=task_id,
            model_name=model_name,
            successful=result.get("successful"),
        )
        return result

    def query_task(
        self,
        task_id: str,
        task_pid: Optional[str] = None,
        model_name: Optional[str] = None,
        task_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Query AI task information."""
        url = f"{self.base_url}/aigc/v1/task/new/getAiTask"
        body = {"taskId": task_id}

        if task_pid:
            body["taskPid"] = task_pid
        if model_name:
            body["modelName"] = model_name
        if task_type:
            body["taskType"] = task_type

        headers = self._get_headers()
        response = self._session.post(url, json=body, headers=headers, timeout=30)
        response.raise_for_status()

        result = response.json()
        logger.info(
            "AI task queried",
            task_id=task_id,
            successful=result.get("successful"),
            state=result.get("data", {}).get("state"),
        )
        return result

    def close(self) -> None:
        """Close the session and release connections."""
        self._session.close()
        logger.info("AI service client session closed")


# Global client instance
_client: Optional[AIServiceClient] = None


def get_ai_client() -> AIServiceClient:
    """Get AI service client instance (singleton)."""
    global _client
    if _client is None:
        _client = AIServiceClient()
    return _client


def close_ai_client() -> None:
    """Close AI service client and release connections."""
    global _client
    if _client is not None:
        _client.close()
        _client = None
