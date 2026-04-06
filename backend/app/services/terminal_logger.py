import redis
import json
from datetime import datetime
from app.core.config import settings

redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)

class TerminalLogger:
    @staticmethod
    def log(bot_id: str, action: str, details: str = "", model: str = "", cost: float = 0.0):
        """
        Emits a log message to a Redis pub/sub channel.
        The frontend will subscribe to this via WebSockets.
        """
        log_entry = {
            "bot_id": bot_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "action": action,
            "details": details,
            "model": model,
            "cost": cost
        }

        # Publish to the 'terminal_logs' channel
        redis_client.publish('terminal_logs', json.dumps(log_entry))

        # Optionally, keep a short history in a Redis list
        redis_client.lpush('terminal_logs_history', json.dumps(log_entry))
        redis_client.ltrim('terminal_logs_history', 0, 99) # Keep last 100
