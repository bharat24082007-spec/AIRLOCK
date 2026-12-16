"""Versioned private desktop pipe protocol. No browser/native-message operations."""
import json
import math
import struct
from typing import BinaryIO

PROTOCOL = 1
APP_VERSION = "0.15.0-dev"
REQUEST_BYTES = 256 * 1024
RESPONSE_BYTES = 8 * 1024 * 1024

FIELDS: dict[str, tuple[str, ...]] = {
    "hello": ("version",), "health": (), "browser": (), "restart": (), "lab": (), "diagnostics": ("path",),
    "activity": ("filters",), "policy": (), "retention": ("limit", "confirmed"),
    "policy_update": ("revision", "config", "confirmed"),
    "inspect": ("path",), "forget": (), "cancel": (),
    "purify_open": ("scan", "sharing"), "purify_preview": ("operation", "page", "after"),
    "purify_run": ("operation", "plan"), "purify_export": ("operation", "path", "sha"),
    "purify_receipt": ("operation", "path"), "purify_close": ("operation",),
    "vault": ("command",),
    "vault_handoff": ("review", "output", "method", "path"),
}


class PipeError(RuntimeError):
    pass


def unique(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise PipeError("invalid_frame")
    return result


def invalid_number(_: str) -> None:
    raise PipeError("invalid_frame")


def finite_number(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise PipeError("invalid_frame")
    return number


def read(stream: BinaryIO, cap: int) -> dict | None:
    header = stream.read(4)
    if not header:
        return None
    if len(header) != 4:
        raise PipeError("invalid_frame")
    size, = struct.unpack("<I", header)
    if not 0 < size <= cap:
        raise PipeError("frame_limit")
    body = stream.read(size)
    if len(body) != size:
        raise PipeError("invalid_frame")
    try:
        value = json.loads(body.decode("utf-8"), object_pairs_hook=unique,
                           parse_constant=invalid_number, parse_float=finite_number)
    except (ValueError, RecursionError) as exc:
        raise PipeError("invalid_frame") from exc
    if type(value) is not dict:
        raise PipeError("invalid_frame")
    return value


def write(stream: BinaryIO, frame: dict, cap: int) -> None:
    body = json.dumps(frame, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    if not 0 < len(body) <= cap:
        raise PipeError("frame_limit")
    stream.write(struct.pack("<I", len(body)))
    stream.write(body)
    stream.flush()


def request(frame: dict) -> tuple[int, str, dict]:
    if set(frame) != {"v", "id", "op", "args"} or type(frame["v"]) is not int or frame["v"] != PROTOCOL:
        raise PipeError("invalid_frame")
    number, operation, arguments = frame["id"], frame["op"], frame["args"]
    if (type(number) is not int or not 0 < number <= 2**31 - 1
            or type(operation) is not str or operation not in FIELDS or type(arguments) is not dict
            or set(arguments) != set(FIELDS[operation])):
        raise PipeError("invalid_request")
    return number, operation, arguments
