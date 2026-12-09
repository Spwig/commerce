"""
Push Notification Service for Admin API

Handles sending push notifications to registered merchant devices
via the Spwig push notification service (push.spwig.com).
"""

import logging
from typing import Any

from django.conf import settings

from .push_client import PushAuthError, PushClient, PushClientError, PushRateLimitError

logger = logging.getLogger(__name__)

# The push service accepts at most 100 tokens per request and silently
# truncates anything beyond that, so batches must be split into chunks.
MAX_TOKENS_PER_REQUEST = 100


def _failed_batch(tokens: list[str], error: str) -> dict[str, Any]:
    """Batch result for a failure that delivered nothing (every token failed)."""
    return {
        "sent": 0,
        "failed": len(tokens),
        "results": [],
        "invalid_tokens": [],
        "error": error,
    }


class PushNotificationService:
    """
    Service for sending push notifications to merchant devices.

    Uses the centralized push.spwig.com service for delivery.
    All APNs communication is handled by the push service.

    Notification Types:
    - new_order: New order placed
    - low_stock: Product stock is low
    - customer_message: New customer message received
    - payment_alert: Payment issue or fraud alert

    Usage:
        PushNotificationService.send_new_order_notification(order)
        PushNotificationService.send_low_stock_notification(product)
        PushNotificationService.send_customer_message_notification(message)
    """

    # Use sandbox for DEBUG mode (development app builds)
    USE_SANDBOX = getattr(settings, "DEBUG", False)

    @classmethod
    def is_configured(cls) -> bool:
        """Check if push notifications are properly configured."""
        try:
            client = PushClient()
            return client.is_configured()
        except Exception:
            return False

    @classmethod
    def _get_client(cls) -> PushClient:
        """Get a configured push client instance."""
        return PushClient()

    @classmethod
    def _send_notification_batch(
        cls,
        tokens: list[str],
        title: str,
        body: str,
        data: dict[str, Any] | None = None,
        sound: str = "default",
        badge: int | None = None,
    ) -> dict[str, Any]:
        """
        Send notification to a batch of device tokens.

        Args:
            tokens: List of device push tokens
            title: Notification title
            body: Notification body
            data: Custom data payload
            sound: Sound name
            badge: Badge number

        Returns:
            Dict with 'sent', 'failed', 'results' keys
        """
        if not tokens:
            return {"sent": 0, "failed": 0, "results": [], "invalid_tokens": []}

        # Build the client before any chunk is sent. Construction failing means
        # nothing was delivered, so convert it to the documented failed-batch
        # result (sent=0, every token failed) rather than letting it escape —
        # the caller then raises for retry via _raise_if_undelivered, which is
        # safe because no device was reached.
        try:
            client = cls._get_client()
        except PushClientError as e:
            logger.error(f"Push client construction failed: {e}")
            return _failed_batch(tokens, str(e))
        except Exception as e:
            logger.exception(f"Unexpected error building push client: {e}")
            return _failed_batch(tokens, str(e))

        # The client truncates each request to MAX_TOKENS_PER_REQUEST, so send
        # the tokens in chunks and aggregate the results; otherwise every token
        # beyond the first chunk is silently dropped. Accumulate as we go so a
        # failure in a later chunk never discards the devices an earlier chunk
        # already reached — otherwise the caller's retry would resend to them.
        sent = 0
        failed = 0
        results: list[dict[str, Any]] = []
        error: str | None = None

        for start in range(0, len(tokens), MAX_TOKENS_PER_REQUEST):
            chunk = tokens[start : start + MAX_TOKENS_PER_REQUEST]
            try:
                result = client.send_notification(
                    tokens=chunk,
                    title=title,
                    body=body,
                    data=data,
                    sound=sound,
                    badge=badge,
                    sandbox=cls.USE_SANDBOX,
                )
            except PushAuthError as e:
                logger.error(f"Push authentication failed: {e}")
                error = str(e)
            except PushRateLimitError as e:
                logger.warning(f"Push rate limit exceeded: {e}")
                error = str(e)
            except PushClientError as e:
                logger.error(f"Push client error: {e}")
                error = str(e)
            except Exception as e:
                logger.exception(f"Unexpected error sending notifications: {e}")
                error = str(e)
            else:
                sent += result.sent
                failed += result.failed
                results.extend(result.results)
                if result.error is None:
                    # Chunk delivered cleanly; carry on to the next one.
                    continue
                # The client returns a transport-level failure (timeout,
                # network error) as a PushResult with sent=0 rather than
                # raising. Treat it exactly like a raised failure below:
                # record the error and stop. Continuing would let a later
                # chunk succeed, flip the aggregate sent above 0, and make
                # _raise_if_undelivered suppress the retry — permanently
                # dropping this chunk's recipients, which have no per-token
                # results to fall back on. Stopping keeps sent at 0 when the
                # failure delivered nothing, so the caller retries safely.
                if error is None:
                    error = result.error
                # This chunk already reported its own tokens as failed; count
                # only the still-unsent chunks after it.
                failed += len(tokens) - (start + len(chunk))
                break

            # This chunk raised before delivering. Count it and every token
            # still unsent after it as failed, but keep the sent/failed/results
            # that earlier chunks accumulated. Stop here; the remaining chunks
            # would hit the same failure, and the caller decides from the
            # preserved counts whether a retry is safe.
            failed += len(tokens) - start
            break

        # Collect invalid tokens that should be removed
        invalid_tokens = [r["token"] for r in results if r.get("should_remove_token", False)]

        return {
            "sent": sent,
            "failed": failed,
            "results": results,
            "invalid_tokens": invalid_tokens,
            "error": error,
        }

    @classmethod
    def _remove_invalid_tokens(cls, tokens: list[str]):
        """
        Remove invalid device tokens from the database.

        Called when the push service indicates tokens are no longer valid.
        """
        if not tokens:
            return

        from admin_api.models import DeviceRegistration

        count = DeviceRegistration.objects.filter(push_token__in=tokens).delete()[0]
        if count:
            logger.info(f"Removed {count} invalid device registration(s)")

    @classmethod
    def _raise_if_undelivered(cls, result: dict[str, Any]) -> None:
        """
        Re-raise a service-level delivery failure for Celery retry, but only
        when nothing was delivered.

        A batch is sent in chunks (see ``_send_notification_batch``). The Celery
        caller retries by re-deriving the full recipient set, and there is no
        idempotency key to suppress a duplicate, so a retry resends to every
        token. That is safe only when no token was delivered. On a partial
        success — an earlier chunk reached its devices before a later chunk
        failed — raising would duplicate the earlier chunk's notifications, so
        instead report the tokens that did go out and leave the per-device
        failure counters to handle the rest.

        Test ``error`` against None, not truthiness: an exception with an empty
        message yields ``"error": ""`` (a real failure) that truthiness misses.
        """
        if result.get("error") is not None and result.get("sent", 0) == 0:
            raise PushClientError(result["error"])

    @classmethod
    def send_notification(
        cls,
        notification_type: str,
        title: str,
        body: str,
        data: dict[str, Any] | None = None,
        exclude_user=None,
    ) -> int:
        """
        Send a notification to all relevant devices.

        Args:
            notification_type: One of 'new_order', 'low_stock', 'customer_message'
            title: Notification title
            body: Notification body
            data: Custom data payload
            exclude_user: User to exclude from notifications

        Returns:
            int: Number of notifications sent successfully

        Raises:
            PushClientError: If delivery fails at the service level
                (network/timeout/rate-limit/auth) and no token was delivered.
                Raised so the calling Celery task can retry the full set
                without duplicating. A partial success (some chunks delivered)
                does not raise — it returns the sent count instead, because a
                retry would resend to the already-notified devices. A genuine
                no-recipient result returns 0.
        """
        from admin_api.models import DeviceRegistration

        devices = DeviceRegistration.get_devices_for_notification(
            notification_type, exclude_user=exclude_user
        )

        if not devices.exists():
            logger.debug(f"No devices registered for {notification_type} notifications")
            return 0

        # Collect tokens by platform, mapping each token to every device that
        # shares it so duplicate registrations all receive their status update.
        device_map = {}  # token -> list of devices for updating status

        for device in devices:
            if device.platform == "ios":
                device_map.setdefault(device.push_token, []).append(device)
            elif device.platform == "android":
                # Android/FCM not yet supported by push service
                logger.debug("Android notifications not yet supported")
                continue

        ios_tokens = list(device_map.keys())

        if not ios_tokens:
            return 0

        # Send batch notification
        result = cls._send_notification_batch(
            tokens=ios_tokens,
            title=title,
            body=body,
            data=data,
        )

        # Update device statuses based on results
        for token_result in result.get("results", []):
            token = token_result.get("token")
            for device in device_map.get(token, []):
                if token_result.get("status") == "sent":
                    device.mark_notification_sent()
                else:
                    device.mark_notification_failed()

        # Remove invalid tokens
        cls._remove_invalid_tokens(result.get("invalid_tokens", []))

        # A service-level error means at least one chunk was not delivered
        # (network outage, timeout, rate limit, auth). Retry only when nothing
        # went out, so the Celery task does not resend to devices an earlier
        # chunk already reached. See _raise_if_undelivered.
        cls._raise_if_undelivered(result)

        sent_count = result.get("sent", 0)
        logger.info(f"Sent {sent_count}/{len(ios_tokens)} notifications for {notification_type}")

        return sent_count

    @classmethod
    def send_new_order_notification(cls, order) -> int:
        """
        Send notification for a new order.

        Args:
            order: Order instance

        Returns:
            Number of notifications sent
        """
        from django.utils.formats import localize

        title = "New Order Received"
        body = f"Order #{order.order_number} - {localize(order.total_amount.amount)} {order.total_amount.currency}"

        data = {
            "type": "new_order",
            "order_number": order.order_number,
            "order_id": order.id,
        }

        return cls.send_notification(
            notification_type="new_order",
            title=title,
            body=body,
            data=data,
        )

    @classmethod
    def send_low_stock_notification(cls, product, current_stock: int) -> int:
        """
        Send notification for low stock alert.

        Args:
            product: Product instance
            current_stock: Current stock quantity

        Returns:
            Number of notifications sent
        """
        title = "Low Stock Alert"
        body = f"{product.name} has only {current_stock} units left"

        data = {
            "type": "low_stock",
            "product_id": product.id,
            "product_name": product.name,
            "sku": product.sku,
            "current_stock": current_stock,
        }

        return cls.send_notification(
            notification_type="low_stock",
            title=title,
            body=body,
            data=data,
        )

    @classmethod
    def send_low_stock_digest_notification(cls, products: list, cadence: str = "daily") -> int:
        """
        Send a single digest notification summarising products low on stock.

        Args:
            products: List of product dicts (from InventoryService.get_low_stock_products)
            cadence: 'daily' or 'weekly' — used for the message wording

        Returns:
            Number of notifications sent
        """
        count = len(products)
        if count == 0:
            return 0

        period = "today" if cadence == "daily" else "this week"
        title = "Low Stock Digest"
        if count == 1:
            body = f"1 product is low on stock {period}."
        else:
            body = f"{count} products are low on stock {period}."

        data = {
            "type": "low_stock_digest",
            "cadence": cadence,
            "count": count,
            "product_ids": [p.get("product_id") for p in products if p.get("product_id")][:50],
        }

        return cls.send_notification(
            notification_type="low_stock",
            title=title,
            body=body,
            data=data,
        )

    @classmethod
    def send_customer_message_notification(cls, message, source: str = "contact_form") -> int:
        """
        Send notification for new customer message.

        Args:
            message: CustomerMessage or OrderNote instance
            source: Message source - 'contact_form' or 'order_note'

        Returns:
            Number of notifications sent

        Deep linking:
            - source='contact_form': Use message_id to navigate to /messages/contact_form/{id}/
            - source='order_note': Use order_number to navigate to /orders/{order_number}/
        """
        if source == "contact_form":
            # CustomerMessage instance
            title = "New Customer Message"
            body = f"From {message.name}: {message.subject}"

            data = {
                "type": "customer_message",
                "source": "contact_form",
                "message_id": message.id,
                "sender_name": message.name,
                "sender_email": message.email,
                "order_id": message.order_id,
                "order_number": message.order.order_number if message.order else None,
            }
        elif source == "order_note":
            # OrderNote instance
            order = message.order
            customer_name = order.billing_name or order.shipping_name or "Customer"
            title = "New Customer Message"
            body = f"From {customer_name}: Re: Order #{order.order_number}"

            data = {
                "type": "customer_message",
                "source": "order_note",
                "message_id": message.id,
                "sender_name": customer_name,
                "sender_email": order.email,
                "order_id": order.id,
                "order_number": order.order_number,
            }
        else:
            raise ValueError(f"Invalid source: {source}")

        return cls.send_notification(
            notification_type="customer_message",
            title=title,
            body=body,
            data=data,
        )

    @classmethod
    def send_payment_alert_notification(cls, order, alert_type: str, details: str = "") -> int:
        """
        Send notification for payment alert.

        Args:
            order: Order instance
            alert_type: Type of alert (e.g., 'failed', 'fraud_risk')
            details: Additional details

        Returns:
            Number of notifications sent

        Raises:
            PushClientError: If delivery fails at the service level, so the
                calling Celery task can retry.
        """
        from admin_api.models import DeviceRegistration

        title = "Payment Alert"

        if alert_type == "failed":
            body = f"Payment failed for order #{order.order_number}"
        elif alert_type == "fraud_risk":
            body = f"High risk payment detected for order #{order.order_number}"
        else:
            body = f"Payment issue with order #{order.order_number}"

        if details:
            body = f"{body}: {details}"

        data = {
            "type": "payment_alert",
            "alert_type": alert_type,
            "order_number": order.order_number,
            "order_id": order.id,
        }

        # Payment alerts ignore notification preferences, but not staff roles
        devices = DeviceRegistration.get_devices_for_notification("payment_alert")

        # Map each token to every device that shares it so duplicate
        # registrations all receive their status update.
        device_map = {}

        for device in devices:
            if device.platform == "ios":
                device_map.setdefault(device.push_token, []).append(device)

        ios_tokens = list(device_map.keys())

        if not ios_tokens:
            return 0

        result = cls._send_notification_batch(
            tokens=ios_tokens,
            title=title,
            body=body,
            data=data,
        )

        # Update device statuses
        for token_result in result.get("results", []):
            token = token_result.get("token")
            for device in device_map.get(token, []):
                if token_result.get("status") == "sent":
                    device.mark_notification_sent()
                else:
                    device.mark_notification_failed()

        # Remove invalid tokens
        cls._remove_invalid_tokens(result.get("invalid_tokens", []))

        # Retry on a total delivery failure so the Celery task does not silently
        # lose the payment alert, but never on a partial success — that would
        # resend to devices an earlier chunk already reached. See
        # _raise_if_undelivered.
        cls._raise_if_undelivered(result)

        return result.get("sent", 0)
