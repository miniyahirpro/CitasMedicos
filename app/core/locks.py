from contextlib import contextmanager
from typing import Generator

from redis import Redis
from redis.exceptions import LockError, RedisError

from app.core.config import get_settings


class LockAcquisitionError(Exception):
    pass


class DistributedSlotLock:
    def __init__(
        self,
        redis_url: str,
        lock_timeout: int = 10,
        blocking_timeout: int = 3,
    ) -> None:
        self.redis = Redis.from_url(redis_url, decode_responses=True)
        self.lock_timeout = lock_timeout
        self.blocking_timeout = blocking_timeout

    @contextmanager
    def lock_slot(self, slot_key: str) -> Generator[None, None, None]:
        lock = self.redis.lock(
            name=f"appointment-slot:{slot_key}",
            timeout=self.lock_timeout,
            blocking_timeout=self.blocking_timeout,
        )
        try:
            acquired = lock.acquire()
        except RedisError as exc:
            raise LockAcquisitionError("Redis no disponible para control de concurrencia") from exc
        if not acquired:
            raise LockAcquisitionError("No fue posible adquirir el candado distribuido")
        try:
            yield
        finally:
            try:
                lock.release()
            except (LockError, RedisError):
                pass


slot_lock = DistributedSlotLock(get_settings().redis_url)
