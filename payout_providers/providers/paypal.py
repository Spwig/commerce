"""
PayPal Payouts Provider

Implements the PayPal Payouts API for sending payments to affiliates.
https://developer.paypal.com/docs/api/payments.payouts-batch/v1/
"""

import hashlib
import json
import logging
import re
from decimal import Decimal
from typing import Any

import requests

from .base import (
    BasePayoutProvider,
    BatchPayoutResult,
    PayoutMethod,
    PayoutRequest,
    PayoutResult,
    PayoutStatus,
)

logger = logging.getLogger(__name__)


def sender_batch_id_for(reference: str) -> str:
    """The sender_batch_id a payout goes to PayPal under, made from its reference.

    The same derivation as the PayPal payouts component (1.1.0 onwards): with
    either installed, a payout sent again carries the same id, so PayPal refuses
    the second batch instead of paying twice.
    """
    stable_key = json.dumps(sorted([reference]), separators=(",", ":"))
    return "spwig_payout_" + hashlib.sha256(stable_key.encode("utf-8")).hexdigest()[:16]


class PayPalPayoutProvider(BasePayoutProvider):
    """
    PayPal Payouts API Provider

    Supports batch payouts to PayPal accounts using the recipient's email address.
    Up to 15,000 payments can be sent in a single batch.
    """

    # Returns a failure only when the payout was certainly not taken; raises otherwise
    REPORTS_DEFINITE_FAILURES = True

    SANDBOX_API_BASE = "https://api-m.sandbox.paypal.com"
    PRODUCTION_API_BASE = "https://api-m.paypal.com"

    # A batch's status decides a payout only when no money moved: a denied or
    # cancelled batch. Otherwise the batch's item decides (SUCCESS on a batch only
    # means PayPal has processed it; the item may still be unclaimed or failed).
    BATCH_STATUS_MAP = {
        "DENIED": PayoutStatus.FAILED,
        "CANCELED": PayoutStatus.CANCELLED,
    }

    # What an item's transaction_status means for its payout.
    ITEM_STATUS_MAP = {
        "SUCCESS": PayoutStatus.COMPLETED,
        # Still with PayPal. Unclaimed money goes back to the store after 30
        # days, which then arrives as RETURNED.
        "PENDING": PayoutStatus.PROCESSING,
        "UNCLAIMED": PayoutStatus.PROCESSING,
        "ONHOLD": PayoutStatus.PROCESSING,
        # The affiliate received nothing: refused, blocked, or never claimed and
        # returned to the store.
        "FAILED": PayoutStatus.FAILED,
        "BLOCKED": PayoutStatus.FAILED,
        "RETURNED": PayoutStatus.FAILED,
        # The money reached the affiliate and was then refunded or reversed, or
        # it cannot be told which: staff decide.
        "REFUNDED": PayoutStatus.REVERSED,
        "REVERSED": PayoutStatus.REVERSED,
    }

    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self._access_token = None
        self._token_expires_at = None

    @property
    def provider_name(self) -> str:
        return "paypal"

    @property
    def display_name(self) -> str:
        return "PayPal Payouts"

    @property
    def supported_methods(self) -> list[PayoutMethod]:
        return [PayoutMethod.PAYPAL]

    @property
    def supported_currencies(self) -> list[str]:
        return [
            "USD",
            "EUR",
            "GBP",
            "CAD",
            "AUD",
            "JPY",
            "CNY",
            "HKD",
            "NZD",
            "SGD",
            "CHF",
            "SEK",
            "NOK",
            "DKK",
            "PLN",
            "HUF",
            "CZK",
            "ILS",
            "MXN",
            "BRL",
            "MYR",
            "PHP",
            "THB",
            "TWD",
            "RUB",
        ]

    @property
    def credential_schema(self) -> dict[str, Any]:
        return {
            "client_id": {
                "type": "string",
                "required": True,
                "label": "Client ID",
                "help_text": "PayPal REST API Client ID",
            },
            "client_secret": {
                "type": "string",
                "required": True,
                "label": "Client Secret",
                "sensitive": True,
                "help_text": "PayPal REST API Client Secret",
            },
            "environment": {
                "type": "select",
                "required": True,
                "label": "Environment",
                "options": [
                    {"value": "sandbox", "label": "Sandbox (Testing)"},
                    {"value": "production", "label": "Production (Live)"},
                ],
                "default": "sandbox",
            },
            "webhook_id": {
                "type": "string",
                "required": False,
                "label": "Webhook ID",
                "help_text": (
                    "Lets Spwig check that a message really comes from PayPal. Without it, "
                    "messages are ignored and payouts are checked every hour."
                ),
            },
        }

    @property
    def _api_base(self) -> str:
        """Get API base URL based on environment"""
        env = self.config.get("environment", "sandbox")
        return self.PRODUCTION_API_BASE if env == "production" else self.SANDBOX_API_BASE

    def _get_access_token(self) -> str:
        """
        Get OAuth 2.0 access token from PayPal.

        Returns:
            Access token string
        """
        import time

        # Return cached token if still valid
        if self._access_token and self._token_expires_at:
            if time.time() < self._token_expires_at - 60:  # 60 second buffer
                return self._access_token

        client_id = self.config.get("client_id")
        client_secret = self.config.get("client_secret")

        if not client_id or not client_secret:
            raise ValueError("PayPal client_id and client_secret are required")

        response = requests.post(
            f"{self._api_base}/v1/oauth2/token",
            auth=(client_id, client_secret),
            data={"grant_type": "client_credentials"},
            headers={"Accept": "application/json"},
            timeout=30,
        )

        if response.status_code != 200:
            logger.error(f"PayPal auth failed: {response.text}")
            raise ValueError(f"PayPal authentication failed: {response.status_code}")

        data = response.json()
        self._access_token = data["access_token"]
        self._token_expires_at = time.time() + data.get("expires_in", 3600)

        return self._access_token

    def _make_request(
        self, method: str, endpoint: str, data: dict | None = None, params: dict | None = None
    ) -> dict[str, Any]:
        """
        Make authenticated request to PayPal API.

        Args:
            method: HTTP method
            endpoint: API endpoint path
            data: Request body data
            params: Query parameters

        Returns:
            Response JSON data
        """
        token = self._get_access_token()

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        url = f"{self._api_base}{endpoint}"

        response = requests.request(
            method=method, url=url, json=data, params=params, headers=headers, timeout=60
        )

        # Log for debugging
        logger.debug(f"PayPal API {method} {endpoint}: {response.status_code}")

        return {
            "status_code": response.status_code,
            "data": response.json() if response.text else {},
            "headers": dict(response.headers),
        }

    def validate_credentials(self) -> dict[str, Any]:
        """Validate PayPal credentials"""
        try:
            self._get_access_token()
            return {"valid": True}
        except Exception as e:
            return {"valid": False, "error": str(e)}

    def test_connection(self) -> dict[str, Any]:
        """Test connection to PayPal API"""
        try:
            # Get access token to verify credentials
            self._get_access_token()

            # Make a simple API call to verify access
            result = self._make_request("GET", "/v1/identity/openid-connect/userinfo?schema=openid")

            if result["status_code"] in (200, 401):  # 401 is expected for this endpoint
                return {
                    "success": True,
                    "message": "Successfully connected to PayPal API",
                    "environment": self.config.get("environment", "sandbox"),
                }

            return {"success": False, "message": f"Unexpected response: {result['status_code']}"}

        except Exception as e:
            logger.error(f"PayPal connection test failed: {e}")
            return {"success": False, "message": str(e)}

    def create_payout(self, request: PayoutRequest) -> PayoutResult:
        """
        Send one payout to a PayPal account, as a PayPal batch of its own.

        The batch is sent under a sender_batch_id made from the payout's
        reference (or under the reference itself, for a payout an earlier
        version first sent that way).
        PayPal refuses a second batch under the same id for 30 days, so sending
        the payout again (a retry) can never pay it twice: the refusal points to
        the batch PayPal already has, and that batch is reported instead.

        Returns a failed result only when PayPal certainly did not take the
        payout. When the outcome is unknown (no answer, a server error) it
        raises, so the caller sends it again under the same reference.
        """
        if not request.recipient.email:
            logger.warning(f"Payout {request.payout_id} has no email, skipping")
            return PayoutResult(
                success=False,
                status=PayoutStatus.FAILED,
                message="Recipient has no PayPal email; payout skipped",
            )
        if not request.reference:
            return PayoutResult(
                success=False,
                status=PayoutStatus.FAILED,
                message="Payout has no reference to send it under; not sent",
            )

        try:
            self._get_access_token()
        except Exception as e:
            # Nothing was sent
            logger.error(f"PayPal sign-in failed: {e}")
            return PayoutResult(success=False, status=PayoutStatus.FAILED, message=str(e))

        item = {
            "recipient_type": "EMAIL",
            "amount": {"value": str(request.amount), "currency": request.currency},
            "receiver": request.recipient.email,
            "sender_item_id": request.reference[:63],
        }
        if request.note:
            item["note"] = request.note[:4000]  # PayPal limit

        payload = {
            "sender_batch_header": {
                "sender_batch_id": self._batch_id(request),
                "email_subject": "You have received a payment",
                "email_message": "Thank you for your partnership. You have received a commission payout.",
            },
            "items": [item],
        }

        # A lost connection or a server error leaves it unknown whether PayPal
        # took the payout: those raise.
        result = self._make_request("POST", "/v1/payments/payouts", data=payload)
        status_code = result["status_code"]

        if status_code == 201:
            data = result["data"]
            batch_header = data.get("batch_header", {})
            batch_status = batch_header.get("batch_status", "PENDING")
            # Never completed here: only its item's SUCCESS says the money arrived
            return PayoutResult(
                success=True,
                provider_reference=batch_header.get("payout_batch_id"),
                status=self.BATCH_STATUS_MAP.get(batch_status, PayoutStatus.PROCESSING),
                message=f"Batch created with status: {batch_status}",
                raw_response=data,
            )

        if status_code >= 500:
            raise RuntimeError(
                f"PayPal answered HTTP {status_code}; it may have taken payout {request.reference}"
            )

        error_data = result["data"] or {}
        if self._is_duplicate_batch(error_data):
            return self._existing_batch(request, error_data)

        return PayoutResult(
            success=False,
            status=PayoutStatus.FAILED,
            message=error_data.get("message", f"HTTP {status_code}"),
            raw_response=error_data,
        )

    @staticmethod
    def _batch_id(request: PayoutRequest) -> str:
        """The sender_batch_id a payout goes under: derived from its reference.

        A payout first sent with the reference itself as its batch id (before the
        derivation; metadata["reference_is_batch_id"]) keeps that id, so a retry
        is still recognised by PayPal.
        """
        if (request.metadata or {}).get("reference_is_batch_id"):
            return request.reference
        return sender_batch_id_for(request.reference)

    @staticmethod
    def _batch_link(error_data: dict[str, Any]) -> str | None:
        """The payout_batch_id of the batch a duplicate-id refusal links to, if any."""
        for link in error_data.get("links") or []:
            match = re.search(r"/v1/payments/payouts/([A-Za-z0-9]+)/?$", link.get("href", ""))
            if match:
                return match.group(1)
        return None

    def _is_duplicate_batch(self, error_data: dict[str, Any]) -> bool:
        """Whether PayPal refused the batch because its sender_batch_id was used before."""
        if error_data.get("name") == "BATCH_NOT_UNIQUE" or self._batch_link(error_data):
            return True
        text = json.dumps(
            [error_data.get("message"), error_data.get("details")], default=str
        ).lower()
        return "sender_batch_id" in text and ("already" in text or "duplicate" in text)

    def _existing_batch(self, request: PayoutRequest, error_data: dict[str, Any]) -> PayoutResult:
        """Report the batch PayPal already has for this payout, rather than failing it."""
        batch_reference = self._batch_link(error_data)
        if not batch_reference:
            # PayPal has the payout but did not say where. It stays with the
            # provider; staff look it up under its reference.
            logger.error(
                f"PayPal already has a batch for {request.reference} but gave no link to it"
            )
            return PayoutResult(
                success=True,
                status=PayoutStatus.PROCESSING,
                message=(
                    f"PayPal already has a payout under {request.reference}; look it up in "
                    "PayPal to see what happened to it"
                ),
                raw_response=error_data,
            )

        existing = self.get_payout_status(batch_reference)
        if not existing.success:
            raise RuntimeError(
                f"PayPal already has batch {batch_reference} for {request.reference}, "
                f"but could not be asked about it: {existing.message}"
            )
        logger.info(f"PayPal already had payout {request.reference}: batch {batch_reference}")
        existing.message = f"PayPal already had this payout (batch {batch_reference})"
        return existing

    def create_batch_payout(self, requests: list[PayoutRequest]) -> BatchPayoutResult:
        """
        Send several payouts to PayPal, each as a batch of its own.

        One batch per payout, under the payout's own reference, is what makes a
        retry safe whichever payouts it is sent with; see create_payout.

        Args:
            requests: List of PayoutRequest objects

        Returns:
            BatchPayoutResult with one result per request, each carrying its
            own PayPal batch id as provider_reference
        """
        if not requests:
            return BatchPayoutResult(success=False, message="No payout requests provided")

        results = [self.create_payout(request) for request in requests]
        sent = sum(1 for result in results if result.success)
        return BatchPayoutResult(
            success=True,
            message=f"Sent {sent} of {len(results)} payouts to PayPal",
            results=results,
        )

    def get_payout_status(self, provider_reference: str) -> PayoutResult:
        """
        Get status of a payout batch.

        Args:
            provider_reference: PayPal payout_batch_id

        Returns:
            PayoutResult with current status
        """
        try:
            result = self._make_request("GET", f"/v1/payments/payouts/{provider_reference}")

            if result["status_code"] == 200:
                data = result["data"]
                status, message = self._batch_payout_status(data)
                return PayoutResult(
                    success=True,
                    provider_reference=provider_reference,
                    status=status,
                    message=message,
                    raw_response=data,
                )
            else:
                return PayoutResult(
                    success=False,
                    status=PayoutStatus.FAILED,
                    message=result["data"].get("message", f"HTTP {result['status_code']}"),
                    raw_response=result["data"],
                )

        except Exception as e:
            logger.error(f"Failed to get PayPal payout status: {e}")
            return PayoutResult(success=False, status=PayoutStatus.FAILED, message=str(e))

    def _batch_payout_status(self, data: dict[str, Any]) -> tuple[PayoutStatus, str]:
        """How a payout stands, from the batch PayPal returns for it, and why.

        Each payout is a batch of its own, so its one item decides. A denied or
        cancelled batch paid nobody. A batch from before that held several
        payouts decides only when all its items agree; otherwise it stays
        processing for staff to check in PayPal.
        """
        batch_status = (data.get("batch_header") or {}).get("batch_status", "PENDING")
        if batch_status in self.BATCH_STATUS_MAP:
            return self.BATCH_STATUS_MAP[batch_status], f"Batch {batch_status}"
        items = data.get("items") or []
        statuses = {item.get("transaction_status") for item in items}
        if len(statuses) == 1 and None not in statuses:
            item_status = statuses.pop()
            return self.ITEM_STATUS_MAP.get(item_status, PayoutStatus.PROCESSING), item_status
        if not items:
            return PayoutStatus.PROCESSING, f"Batch {batch_status}, no item reported yet"
        return PayoutStatus.PROCESSING, (
            f"Batch {batch_status}, its payouts differ: {', '.join(sorted(map(str, statuses)))}"
        )

    def cancel_payout(self, provider_reference: str) -> PayoutResult:
        """
        Cancel a payout item (if possible).

        Note: PayPal only allows canceling UNCLAIMED items.
        """
        # First get the batch to find item IDs
        status_result = self.get_payout_status(provider_reference)

        if not status_result.success:
            return status_result

        # Check if any items are UNCLAIMED
        items = status_result.raw_response.get("items", [])
        unclaimed_items = [item for item in items if item.get("transaction_status") == "UNCLAIMED"]

        if not unclaimed_items:
            return PayoutResult(
                success=False, status=PayoutStatus.FAILED, message="No unclaimed items to cancel"
            )

        # Cancel each unclaimed item
        cancelled = 0
        for item in unclaimed_items:
            item_id = item.get("payout_item_id")
            try:
                result = self._make_request("POST", f"/v1/payments/payouts-item/{item_id}/cancel")
                if result["status_code"] == 200:
                    cancelled += 1
            except Exception as e:
                logger.error(f"Failed to cancel item {item_id}: {e}")

        return PayoutResult(
            success=cancelled > 0,
            provider_reference=provider_reference,
            status=PayoutStatus.CANCELLED if cancelled > 0 else PayoutStatus.FAILED,
            message=f"Cancelled {cancelled} of {len(unclaimed_items)} items",
        )

    def verify_webhook_signature(self, payload: bytes, headers: dict[str, str]) -> bool:
        """
        Verify PayPal webhook signature.

        PayPal uses a combination of headers and webhook ID for verification.
        """
        webhook_id = self.config.get("webhook_id")
        if not webhook_id:
            # PayPal can't tell us whether it sent the event. The hourly status check asks for
            # the payout itself, so nothing is lost.
            logger.warning("PayPal webhook rejected: no webhook_id configured")
            return False

        # Get required headers
        transmission_id = headers.get("paypal-transmission-id", "")
        timestamp = headers.get("paypal-transmission-time", "")
        cert_url = headers.get("paypal-cert-url", "")
        auth_algo = headers.get("paypal-auth-algo", "")
        transmission_sig = headers.get("paypal-transmission-sig", "")

        if not all([transmission_id, timestamp, transmission_sig]):
            logger.warning("Missing required webhook headers")
            return False

        try:
            result = self._make_request(
                "POST",
                "/v1/notifications/verify-webhook-signature",
                data={
                    "auth_algo": auth_algo,
                    "cert_url": cert_url,
                    "transmission_id": transmission_id,
                    "transmission_sig": transmission_sig,
                    "transmission_time": timestamp,
                    "webhook_id": webhook_id,
                    "webhook_event": json.loads(payload),  # the object, not its text
                },
            )

            if result["status_code"] == 200:
                verification_status = result["data"].get("verification_status")
                return verification_status == "SUCCESS"

            return False

        except Exception as e:
            logger.error(f"Webhook verification failed: {e}")
            return False

    def handle_webhook(self, event_data: dict[str, Any]) -> dict[str, Any]:
        """
        Process PayPal webhook event.

        Relevant event types:
        - PAYMENT.PAYOUTSBATCH.SUCCESS
        - PAYMENT.PAYOUTSBATCH.DENIED
        - PAYMENT.PAYOUTS-ITEM.SUCCEEDED
        - PAYMENT.PAYOUTS-ITEM.FAILED
        - PAYMENT.PAYOUTS-ITEM.UNCLAIMED
        """
        event_type = event_data.get("event_type", "")
        resource = event_data.get("resource", {})

        if "BATCH" in event_type:
            # A batch event says how the batch went, not whether the money
            # arrived: unless no money moved, status None asks the caller to look
            # the payout up, which reads its item.
            header = resource.get("batch_header", {})
            batch_status = header.get("batch_status", "")
            return {
                "event_type": event_type,
                "payout_reference": header.get("payout_batch_id"),
                "status": self.BATCH_STATUS_MAP.get(batch_status),
                "message": f"Batch {batch_status}",
                "raw_data": event_data,
            }

        # An item event (PAYMENT.PAYOUTS-ITEM.*): the item's own status decides.
        # It names the payout by the reference it was sent under (sender_item_id).
        item_status = resource.get("transaction_status", "")
        return {
            "event_type": event_type,
            "payout_reference": (resource.get("payout_item") or {}).get("sender_item_id")
            or resource.get("payout_batch_id"),
            "batch_reference": resource.get("payout_batch_id"),
            "status": self.ITEM_STATUS_MAP.get(item_status, PayoutStatus.PROCESSING),
            "message": item_status,
            "raw_data": event_data,
        }

    def estimate_fees(self, amount: Decimal, currency: str, method: PayoutMethod) -> Decimal | None:
        """
        Estimate PayPal payout fees.

        PayPal typically charges 2% capped at certain amounts per currency.
        """
        # PayPal Payouts fee structure (approximate)
        fee_rate = Decimal("0.02")  # 2%
        max_fees = {
            "USD": Decimal("20.00"),
            "EUR": Decimal("18.00"),
            "GBP": Decimal("15.00"),
            "CAD": Decimal("25.00"),
            "AUD": Decimal("25.00"),
        }

        fee = amount * fee_rate
        max_fee = max_fees.get(currency, Decimal("20.00"))

        return min(fee, max_fee)

    def get_estimated_arrival(self, method: PayoutMethod, country: str) -> str | None:
        """Get estimated arrival time for PayPal payouts"""
        return "Typically within minutes to 1 business day"
