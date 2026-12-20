"""
Celery tasks for webhook delivery.

This module provides async tasks for delivering webhooks with
retry logic and exponential backoff.
"""

import hashlib
import hmac
import json
import logging
import time
from dataclasses import dataclass
from datetime import timedelta

import requests
from celery import shared_task
from django.utils import timezone

from core.outbound_http import (
    DEFAULT_SCHEMES,
    OutboundHostUnresolvable,
    OutboundURLRefused,
    fetch_public_url,
    is_public_address,
    read_response_prefix,
)

logger = logging.getLogger(__name__)

# HTTP response codes that warrant a retry (transient server / rate-limit errors).
# All other non-2xx responses are permanent client errors and must not be retried.
RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})

# How much of a receiver's reply is kept on the delivery record.
RESPONSE_BODY_BYTES = 10000
# The most of a receiver's reply ever read, whatever a caller asks for.
RESPONSE_MAX_BYTES = 1024 * 1024


def generate_signature(secret: str, timestamp: int, payload: str) -> str:
    """
    Generate HMAC-SHA256 signature for webhook payload.

    The signature is computed as:
        HMAC-SHA256(secret, timestamp + '.' + payload)

    Args:
        secret: The webhook endpoint's secret key
        timestamp: Unix timestamp when the webhook is sent
        payload: The JSON payload string

    Returns:
        The hex-encoded signature
    """
    signature_payload = f"{timestamp}.{payload}"
    return hmac.new(
        secret.encode("utf-8"), signature_payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def calculate_retry_delay(attempt: int, base_delay: int = 60, max_delay: int = 3600) -> int:
    """
    Calculate exponential backoff delay for retries.

    Delays: 1m, 2m, 4m, 8m, 16m, 32m, 60m (capped at max_delay)

    Args:
        attempt: Current attempt number (1-indexed)
        base_delay: Base delay in seconds (default 60)
        max_delay: Maximum delay in seconds (default 3600 = 1 hour)

    Returns:
        Delay in seconds
    """
    delay = base_delay * (2 ** (attempt - 1))
    return min(delay, max_delay)


@dataclass(frozen=True)
class TargetProblem:
    """Why a delivery target cannot be sent to right now."""

    reason: str
    # True when the host could not be resolved (DNS can fail for a moment):
    # retry later without sending. False when it resolves to an address that
    # is never allowed: drop the delivery.
    retryable: bool


def _target_problem(url: str) -> TargetProblem | None:
    """Return why ``url`` cannot be delivered to now, or ``None`` if it can.

    Re-runs the SSRF guard at delivery time as a DNS-rebinding defence: a
    hostname that resolved to a public address when the endpoint was configured
    can be repointed at an internal address (e.g. ``169.254.169.254``) before
    delivery. Mirrors the sandbox-mode localhost allowance used when queueing
    deliveries so legitimate local sandbox testing is not blocked.
    """
    from core.license import is_sandbox_mode

    from .serializers import WebhookTargetUnresolvable, check_webhook_target_url
    from .services import _is_localhost_url

    if is_sandbox_mode() and _is_localhost_url(url):
        return None
    try:
        check_webhook_target_url(url)
    except WebhookTargetUnresolvable as exc:
        return TargetProblem(str(exc), retryable=True)
    except ValueError as exc:
        return TargetProblem(str(exc), retryable=False)
    return None


def send_webhook_request(url: str, *, body: bytes, headers: dict, timeout) -> requests.Response:
    """POST a webhook body to ``url``, connecting only to the address the SSRF guard checked.

    The response is streamed and its body unread; the caller reads what it
    keeps and closes it. Redirects are never followed. In development (DEBUG)
    and for sandbox deliveries to localhost, which the configuration-time
    guard also allows, the target may be on this machine or network.
    """
    from django.conf import settings

    from core.license import is_sandbox_mode

    from .services import _is_localhost_url

    relaxed = settings.DEBUG or (is_sandbox_mode() and _is_localhost_url(url))
    return fetch_public_url(
        "POST",
        url,
        timeout=timeout,
        max_bytes=RESPONSE_MAX_BYTES,
        allow_private=relaxed,
        schemes=DEFAULT_SCHEMES if relaxed else ("https",),
        stream=True,
        data=body,
        headers=headers,
    )


def reply_may_be_kept(response: requests.Response) -> bool:
    """Whether a webhook reply's body and headers may be stored where staff can read them.

    Only a reply from a public address may. Development (DEBUG) and sandbox
    deliveries can reach this machine or its network; storing what those
    answer would let staff read internal services through the delivery log.
    """
    return is_public_address(getattr(response, "pinned_address", None))


def _unsafe_target_reason(url: str) -> str | None:
    """Return why ``url`` is not a deliverable target now, or ``None`` if it is."""
    problem = _target_problem(url)
    return problem.reason if problem else None


@shared_task(
    bind=True,
    name="webhooks.deliver_webhook",
    # Retries are owned explicitly by _handle_delivery_failure via self.retry(), which
    # honours each endpoint's own max_retries. Celery's autoretry_for / retry_backoff are
    # intentionally omitted so retries fire from a single path (no duplicate deliveries) and
    # so the persisted next_retry_at schedule matches the actual retry countdown.
    max_retries=None,
    acks_late=True,
    reject_on_worker_lost=True,
)
def deliver_webhook(self, delivery_id: str):
    """
    Deliver a webhook to the configured endpoint.

    This task handles:
    - HMAC signature generation
    - HTTP POST with timeout
    - Response logging
    - Retry with exponential backoff
    - Endpoint health tracking

    Args:
        delivery_id: UUID of the WebhookDelivery record
    """
    from .models import WebhookDelivery

    try:
        delivery = WebhookDelivery.objects.select_related("endpoint").get(id=delivery_id)
    except WebhookDelivery.DoesNotExist:
        logger.error(f"WebhookDelivery {delivery_id} not found")
        return

    endpoint = delivery.endpoint

    # Check if endpoint is active
    if not endpoint.is_active:
        logger.info(f"Webhook endpoint {endpoint.id} is inactive, skipping delivery {delivery_id}")
        delivery.status = WebhookDelivery.Status.FAILED
        delivery.error_message = "Endpoint is inactive"
        delivery.save(update_fields=["status", "error_message"])
        return

    if endpoint.is_disabled_by_failures:
        logger.info(
            f"Webhook endpoint {endpoint.id} is disabled due to failures, skipping delivery {delivery_id}"
        )
        delivery.status = WebhookDelivery.Status.FAILED
        delivery.error_message = "Endpoint is disabled due to consecutive failures"
        delivery.save(update_fields=["status", "error_message"])
        return

    # Re-validate the target immediately before sending. DNS answers can change
    # between configuration and delivery (DNS rebinding), and some endpoints may
    # predate the SSRF guard or have been created through a path that skipped it.
    problem = _target_problem(endpoint.url)
    if problem and not problem.retryable:
        logger.warning(f"Webhook {delivery_id} blocked unsafe target: {problem.reason}")
        delivery.status = WebhookDelivery.Status.FAILED
        delivery.error_message = f"Blocked unsafe webhook target: {problem.reason}"
        delivery.save(update_fields=["status", "error_message"])
        return
    if problem:
        # The host did not resolve just now: nothing is sent, and the attempt is
        # retried on the endpoint's schedule like any connection failure.
        logger.warning(f"Webhook {delivery_id} target not resolved: {problem.reason}")
        delivery.attempt_count += 1
        delivery.status = WebhookDelivery.Status.RETRYING
        delivery.save(update_fields=["attempt_count", "status"])
        _handle_delivery_failure(self, delivery, problem.reason, retryable=True)
        return

    # Prepare payload
    try:
        payload_json = json.dumps(delivery.payload, default=str, ensure_ascii=False)
    except (TypeError, ValueError) as e:
        logger.error(f"Failed to serialize payload for delivery {delivery_id}: {e}")
        delivery.status = WebhookDelivery.Status.FAILED
        delivery.error_message = f"Failed to serialize payload: {e}"
        delivery.save(update_fields=["status", "error_message"])
        return

    # Generate signature
    timestamp = int(time.time())
    signature = generate_signature(endpoint.secret, timestamp, payload_json)

    # Prepare headers
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "X-Spwig-Signature": f"t={timestamp},v1={signature}",
        "X-Spwig-Event": delivery.event_type,
        "X-Spwig-Delivery-Id": str(delivery.id),
        "X-Spwig-Timestamp": str(timestamp),
        "User-Agent": "Spwig-Webhooks/1.0",
    }

    # Increment attempt count
    delivery.attempt_count += 1
    delivery.status = WebhookDelivery.Status.RETRYING
    delivery.save(update_fields=["attempt_count", "status"])

    # Send request
    start_time = time.time()
    response_time_ms = None
    response_code = None
    response_body = None
    response_headers = {}

    try:
        logger.info(
            f"Delivering webhook {delivery_id} to {endpoint.url} (attempt {delivery.attempt_count})"
        )

        # Connects only to the address the guard checked; never follows a redirect.
        response = send_webhook_request(
            endpoint.url,
            body=payload_json.encode("utf-8"),
            headers=headers,
            timeout=endpoint.timeout_seconds,
        )

        response_code = response.status_code
        if reply_may_be_kept(response):
            response_headers = dict(response.headers)
            # Keep only the start of the reply; a large one is not read in full.
            response_body = read_response_prefix(response, RESPONSE_BODY_BYTES).decode(
                "utf-8", errors="replace"
            )
        else:
            # A non-public target (development or sandbox): the status code and
            # timing are kept, the reply itself is neither read nor stored.
            response.close()
            response_headers = {}
            response_body = ""
        response_time_ms = int((time.time() - start_time) * 1000)

        # Check for success (2xx status codes)
        if 200 <= response.status_code < 300:
            logger.info(
                f"Webhook {delivery_id} delivered successfully "
                f"(status={response_code}, time={response_time_ms}ms)"
            )
            delivery.mark_success(
                response_code=response_code,
                response_body=response_body,
                response_time_ms=response_time_ms,
                response_headers=response_headers,
            )
            return

        # Non-2xx response - this is a delivery failure
        error_msg = f"Received non-2xx response: {response.status_code}"
        logger.warning(f"Webhook {delivery_id} failed: {error_msg}")
        raise requests.exceptions.HTTPError(error_msg, response=response)

    except OutboundHostUnresolvable as e:
        # DNS failed between the check above and the send: retry like any
        # connection failure.
        response_time_ms = int((time.time() - start_time) * 1000)
        logger.warning(f"Webhook {delivery_id} target not resolved: {e}")
        _handle_delivery_failure(
            self,
            delivery,
            f"Webhook target could not be resolved: {e}",
            response_time_ms=response_time_ms,
            retryable=True,
        )

    except OutboundURLRefused as e:
        # The name now resolves to an address that is never allowed (DNS
        # rebinding after the check above): nothing was sent, and it is not retried.
        logger.warning(f"Webhook {delivery_id} blocked unsafe target at send: {e}")
        delivery.status = WebhookDelivery.Status.FAILED
        delivery.error_message = f"Blocked unsafe webhook target: {e}"
        delivery.save(update_fields=["status", "error_message"])

    except requests.exceptions.Timeout:
        response_time_ms = int((time.time() - start_time) * 1000)
        error_msg = f"Request timed out after {endpoint.timeout_seconds}s"
        logger.warning(f"Webhook {delivery_id} timed out: {error_msg}")
        _handle_delivery_failure(
            self,
            delivery,
            error_msg,
            response_code,
            response_body,
            response_time_ms,
            response_headers,
            retryable=True,
        )

    except requests.exceptions.ConnectionError as e:
        response_time_ms = int((time.time() - start_time) * 1000)
        error_msg = f"Connection error: {str(e)}"
        logger.warning(f"Webhook {delivery_id} connection error: {error_msg}")
        _handle_delivery_failure(
            self,
            delivery,
            error_msg,
            response_code,
            response_body,
            response_time_ms,
            response_headers,
            retryable=True,
        )

    except requests.exceptions.HTTPError as e:
        response_time_ms = int((time.time() - start_time) * 1000)
        error_msg = str(e)
        # Only server errors / rate limits are retryable; other 4xx are permanent.
        _handle_delivery_failure(
            self,
            delivery,
            error_msg,
            response_code,
            response_body,
            response_time_ms,
            response_headers,
            retryable=response_code in RETRYABLE_STATUS_CODES,
        )

    except requests.exceptions.RequestException as e:
        response_time_ms = int((time.time() - start_time) * 1000)
        error_msg = f"Request error: {str(e)}"
        logger.error(f"Webhook {delivery_id} request error: {error_msg}")
        _handle_delivery_failure(
            self,
            delivery,
            error_msg,
            response_code,
            response_body,
            response_time_ms,
            response_headers,
            retryable=True,
        )


