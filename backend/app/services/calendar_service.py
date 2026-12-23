import csv
import io
from datetime import datetime, timedelta, timezone
from typing import List


def generate_calendar_events(
    product_name: str,
    platforms: List[str],
    duration_days: int,
) -> List[dict]:
    active = platforms or ["Instagram", "Facebook", "Email"]
    start = datetime.now(timezone.utc).date()
    events: List[dict] = []
    step = max(2, duration_days // max(len(active) * 2, 4))

    day_offset = 0
    idx = 1
    while day_offset < duration_days and len(events) < 24:
        platform = active[(idx - 1) % len(active)]
        event_date = start + timedelta(days=day_offset)
        phase = "Launch" if day_offset < duration_days * 0.25 else ("Momentum" if day_offset < duration_days * 0.75 else "Retargeting")
        events.append(
            {
                "id": f"evt-{idx}",
                "date": event_date.isoformat(),
                "platform": platform,
                "phase": phase,
                "title": f"{platform}: {product_name} — {phase} Post #{idx}",
                "notes": f"Publish scheduled {platform} creative and monitor CTR.",
            }
        )
        idx += 1
        day_offset += step
    return events


def export_calendar_csv(events: List[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Date", "Platform", "Phase", "Title", "Notes"])
    for ev in events:
        writer.writerow([
            ev.get("id", ""),
            ev.get("date", ""),
            ev.get("platform", ""),
            ev.get("phase", ""),
            ev.get("title", ""),
            ev.get("notes", ""),
        ])
    return buf.getvalue().encode("utf-8")


def export_calendar_ics(events: List[dict], campaign_title: str) -> bytes:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Atelier//AI Campaign Studio//EN",
        f"X-WR-CALNAME:{campaign_title}",
    ]
    for ev in events:
        dt = str(ev.get("date", "2026-01-01")).replace("-", "")
        uid = f"{ev.get('id', 'evt')}@atelier.studio"
        summary = str(ev.get("title", "Campaign Post")).replace("\n", " ")
        desc = str(ev.get("notes", "")).replace("\n", " ")
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTART;VALUE=DATE:{dt}",
                f"SUMMARY:{summary}",
                f"DESCRIPTION:{desc}",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines).encode("utf-8")
