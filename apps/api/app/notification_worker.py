import asyncio
import logging
import os

from app.services.notification_manager import (
    notification_delivery_configured,
    run_message_queue_scheduler,
)


logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    if not notification_delivery_configured():
        logger.warning(
            "No shipment notification provider is configured; eligible "
            "messages will remain queued."
        )
    try:
        asyncio.run(run_message_queue_scheduler())
    except KeyboardInterrupt:
        logger.info("Shipment notification worker stopped.")


if __name__ == "__main__":
    main()