def _handle_delivery_failure(
    task,
    delivery,
    error_message,
    response_code=None,
    response_body=None,
    response_time_ms=None,
    response_headers=None,
    *,
    retryable,
):
    """
    Handle a delivery failure by updating the delivery record and scheduling any retry.

    A retry is only scheduled when the error is retryable (transient) *and* the endpoint's
    own max_retries has not been reached. When it is, the Celery retry is scheduled with the
    exact same countdown that is persisted in next_retry_at, so the stored schedule describes
    the real retry. Otherwise the delivery is marked FAILED, which records a failure against
    the endpoint (driving consecutive_failures / auto-disable) and clears next_retry_at.

    Args:
        task: The Celery task instance
        delivery: WebhookDelivery instance
        error_message: Error message describing the failure
        response_code: HTTP response code if available
        response_body: Response body if available
        response_time_ms: Response time in milliseconds
        response_headers: Response headers dict
        retryable: Whether the underlying error is transient and eligible for retry
    """
    max_retries = delivery.endpoint.max_retries
    current_attempt = delivery.attempt_count
    will_retry = retryable and current_attempt < max_retries

    if will_retry:
        # Calculate next retry time from the same countdown used to schedule the Celery retry.
        retry_delay = calculate_retry_delay(current_attempt)
        next_retry_at = timezone.now() + timedelta(seconds=retry_delay)
    else:
        retry_delay = None
        next_retry_at = None

    delivery.mark_failed(
        error_message=error_message,
        response_code=response_code,
        response_body=response_body,
        response_time_ms=response_time_ms,
        will_retry=will_retry,
        next_retry_at=next_retry_at,
    )

    if will_retry:
        logger.info(
            f"Webhook delivery {delivery.id} will retry "
            f"(attempt {current_attempt}/{max_retries}, next retry at {next_retry_at})"
        )
        # Own the retry explicitly so it fires exactly once, at next_retry_at.
        raise task.retry(countdown=retry_delay)

    logger.warning(
        f"Webhook delivery {delivery.id} failed permanently after {current_attempt} attempts"
    )


