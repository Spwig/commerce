"""
POS Customer Display WebSocket consumer.

Message relay: the POS terminal sends display updates,
connected customer-facing displays receive them in real time.

Security: the two ends of the relay authenticate differently and
neither may act until it has.

- The POS terminal (the sender) authenticates with its staff access
  token — the same MobileAuthToken it already uses for the POS API.
  Only a token-authenticated terminal may relay messages, and only a
  token from a POS sign-in made on this terminal, by staff the terminal
  is assigned to (see ``pos_app.display_access``).
- The customer display (the receiver) authenticates with a short-lived
  pairing code. Only a code-authenticated display receives messages.
  Wrong codes are counted per terminal: the fifth pauses pairing for
  that terminal for a minute (close code 4029). A connection closes after
  its third wrong code (4029) as well.

Knowing the terminal UUID alone is not enough to inject or observe
messages.

Both rights are checked again while the connection is open, at most every
few seconds: a till that signs out, loses POS access or whose terminal is
taken out of use stops relaying (close code 4001), and the displays of a
terminal taken out of use close too. Taking a terminal out of use or
deleting it closes its till and displays at once.

A terminal has one customer display: pairing a display closes the one paired
before it (4001), and the till is told (DISPLAY_PAIRED) so it can send the new
display its current state. A display stays paired for a day at most, then
closes (4001) and is paired again.

A connection is closed (4003) after its third failed AUTHENTICATE_TERMINAL and
at its first relay before it has authenticated as the till, and (4029) when it
sends more than 100 messages in 10 seconds.
"""

import asyncio
import logging
import time
import uuid

from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from pos_app.display_access import (
    NO_POS_ACCESS,
    PAIRED,
    TERMINAL_GONE,
    TOO_MANY_ATTEMPTS,
    display_group_name,
    next_pairing_generation,
    redeem_pairing_code,
    till_display_refusal,
)

logger = logging.getLogger(__name__)

# How long a passed check of a till's or display's right holds before it is made again
RECHECK_SECONDS = 5
# Wrong pairing codes one connection may send before it is closed
WRONG_CODES_PER_CONNECTION = 3
# How long a display stays paired before it has to pair again
DISPLAY_SESSION_SECONDS = 24 * 60 * 60
# Failed till sign-ins (AUTHENTICATE_TERMINAL) one connection may send before it is closed
FAILED_TILL_SIGN_INS_PER_CONNECTION = 3
# Messages one connection may send in a window before it is closed. A till sends one
# per change to the sale, so this leaves room for fast scanning.
MESSAGES_PER_WINDOW = 100
MESSAGE_WINDOW_SECONDS = 10


