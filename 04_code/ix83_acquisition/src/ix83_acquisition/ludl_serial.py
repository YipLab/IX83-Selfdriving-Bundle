"""Explicit, optional oxiserial transport primitives for a future Ludl client.

This module deliberately contains no MAC6000 commands or framing. The native
CAN wire contract and installed module map have not yet been verified.
Importing the module never opens a port; callers must explicitly construct a
session after arranging sole ownership of the controller connection.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol


class AsyncSerialPort(Protocol):
    """Small async port surface supplied by ``oxiserial.aio`` or a test double."""

    @property
    def is_open(self) -> bool: ...

    async def write(self, data: bytes) -> int: ...

    async def read(self, size: int = 1) -> bytes: ...

    async def read_until(self, expected: bytes) -> bytes: ...

    def close(self) -> None: ...


@dataclass(frozen=True)
class SerialExchange:
    """Raw request/response bytes with host-side call timing brackets.

    The timestamps bracket the awaited transport calls. They are not UART wire
    timestamps, controller timestamps, or stage-position timestamps.
    """

    request_length: int
    response: bytes
    write_call_started_ns: int
    write_call_finished_ns: int
    read_call_started_ns: int
    read_call_finished_ns: int

    @property
    def round_trip_call_ns(self) -> int:
        return self.read_call_finished_ns - self.write_call_started_ns


@dataclass(frozen=True)
class SerialReadChunk:
    """One raw asynchronous read, preserving its host-call interval."""

    data: bytes
    call_started_ns: int
    call_finished_ns: int


class OxiSerialSession:
    """Own one serial port and serialize complete request/response exchanges.

    A future event-stream client can use ``read_chunk`` with one dedicated
    reader and a separate protocol demultiplexer. Do not run that reader at
    the same time as ``exchange``; both methods consume the same input stream.
    """

    def __init__(
        self,
        port: AsyncSerialPort,
        *,
        monotonic_ns: Callable[[], int] = time.monotonic_ns,
    ) -> None:
        self._port = port
        self._monotonic_ns = monotonic_ns
        self._exchange_lock = asyncio.Lock()

    @classmethod
    def open(
        cls,
        port: str,
        *,
        baudrate: int = 115200,
        timeout: float = 0.5,
    ) -> OxiSerialSession:
        """Explicitly open an oxiserial port using the installed 8N2 profile.

        This opens the requested serial endpoint. It does not identify or
        validate a Ludl controller and must not be used while MMCore owns it.
        """
        from oxiserial.aio import serial_for_url

        serial = serial_for_url(
            port,
            baudrate=baudrate,
            bytesize=8,
            parity="N",
            stopbits=2,
            timeout=timeout,
            xonxoff=False,
            rtscts=False,
            dsrdtr=False,
        )
        return cls(serial)

    async def exchange(self, request: bytes, *, terminator: bytes) -> bytes:
        """Send one already-encoded request and read its response atomically.

        Protocol encoding, response validation, timeouts, and retries belong
        to a later MAC6000 protocol layer; this transport performs no retries
        and does not discard unsolicited controller event messages.
        """
        return (await self.exchange_timed(request, terminator=terminator)).response

    async def exchange_timed(self, request: bytes, *, terminator: bytes) -> SerialExchange:
        """Perform one serialized exchange and retain host call brackets.

        This remains a request/response transport, not a MAC6000 codec. A
        native event-message implementation will need a single reader that
        can distinguish solicited responses from asynchronous controller
        messages before it can safely share this session.
        """
        async with self._exchange_lock:
            write_started_ns = self._monotonic_ns()
            written = await self._port.write(request)
            write_finished_ns = self._monotonic_ns()
            if written != len(request):
                raise OSError(f"Short serial write: {written}/{len(request)} bytes")
            read_started_ns = self._monotonic_ns()
            response = await self._port.read_until(expected=terminator)
            read_finished_ns = self._monotonic_ns()
            if not response:
                raise TimeoutError("No serial response before the configured timeout")
            return SerialExchange(
                request_length=len(request),
                response=response,
                write_call_started_ns=write_started_ns,
                write_call_finished_ns=write_finished_ns,
                read_call_started_ns=read_started_ns,
                read_call_finished_ns=read_finished_ns,
            )

    async def read_chunk(self, size: int = 256) -> SerialReadChunk:
        """Read raw bytes without assuming a delimiter or binary frame shape.

        An empty read is retained as an empty chunk so the future event reader
        can distinguish a read timeout from a protocol-decoded controller
        event. This method does not parse or discard any bytes.
        """
        if size < 1:
            raise ValueError("read size must be positive")
        started_ns = self._monotonic_ns()
        data = await self._port.read(size)
        finished_ns = self._monotonic_ns()
        return SerialReadChunk(data, started_ns, finished_ns)

    def close(self) -> None:
        """Close this explicitly opened port."""
        if self._port.is_open:
            self._port.close()
