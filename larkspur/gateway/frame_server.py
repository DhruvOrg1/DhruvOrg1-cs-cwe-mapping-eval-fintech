"""TCP gateway for card-scheme authorization messages.

Acquiring terminals and the scheme switch keep long-lived TCP connections to
this gateway. Every message on the wire is framed with a 4-byte big-endian
length header followed by the ISO 8583 payload. The gateway reads one frame at
a time, hands the payload to the authorization handler and writes the framed
response back on the same connection.
"""
import asyncio
import logging
import struct
from collections.abc import Awaitable, Callable

logger = logging.getLogger(__name__)

FRAME_HEADER = struct.Struct(">I")
READ_TIMEOUT_SECONDS = 30

AuthorizationHandler = Callable[[bytes], Awaitable[bytes]]


async def _read_frame(reader: asyncio.StreamReader) -> bytes | None:
    header = await asyncio.wait_for(reader.read(FRAME_HEADER.size), READ_TIMEOUT_SECONDS)
    if not header:
        return None
    if len(header) < FRAME_HEADER.size:
        header += await asyncio.wait_for(reader.readexactly(FRAME_HEADER.size - len(header)), READ_TIMEOUT_SECONDS)
    (frame_length,) = FRAME_HEADER.unpack(header)

    payload = bytearray(frame_length)
    view = memoryview(payload)
    received = 0
    while received < frame_length:
        chunk = await asyncio.wait_for(reader.read(frame_length - received), READ_TIMEOUT_SECONDS)
        if not chunk:
            raise asyncio.IncompleteReadError(bytes(payload[:received]), frame_length)
        view[received : received + len(chunk)] = chunk
        received += len(chunk)
    return bytes(payload)


async def _write_frame(writer: asyncio.StreamWriter, payload: bytes) -> None:
    writer.write(FRAME_HEADER.pack(len(payload)) + payload)
    await writer.drain()


def build_connection_handler(handle_authorization: AuthorizationHandler):
    async def handle_connection(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        peer = writer.get_extra_info("peername")
        logger.info("Scheme connection opened", extra={"context": {"peer": str(peer)}})
        try:
            while True:
                frame = await _read_frame(reader)
                if frame is None:
                    break
                response = await handle_authorization(frame)
                await _write_frame(writer, response)
        except (asyncio.TimeoutError, asyncio.IncompleteReadError, ConnectionError):
            logger.warning("Scheme connection dropped", extra={"context": {"peer": str(peer)}})
        finally:
            writer.close()
            await writer.wait_closed()
            logger.info("Scheme connection closed", extra={"context": {"peer": str(peer)}})

    return handle_connection


async def serve(handle_authorization: AuthorizationHandler, host: str = "0.0.0.0", port: int = 8583) -> None:
    server = await asyncio.start_server(build_connection_handler(handle_authorization), host, port)
    async with server:
        await server.serve_forever()
