import signal
import logging
import sys

logger = logging.getLogger(__name__)


class CleanupManager:
    def __init__(self):
        self.cleanup_handlers = []
        self.signal_handlers_registered = False

    def register_cleanup(self, handler, *args, **kwargs):
        self.cleanup_handlers.append((handler, args, kwargs))

    def execute_cleanup(self):
        logger.info("Executing cleanup handlers...")

        for handler, args, kwargs in reversed(self.cleanup_handlers):
            try:
                handler(*args, **kwargs)
            except Exception as e:
                logger.error(f"Error during cleanup: {e}")

        logger.info("Cleanup complete")

    def signal_handler(self, signum, frame):
        logger.info(f"Received signal {signum}, initiating cleanup...")
        self.execute_cleanup()
        sys.exit(0)

    def register_signal_handlers(self):
        if self.signal_handlers_registered:
            return

        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)

        self.signal_handlers_registered = True
        logger.info("Signal handlers registered")

    def __enter__(self):
        self.register_signal_handlers()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.execute_cleanup()
        return False


_global_cleanup_manager = None


def get_cleanup_manager():
    global _global_cleanup_manager
    if _global_cleanup_manager is None:
        _global_cleanup_manager = CleanupManager()
    return _global_cleanup_manager
