"""Parse a public iCalendar feed into events.

Argus has no other calendar parser. This module reads VEVENT records from a
``text/calendar`` body, or from a URL that ends in ``.ics`` or has an ``ical``
path segment. It does not expand recurrence rules.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from argus.extraction.models import ExtractedContent, ExtractorName

MAX_CALENDAR_CHARS = 2_000_000
MAX_CALENDAR_EVENTS = 2_000
_MAX_FIELD_CHARS = 2_000
_EVENT_FIELDS = ("Summary", "Start", "End", "Location", "UID")
_DURATION = re.compile(
    r"^P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$"
)
_DATE_VALUE = re.compile(r"^(\d{4})(\d{2})(\d{2})$")
_DATE_TIME_VALUE = re.compile(
    r"^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})(Z)?$"
)
_RENDERED_TRAILER = re.compile(r"(?m)^(\d+) calendar events\.$")


@dataclass(frozen=True, slots=True)
class CalendarEvent:
    """One VEVENT the caller can store without the raw feed."""

    summary: str
    start: str
    end: str
    location: str
    uid: str

    def as_dict(self) -> dict[str, str]:
        return {
            "summary": self.summary,
            "start": self.start,
            "end": self.end,
            "location": self.location,
            "uid": self.uid,
        }


def url_is_calendar(url: str) -> bool:
    """Return whether ``url`` addresses a calendar feed."""

    try:
        path = urlsplit(url).path.lower()
    except ValueError:
        return False
    if path.endswith(".ics"):
        return True
    return any(segment == "ical" for segment in path.split("/"))


def content_type_is_calendar(content_type: str | None) -> bool:
    """Return whether an HTTP media type is an iCalendar body."""

    if not isinstance(content_type, str):
        return False
    media = content_type.split(";", 1)[0].strip().lower()
    return media == "text/calendar"


def body_is_calendar(body: str) -> bool:
    """Return whether ``body`` starts as an iCalendar object."""

    if not isinstance(body, str):
        return False
    head = body.lstrip("\ufeff").lstrip()[:64].upper()
    return head.startswith("BEGIN:VCALENDAR")


def parse_calendar(body: str) -> tuple[CalendarEvent, ...]:
    """Return VEVENT records from an iCalendar body.

    An oversized body returns no events. The caller reports that as a feed
    failure instead of storing a truncated object.
    """

    if not isinstance(body, str) or len(body) > MAX_CALENDAR_CHARS:
        return ()
    events: list[CalendarEvent] = []
    depth = 0
    vevent_depth = 0
    props: dict[str, tuple[dict[str, str], str]] | None = None
    for line in _unfold(body):
        if len(events) >= MAX_CALENDAR_EVENTS:
            break
        upper = line.upper()
        if upper.startswith("BEGIN:"):
            depth += 1
            if upper.split(":", 1)[1] == "VEVENT" and vevent_depth == 0:
                props = {}
                vevent_depth = depth
            continue
        if upper.startswith("END:"):
            name = upper.split(":", 1)[1]
            if name == "VEVENT" and props is not None and depth == vevent_depth:
                event = _event_from_props(props)
                if event is not None:
                    events.append(event)
                props = None
                vevent_depth = 0
            depth = max(0, depth - 1)
            continue
        if props is None or depth != vevent_depth:
            continue
        parsed = _content_line(line)
        if parsed is None:
            continue
        name, params, value = parsed
        if name in {"SUMMARY", "DTSTART", "DTEND", "DURATION", "LOCATION", "UID"}:
            props[name] = (params, value)
    return tuple(events)


def render_events(events: tuple[CalendarEvent, ...] | list[CalendarEvent]) -> str:
    """Return a stable text form that round-trips through ``events_from_rendered_text``."""

    blocks = []
    for event in events:
        blocks.append(
            "\n".join(
                f"{label}: {_one_line(value)}"
                for label, value in zip(_EVENT_FIELDS, (
                    event.summary,
                    event.start,
                    event.end,
                    event.location,
                    event.uid,
                ), strict=True)
            )
        )
    body = "\n\n".join(blocks)
    trailer = f"{len(events)} calendar events."
    if not body:
        return trailer
    return f"{body}\n\n{trailer}"


def events_from_rendered_text(text: str) -> list[CalendarEvent]:
    """Restore events from :func:`render_events` text.

    Article text returns an empty list. The accepted extraction record stores
    the rendered text, and this function puts the events back on the result.
    """

    if not isinstance(text, str) or " calendar events." not in text:
        return []
    match = _RENDERED_TRAILER.search(text)
    if match is None:
        return []
    count = int(match.group(1))
    body = text[: match.start()].strip("\r\n")
    if count == 0:
        return [] if body == "" else []
    blocks = [block for block in re.split(r"\n\s*\n", body) if block.strip()]
    if len(blocks) != count:
        return []
    events: list[CalendarEvent] = []
    for block in blocks:
        lines = block.splitlines()
        if len(lines) != len(_EVENT_FIELDS):
            return []
        values: list[str] = []
        for label, line in zip(_EVENT_FIELDS, lines, strict=True):
            prefix = f"{label}: "
            if not line.startswith(prefix):
                return []
            values.append(line[len(prefix) :])
        events.append(CalendarEvent(*values))
    return events


def interpret_calendar_response(
    url: str,
    body: str,
    *,
    content_type: str = "",
    extractor: ExtractorName,
) -> ExtractedContent | None:
    """Return a calendar result, a feed error, or None for an HTML document.

    None tells the caller to keep the normal page extractor. A calendar media
    type or a calendar URL whose body is not HTML must produce events.
    """

    if not isinstance(body, str):
        body = ""
    calendar_type = content_type_is_calendar(content_type) or body_is_calendar(body)
    named_feed = url_is_calendar(url)
    if not calendar_type and not named_feed:
        return None
    if named_feed and not calendar_type and _looks_like_html(body):
        return None
    if len(body) > MAX_CALENDAR_CHARS:
        return ExtractedContent(url=url, error=f"{extractor.value}: calendar feed is too large")
    events = parse_calendar(body)
    if not events:
        return ExtractedContent(
            url=url, error=f"{extractor.value}: calendar feed has no events"
        )
    text = render_events(events)
    summary = next((event.summary for event in events if event.summary), "Calendar")
    return ExtractedContent(
        url=url,
        title=_one_line(summary)[:200] or "Calendar",
        text=text,
        word_count=len(text.split()),
        extractor=extractor,
        events=list(events),
    )


def _looks_like_html(body: str) -> bool:
    head = body.lstrip("\ufeff").lstrip()[:32].lower()
    return head.startswith(("<!doctype html", "<html", "<head", "<body"))


def _one_line(value: str) -> str:
    return value.replace("\r", " ").replace("\n", " ").strip()


def _unfold(body: str) -> list[str]:
    text = body.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines: list[str] = []
    for line in text.split("\n"):
        if lines and line.startswith((" ", "\t")):
            lines[-1] += line[1:]
        elif line:
            lines.append(line)
    return lines


def _content_line(line: str) -> tuple[str, dict[str, str], str] | None:
    name_part, value = _split_colon(line)
    if name_part is None:
        return None
    pieces = _split_semicolons(name_part)
    if not pieces or not pieces[0]:
        return None
    params: dict[str, str] = {}
    for piece in pieces[1:]:
        if "=" not in piece:
            continue
        key, raw = piece.split("=", 1)
        if len(raw) >= 2 and raw.startswith('"') and raw.endswith('"'):
            raw = raw[1:-1]
        params[key.upper()] = raw
    return pieces[0].upper(), params, _unescape(value)


def _split_colon(line: str) -> tuple[str | None, str]:
    quoted = False
    for index, char in enumerate(line):
        if char == '"':
            quoted = not quoted
        elif char == ":" and not quoted:
            return line[:index], line[index + 1 :]
    return None, ""


def _split_semicolons(value: str) -> list[str]:
    quoted = False
    pieces: list[str] = []
    current: list[str] = []
    for char in value:
        if char == '"':
            quoted = not quoted
            current.append(char)
        elif char == ";" and not quoted:
            pieces.append("".join(current))
            current = []
        else:
            current.append(char)
    pieces.append("".join(current))
    return pieces


def _unescape(value: str) -> str:
    chars: list[str] = []
    index = 0
    while index < len(value):
        char = value[index]
        if char == "\\" and index + 1 < len(value):
            escaped = value[index + 1]
            if escaped in {"n", "N"}:
                chars.append("\n")
            else:
                chars.append(escaped)
            index += 2
            continue
        chars.append(char)
        index += 1
    return "".join(chars)[:_MAX_FIELD_CHARS]


def _event_from_props(
    props: dict[str, tuple[dict[str, str], str]],
) -> CalendarEvent | None:
    summary = _prop_text(props, "SUMMARY")
    location = _prop_text(props, "LOCATION")
    uid = _prop_text(props, "UID")
    start = _format_when(*(props.get("DTSTART") or ({}, "")))
    end = _format_when(*(props.get("DTEND") or ({}, "")))
    if not end and "DURATION" in props:
        end = _apply_duration(start, props["DURATION"][1])
    if not any((summary, start, uid)):
        return None
    return CalendarEvent(
        summary=summary,
        start=start,
        end=end,
        location=location,
        uid=uid,
    )


def _prop_text(props: dict[str, tuple[dict[str, str], str]], name: str) -> str:
    value = props.get(name)
    if value is None:
        return ""
    return _one_line(value[1])


def _format_when(params: dict[str, str], value: str) -> str:
    raw = value.strip()
    if not raw:
        return ""
    date_match = _DATE_VALUE.fullmatch(raw)
    value_kind = params.get("VALUE", "").upper()
    if date_match is not None and value_kind != "DATE-TIME":
        year, month, day = (int(part) for part in date_match.groups())
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            return ""
    time_match = _DATE_TIME_VALUE.fullmatch(raw)
    if time_match is None:
        return raw[:_MAX_FIELD_CHARS]
    year, month, day, hour, minute, second, zulu = time_match.groups()
    try:
        moment = datetime(
            int(year),
            int(month),
            int(day),
            int(hour),
            int(minute),
            int(second),
        )
    except ValueError:
        return ""
    if zulu:
        return moment.isoformat() + "Z"
    tzid = params.get("TZID", "")
    if not tzid:
        return moment.isoformat()
    try:
        zone = ZoneInfo(tzid)
    except (ZoneInfoNotFoundError, ValueError):
        return moment.isoformat()
    return moment.replace(tzinfo=zone).isoformat()


def _apply_duration(start: str, duration: str) -> str:
    match = _DURATION.fullmatch(duration.strip().upper())
    if match is None or start == "" or match.group(0) in {"P", "PT"}:
        return ""
    weeks, days, hours, minutes, seconds = (int(part or 0) for part in match.groups())
    if weeks == days == hours == minutes == seconds == 0:
        return ""
    parsed = _parse_rendered_start(start)
    if parsed is None:
        return ""
    moment, date_only = parsed
    if date_only and (hours or minutes or seconds):
        return ""
    updated = moment + timedelta(
        weeks=weeks,
        days=days,
        hours=hours,
        minutes=minutes,
        seconds=seconds,
    )
    if date_only:
        return updated.date().isoformat()
    text = updated.isoformat()
    if text.endswith("+00:00") and start.endswith("Z"):
        return text[: -len("+00:00")] + "Z"
    return text


def _parse_rendered_start(value: str) -> tuple[datetime, bool] | None:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            day = date.fromisoformat(value)
        except ValueError:
            return None
        return datetime(day.year, day.month, day.day), True
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        return datetime.fromisoformat(text), False
    except ValueError:
        return None