class DisplayConsumer(AsyncJsonWebsocketConsumer):
    """
    WebSocket consumer for POS customer-facing displays.

    Both the POS terminal and the display connect to the same room
    (identified by terminal UUID). The terminal sends messages
    (CART_UPDATE, PAYMENT_PENDING, SALE_COMPLETE, IDLE) and
    display clients receive them.

    Security:
    - The terminal must send AUTHENTICATE_TERMINAL with a valid staff
      access token before it may relay messages.
    - The display must send AUTHENTICATE with a valid pairing code
      before it may receive messages.
    - A connection that only knows the terminal UUID can neither inject
      nor observe relayed messages.
    - Both are checked again while the connection is open (see the
      module docstring).
    """

    is_terminal = False
    is_display = False
    till_user_id = None  # the signed-in till's account and device, once authenticated
    till_device_id = None
    _till_checked_at = None  # time.monotonic() of the last passed check
    _display_checked_at = None
    _wrong_codes = 0  # wrong pairing codes sent on this connection
    _failed_till_sign_ins = 0
    _display_session = None  # the task that ends the display's session after a day
    _pairing_generation = 0  # this display's place in the order of the terminal's pairings
    _window_started_at = None  # time.monotonic() when the current message window began
    _messages_in_window = 0
    _closing = False

    async def connect(self):
        self.is_terminal = False  # Set once a valid staff token is presented (may relay)
        self.is_display = False  # Set once a valid pairing code is presented (may receive)

        # One room per terminal, however the URL spells its UUID: the till and its
        # displays must meet in the same group.
        try:
            parsed_uuid = uuid.UUID(str(self.scope["url_route"]["kwargs"]["terminal_uuid"]))
        except ValueError:
            await self._refuse(4004)
            return
        self.terminal_uuid = str(parsed_uuid)

        # Validate that the terminal exists
        if not await self._terminal_exists(self.terminal_uuid):
            await self._refuse(4004)
            return

        self.group_name = display_group_name(parsed_uuid)
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        await self.send_json({"type": "CONNECTED", "terminal": self.terminal_uuid})
        logger.info("Display WebSocket connected for terminal %s", self.terminal_uuid)

    async def _refuse(self, code):
        """Turn a connection away with ``code``.

        A close before accepting is a refused handshake, which a browser reports as 1006
        whatever the code; accepting first lets the till or display see why (4004: the
        terminal is unknown or out of use) rather than a dropped connection.
        """
        await self.accept()
        await self.close(code=code)

    async def disconnect(self, close_code):
        if self._display_session is not None:
            self._display_session.cancel()
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
            logger.info("Display WebSocket disconnected for terminal %s", self.terminal_uuid)

    async def close(self, code=None, reason=None):
        """Close the connection once; frames that arrive after that are dropped.

        A closed connection is neither till nor display any more, so nothing is sent to
        it after its close.
        """
        if self._closing:
            return
        self._closing = True
        self.is_terminal = False
        self.is_display = False
        await super().close(code=code, reason=reason)

    async def receive(self, text_data=None, bytes_data=None, **kwargs):
        """Count every frame before it is handled; too many in a window close the connection."""
        if self._closing:
            return
        now = time.monotonic()
        if (
            self._window_started_at is None
            or now - self._window_started_at >= MESSAGE_WINDOW_SECONDS
        ):
            self._window_started_at = now
            self._messages_in_window = 0
        self._messages_in_window += 1
        if self._messages_in_window > MESSAGES_PER_WINDOW:
            logger.warning(
                "Display WebSocket for terminal %s closed: too many messages",
                getattr(self, "terminal_uuid", None),
            )
            await self.close(code=4029)
            return
        await super().receive(text_data=text_data, bytes_data=bytes_data, **kwargs)

    async def receive_json(self, content, **kwargs):
        """Handle incoming messages.

        - AUTHENTICATE_TERMINAL: terminal sends its staff access token for
          verification, gaining the right to relay messages.
        - AUTHENTICATE: display sends a pairing code for verification,
          gaining the right to receive messages.
        - Other messages: relayed to displays, but only from a connection
          that has authenticated as the terminal.
        """
        if not isinstance(content, dict):
            logger.warning(
                "Display WebSocket received non-object message for terminal %s",
                self.terminal_uuid,
            )
            await self.close(code=4003)
            return

        msg_type = content.get("type")

        # Terminal (sender) authenticates with its staff access token.
        if msg_type == "AUTHENTICATE_TERMINAL":
            token = content.get("token", "")
            till = await self._validate_terminal_token(token)
            if till:
                self.is_terminal = True
                self.till_user_id, self.till_device_id = till
                self._till_checked_at = time.monotonic()
                await self.send_json({"type": "TERMINAL_AUTHENTICATED"})
                logger.info("Terminal authenticated for terminal %s", self.terminal_uuid)
            else:
                self._failed_till_sign_ins += 1
                await self.send_json({"type": "AUTH_FAILED"})
                logger.warning(
                    "Terminal auth failed for terminal %s (invalid token)", self.terminal_uuid
                )
                if self._failed_till_sign_ins >= FAILED_TILL_SIGN_INS_PER_CONNECTION:
                    await self.close(code=4003)
            return

        # Display (receiver) authenticates with a short-lived pairing code.
        if msg_type == "AUTHENTICATE":
            result = await self._validate_pairing_code(content.get("code", ""))
            if result == PAIRED:
                self.is_display = True
                self._display_checked_at = time.monotonic()
                self._start_display_session()
                self._pairing_generation = await sync_to_async(next_pairing_generation)(
                    self.terminal_uuid
                )
                # One display per terminal: the one paired before this closes
                await self.channel_layer.group_send(
                    self.group_name,
                    {
                        "type": "display.paired",
                        "display": self.channel_name,
                        "generation": self._pairing_generation,
                    },
                )
                await self.send_json({"type": "AUTHENTICATED"})
                logger.info("Display authenticated for terminal %s", self.terminal_uuid)
            elif result == TOO_MANY_ATTEMPTS:
                await self.send_json({"type": "AUTH_FAILED", "reason": "too_many_attempts"})
                logger.warning(
                    "Display auth refused for terminal %s (too many wrong codes)",
                    self.terminal_uuid,
                )
                await self.close(code=4029)
            else:
                self._wrong_codes += 1
                await self.send_json({"type": "AUTH_FAILED"})
                logger.warning(
                    "Display auth failed for terminal %s (invalid code)", self.terminal_uuid
                )
                if self._wrong_codes >= WRONG_CODES_PER_CONNECTION:
                    await self.close(code=4029)
            return

        # Only a token-authenticated terminal may relay messages to displays.
        # This prevents a client that merely knows the terminal UUID (or that
        # holds only a display pairing code) from injecting spoofed
        # CART_UPDATE/PAYMENT_PENDING/SALE_COMPLETE messages. Such a connection
        # is closed at its first try.
        if not self.is_terminal:
            logger.warning(
                "Closing connection that relayed without authenticating, terminal %s",
                self.terminal_uuid,
            )
            await self.close(code=4003)
            return

        if not await self._till_may_still_relay():
            return

        # Relay the message to the group (from terminal to displays)
        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "display.message",
                "message": content,
            },
        )

    async def display_message(self, event):
        """Channel layer handler: send the relayed message to WebSocket client.

        Only send to authenticated display clients whose terminal is still in use.
        """
        if self.is_display and await self._display_may_still_watch():
            await self.send_json(event["message"])

    async def display_recheck(self, event):
        """Channel layer handler: the terminal may be out of use; check now, without waiting."""
        if self.is_display:
            self._display_checked_at = None
            await self._display_may_still_watch()
        if self.is_terminal:
            self._till_checked_at = None
            await self._till_may_still_relay()

    async def display_paired(self, event):
        """Channel layer handler: a display paired with the terminal.

        A display paired before it closes; one that paired later stays, even if it hears
        of the earlier pairing only now. The till is told (DISPLAY_PAIRED), so it can send
        the new display what it should be showing now, once it is checked again like a
        relay is: a till that may no longer drive the display is closed (4001) instead.
        """
        generation = event.get("generation")
        newer = generation is None or generation > self._pairing_generation
        if self.is_display and event.get("display") != self.channel_name and newer:
            self.is_display = False
            logger.info("Display of terminal %s closed: another display paired", self.terminal_uuid)
            await self.close(code=4001)
        if self.is_terminal and await self._till_may_still_relay():
            await self.send_json({"type": "DISPLAY_PAIRED"})

    def _start_display_session(self):
        if self._display_session is not None:
            self._display_session.cancel()
        self._display_session = asyncio.ensure_future(self._end_display_session())

    async def _end_display_session(self):
        """Close the display a day after it paired, so it pairs again at least daily."""
        await asyncio.sleep(DISPLAY_SESSION_SECONDS)
        if self.is_display:
            self.is_display = False
            logger.info("Display of terminal %s closed: paired for a day", self.terminal_uuid)
            await self.close(code=4001)

    async def _till_may_still_relay(self):
        """Check again, at most every few seconds, that the till may still relay.

        Closes the connection (4001) when it may not. The access token's own short
        life is not checked again: the till presents it only when it connects, and
        its display must not go dark in the middle of a shift.
        """
        now = time.monotonic()
        if self._till_checked_at is not None and now - self._till_checked_at < RECHECK_SECONDS:
            return True

        refusal = await self._till_refusal()
        if refusal is None:
            self._till_checked_at = now
            return True

        self.is_terminal = False
        logger.warning(
            "Till may no longer relay to the display of terminal %s (%s)",
            self.terminal_uuid,
            refusal,
        )
        if refusal == TERMINAL_GONE:
            # The terminal was taken out of use: its displays close as well
            await self.channel_layer.group_send(self.group_name, {"type": "display.recheck"})
        await self.close(code=4001)
        return False

    async def _display_may_still_watch(self):
        """Check again, at most every few seconds, that the display's terminal is in use.

        Closes the connection (4001) when it is not.
        """
        now = time.monotonic()
        if (
            self._display_checked_at is not None
            and now - self._display_checked_at < RECHECK_SECONDS
        ):
            return True

        if await self._terminal_exists(self.terminal_uuid):
            self._display_checked_at = now
            return True

        self.is_display = False
        logger.info("Display closed: terminal %s is no longer in use", self.terminal_uuid)
        await self.close(code=4001)
        return False

    @database_sync_to_async
    def _terminal_exists(self, terminal_uuid):
        from pos_app.models import POSTerminal

        try:
            parsed_uuid = uuid.UUID(str(terminal_uuid))
        except ValueError:
            return False

        return POSTerminal.objects.filter(uuid=parsed_uuid, is_active=True).exists()

    @database_sync_to_async
    def _validate_terminal_token(self, token):
        """Validate a POS terminal's staff access token.

        Returns the till's ``(user id, device id)`` when the token is a live
        (unexpired, unrevoked) access token from a POS sign-in made on this
        terminal, by active staff with POS access whom the terminal is
        assigned to (or any such staff when it has no assigned users), and
        None otherwise. A sign-in made without a terminal, on another
        terminal, or in the Merchant app does not drive this display.
        """
        if not token or not isinstance(token, str):
            return None

        from admin_api.models import MobileAuthToken

        auth_token = (
            MobileAuthToken.objects.select_related("user")
            .filter(token=token, token_type="access")
            .first()
        )
        if auth_token is None or not auth_token.is_valid:
            return None

        refusal = till_display_refusal(auth_token.user, auth_token.device_id, self.terminal_uuid)
        if refusal is not None:
            logger.info("Terminal auth refused for terminal %s (%s)", self.terminal_uuid, refusal)
            return None
        return auth_token.user_id, auth_token.device_id

    @database_sync_to_async
    def _till_refusal(self):
        """Why the authenticated till may no longer relay, or None if it still may."""
        from django.contrib.auth import get_user_model

        # A fresh copy: the account's roles and status may have changed since sign-in
        user = get_user_model().objects.filter(pk=self.till_user_id).first()
        if user is None:
            return NO_POS_ACCESS
        return till_display_refusal(user, self.till_device_id, self.terminal_uuid)

    @database_sync_to_async
    def _validate_pairing_code(self, code):
        """Redeem a pairing code: PAIRED, WRONG_CODE or TOO_MANY_ATTEMPTS."""
        return redeem_pairing_code(self.terminal_uuid, code)
