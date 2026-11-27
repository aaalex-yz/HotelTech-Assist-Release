import re
from django import template
from django.utils.html import format_html
from django.utils.text import Truncator

register = template.Library()

PRIORITY_RE = re.compile(
    r"^(?P<prefix>Demonstration [^:]+:\s*)?"
    r"[Pp]riority changed from (?P<old>.+?) to (?P<new>.+?)"
    r"(?:\.\s*Reason:\s*(?P<reason>.+))?\.?$",
    re.DOTALL,
)
STATUS_RE = re.compile(
    r"^(?P<prefix>Demonstration [^:]+:\s*)?"
    r"[Ss]tatus changed from (?P<old>.+?) to (?P<new>.+?)"
    r"(?:\.\s*Notes:\s*(?P<notes>.+))?\.?$",
    re.DOTALL,
)
ASSIGNED_RE = re.compile(
    r"^(?P<prefix>Demonstration [^:]+:\s*)?"
    r"[Aa]ssigned to (?P<assignee>.+?)\.?$",
    re.DOTALL,
)
DEMO_PREFIX_RE = re.compile(
    r"^(?P<prefix>Demonstration [^:]+:)\s*(?P<body>.+)$",
    re.DOTALL,
)
REASON_ONLY_RE = re.compile(r"^Reason:\s*(?P<reason>.+)$", re.DOTALL)


def _format_prefix(prefix):
    if not prefix:
        return ""
    return format_html("<em>{}</em> ", prefix.strip())


@register.filter
def format_activity_bullets(details):
    """Consistent bulleted layout for all activity types on request_detail.html."""
    text = (details or "").strip()

    # 1. PRIORITY_UPDATED (with or without Reason)
    m = PRIORITY_RE.match(text)
    if m:
        prefix_html = _format_prefix(m.group("prefix"))
        label = "priority" if m.group("prefix") else "Priority"
        if m.group("reason"):
            return format_html(
                "<ul>"
                "<li>{}{} changed from <em>{}</em> to <em>{}</em>.</li>"
                "<li><em>Reason:</em> {}</li>"
                "</ul>",
                prefix_html,
                label,
                m.group("old"),
                m.group("new"),
                m.group("reason").strip(),
            )
        return format_html(
            "<ul><li>{}{} changed from <em>{}</em> to <em>{}</em>.</li></ul>",
            prefix_html,
            label,
            m.group("old"),
            m.group("new"),
        )

    # 2. STATUS_UPDATED (with or without Notes, including seeded records)
    m = STATUS_RE.match(text)
    if m:
        prefix_html = _format_prefix(m.group("prefix"))
        label = "status" if m.group("prefix") else "Status"
        if m.group("notes"):
            return format_html(
                "<ul>"
                "<li>{}{} changed from <em>{}</em> to <em>{}</em>.</li>"
                "<li><em>Notes:</em> {}</li>"
                "</ul>",
                prefix_html,
                label,
                m.group("old"),
                m.group("new"),
                m.group("notes").strip(),
            )
        return format_html(
            "<ul><li>{}{} changed from <em>{}</em> to <em>{}</em>.</li></ul>",
            prefix_html,
            label,
            m.group("old"),
            m.group("new"),
        )

    # 3. ASSIGNED (live and seeded)
    m = ASSIGNED_RE.match(text)
    if m:
        prefix_html = _format_prefix(m.group("prefix"))
        label = "assigned" if m.group("prefix") else "Assigned"
        return format_html(
            "<ul><li>{}{} to <em>{}</em>.</li></ul>",
            prefix_html,
            label,
            m.group("assignee"),
        )

    # 4. Other seeded records (e.g., Demonstration note / Demonstration dataset)
    m = DEMO_PREFIX_RE.match(text)
    if m:
        return format_html(
            "<ul><li><em>{}</em> {}</li></ul>",
            m.group("prefix"),
            m.group("body"),
        )

    # 5. CREATED, NOTE, and any custom activity details
    return format_html("<ul><li>{}</li></ul>", text)


@register.filter
def format_table_details(details, max_chars=110):
    """Compact two-line layout for dashboard.html and security_dashboard.html tables."""
    text = (details or "").strip()

    m = PRIORITY_RE.match(text)
    if m:
        first_line = format_html(
            "Priority changed from <em>{}</em> to <em>{}</em>.",
            m.group("old"),
            m.group("new"),
        )
        if m.group("reason"):
            reason = Truncator(m.group("reason").strip()).chars(max_chars)
            return format_html(
                "<div>{}</div><div><em>Reason:</em> {}</div>",
                first_line,
                reason,
            )
        return first_line

    m = STATUS_RE.match(text)
    if m:
        first_line = format_html(
            "Status changed from <em>{}</em> to <em>{}</em>.",
            m.group("old"),
            m.group("new"),
        )
        if m.group("notes"):
            notes = Truncator(m.group("notes").strip()).chars(max_chars)
            return format_html(
                "<div>{}</div><div><em>Notes:</em> {}</div>",
                first_line,
                notes,
            )
        return first_line

    m = REASON_ONLY_RE.match(text)
    if m:
        reason = Truncator(m.group("reason").strip()).chars(max_chars)
        return format_html("<em>Reason:</em> {}", reason)

    return Truncator(text).chars(max_chars)