@shared_task(name="webhooks.send_test_webhook")
def send_test_webhook(endpoint_id: str):
    """
    Send a test webhook to verify endpoint configuration.

    Args:
        endpoint_id: UUID of the WebhookEndpoint

    Returns:
        dict with success status and details
    """
    from core.license import is_sandbox_mode

    from .models import WebhookEndpoint
    from .services import _is_localhost_url

    try:
        endpoint = WebhookEndpoint.objects.get(id=endpoint_id)
    except WebhookEndpoint.DoesNotExist:
        return {"success": False, "error": f"Endpoint {endpoint_id} not found"}

    # Apply the same delivery-time SSRF guard as real deliveries.
    blocked_reason = _unsafe_target_reason(endpoint.url)
    if blocked_reason:
        return {"success": False, "error": f"Blocked unsafe webhook target: {blocked_reason}"}

    # In sandbox mode only localhost URLs may be contacted, using the same validated policy
    # as the webhook delivery service. This closes the test path that would otherwise POST to
    # an external URL that normal triggers block as sandbox_blocked.
    if is_sandbox_mode() and not _is_localhost_url(endpoint.url):
        logger.info(
            f"[SANDBOX] Test webhook to {endpoint.url} blocked (external URL in sandbox mode)"
        )
        return {
            "success": False,
            "error": "Sandbox mode only allows test webhooks to localhost URLs",
            "sandbox_blocked": True,
        }

    # Create test payload
    test_payload = {
        "event": "test.webhook",
        "data": {
            "message": "This is a test webhook from Spwig",
            "timestamp": timezone.now().isoformat(),
            "endpoint_id": str(endpoint.id),
            "endpoint_name": endpoint.name,
        },
    }

    payload_json = json.dumps(test_payload, default=str, ensure_ascii=False)
    timestamp = int(time.time())
    signature = generate_signature(endpoint.secret, timestamp, payload_json)

    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "X-Spwig-Signature": f"t={timestamp},v1={signature}",
        "X-Spwig-Event": "test.webhook",
        "X-Spwig-Test": "true",
        "X-Spwig-Timestamp": str(timestamp),
        "User-Agent": "Spwig-Webhooks/1.0",
    }

    start_time = time.time()

    try:
        response = send_webhook_request(
            endpoint.url,
            body=payload_json.encode("utf-8"),
            headers=headers,
            timeout=endpoint.timeout_seconds,
        )
        # Staff see the status code and timing only. The reply's body is never
        # read or echoed back, so this test cannot be used to read a page.
        response.close()

        response_time_ms = int((time.time() - start_time) * 1000)

        return {
            "success": 200 <= response.status_code < 300,
            "status_code": response.status_code,
            "response_time_ms": response_time_ms,
            "response_body": "",
        }

    except OutboundURLRefused as e:
        return {"success": False, "error": f"Blocked unsafe webhook target: {e}"}

    except requests.exceptions.Timeout:
        return {
            "success": False,
            "error": f"Request timed out after {endpoint.timeout_seconds}s",
            "response_time_ms": int((time.time() - start_time) * 1000),
        }

    except requests.exceptions.ConnectionError as e:
        logger.info(f"Test webhook to endpoint {endpoint.id} could not connect: {e}")
        return {
            "success": False,
            "error": "Could not connect to the webhook endpoint.",
        }

    except requests.exceptions.RequestException as e:
        logger.info(f"Test webhook to endpoint {endpoint.id} failed: {e}")
        return {
            "success": False,
            "error": "The request to the webhook endpoint failed.",
        }


@shared_task(name="webhooks.cleanup_old_deliveries")
def cleanup_old_deliveries(days: int = 30):
    """
    Clean up old webhook delivery records.

    Args:
        days: Delete deliveries older than this many days

    Returns:
        Number of deleted records
    """
    from .models import WebhookDelivery

    cutoff = timezone.now() - timedelta(days=days)
    deleted, _ = WebhookDelivery.objects.filter(
        created_at__lt=cutoff,
        status__in=[WebhookDelivery.Status.SUCCESS, WebhookDelivery.Status.FAILED],
    ).delete()

    if deleted > 0:
        logger.info(f"Cleaned up {deleted} old webhook delivery records")

    return deleted
