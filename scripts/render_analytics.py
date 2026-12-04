"""Render a compact native README block and accessible static SVG trends."""
from __future__ import annotations

import datetime as dt
from html import escape

from update_activity import OWNER, REPOS


def category_series(history, now):
    repos = history.get("repositories", {})
    dates = [(now.date() - dt.timedelta(days=offset)).isoformat() for offset in range(28, 0, -1)]
    result = {}
    for category in dict.fromkeys(category for _, category in REPOS):
        names = [name for name, cat in REPOS if cat == category]
        result[category] = []
        for date in dates:
            values = []
            for name in names:
                row = repos.get(name, {}).get("daily", {}).get(date, {})
                observed = row.get("views_observed_at")
                # A day is complete only when successfully read on a later UTC date.
                # An outage can otherwise promote a partial day's counter to final.
                confirmed = isinstance(observed, str) and observed[:10] > date
                values.append(row.get("views") if confirmed else None)
            result[category].append(sum(values) if all(value is not None for value in values) else None)
    return result


def view_change(history, now):
    series = category_series(history, now)
    if any(value is None for values in series.values() for value in values):
        return None
    previous = sum(sum(values[:14]) for values in series.values())
    current = sum(sum(values[14:]) for values in series.values())
    return (current - previous) / previous * 100 if previous else None


def get_metric(record, metric):
    if metric in ("views", "clones"):
        return record.get("windows", {}).get(metric, {}).get("count")
    return record.get("metadata", {}).get(metric)


def stale(record, metric, now):
    if "repository" in record.get("errors", {}) or metric in record.get("errors", {}):
        return True
    if metric in ("views", "clones"):
        observed = record.get("windows", {}).get(metric, {}).get("observed_at")
    else:
        key = "downloads_observed_at" if metric == "downloads" else "observed_at"
        observed = record.get("metadata", {}).get(key)
    if observed is None:
        return True
    return now - dt.datetime.fromisoformat(observed.replace("Z", "+00:00")) > dt.timedelta(hours=2)


def number(value):
    return "—" if value is None else f"{value:,}"


def render_block(history, now):
    repos = history.get("repositories", {})
    def total(metric):
        values = [get_metric(repos.get(name, {}), metric) for name, _ in REPOS]
        available = all(value is not None and not stale(repos.get(name, {}), metric, now) for (name, _), value in zip(REPOS, values))
        if metric in ("views", "clones"):
            bounds = {(repos.get(name, {}).get("windows", {}).get(metric, {}).get("start_date"),
                       repos.get(name, {}).get("windows", {}).get(metric, {}).get("end_date")) for name, _ in REPOS}
            available = available and len(bounds) == 1 and all(start and end for start, end in bounds)
        return number(sum(values)) if available else "—"

    lines = [f"**{len(REPOS)} projects** · **{total('stars')} stars** · **{total('forks')} forks** · "
             f"**{total('views')} views / {total('clones')} clones** (reported windows)", "",
             "| Project | Views / visitors¹ | Clones / cloners¹ | Stars · forks | Downloads² |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for name, _ in REPOS:
        record = repos.get(name, {})
        def cell(metric):
            value = get_metric(record, metric)
            text = number(value)
            if metric in ("views", "clones"):
                unique = record.get("windows", {}).get(metric, {}).get("uniques")
                text += " / " + number(unique)
            if value is not None and stale(record, metric, now):
                text += " †"
            return text
        lines.append(f"| [{name}](https://github.com/{OWNER}/{name}) | {cell('views')} | {cell('clones')} | "
                     f"{cell('stars')} · {cell('forks')} | {cell('downloads')} |")
    change = view_change(history, now)
    covered = all(value is not None for values in category_series(history, now).values() for value in values)
    if change is not None:
        trend = f"Views: {change:+.1f}% vs. preceding 14 complete UTC days."
    elif covered:
        trend = "Percentage change unavailable: preceding period recorded zero views."
    else:
        trend = "Comparison awaits 28 complete UTC days of coverage."
    updated = escape(history.get("updated_at", "Awaiting first collection"))
    lines += ["", "<picture>",
              '  <source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/traffic-dark.svg">',
              '  <img src="./assets/analytics/traffic-light.svg" alt="Daily repository views by project category over the last 28 complete UTC days; gaps indicate missing data" width="760">',
              "</picture>", "",
              "<sub>¹ Latest reported ~14d windows; reporting may lag. Totals hidden when windows differ; exact UTC bounds in saved data. "
              "Unique visitors/cloners are per repository/window, not summed across days or projects. "
              "² Published release-asset downloads, including prereleases; source archives excluded. "
              "— unavailable; † last successful value, currently stale.</sub>", "",
              f"<sub>{trend} Scheduled hourly via GitHub Actions; latest collection attempt: {updated}. "
              '<a href="./docs/analytics.md">Metric definitions &amp; setup</a>.</sub>']
    return "\n".join(lines)


def render_chart(history, now, *, dark=False):
    bg, fg, grid = ("#0d1117", "#9198a1", "#30363d") if dark else ("#ffffff", "#59636e", "#d1d9e0")
    colors = ["#58a6ff", "#3fb9a2"] if dark else ["#0969da", "#087f72"]
    series = category_series(history, now)
    known = [value for values in series.values() for value in values if value is not None]
    maximum = max(max(known, default=0), 2)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="226" viewBox="0 0 760 226" role="img" aria-labelledby="title desc">',
             '<title id="title">Repository views · last 28 complete UTC days</title>',
             '<desc id="desc">Research software and developer tools. Counts aggregate only dates with complete category coverage. Missing dates are gaps, not zero. Current UTC day excluded.</desc>',
             f'<rect width="760" height="226" rx="8" fill="{bg}"/>',
             f'<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif" font-size="11" fill="{fg}">',
             '<text x="52" y="23" font-size="13" font-weight="600">Repository views · daily</text>']
    for i, (category, values) in enumerate(series.items()):
        label = "Research software" if category == "Research software" else "Developer tools"
        x = 439 if i == 0 else 605
        parts += [f'<circle cx="{x}" cy="19" r="3" fill="{colors[i]}"/>', f'<text x="{x+9}" y="23">{label}</text>']
    for fraction in (0, 0.5, 1):
        y = 171 - fraction * 119
        parts += [f'<path d="M52 {y:g}H736" stroke="{grid}" stroke-width="0.7"/>',
                  f'<text x="43" y="{y+4:g}" text-anchor="end">{maximum*fraction:,.0f}</text>']
    for offset in (0, 9, 18, 27):
        date = now.date() - dt.timedelta(days=28-offset)
        x = 52 + offset / 27 * 684
        parts.append(f'<text x="{x:g}" y="191" text-anchor="middle">{date:%m/%d}</text>')
    for color, values in zip(colors, series.values()):
        connected = False
        commands = []
        for i, value in enumerate(values):
            if value is None:
                connected = False
                continue
            x, y = 52 + i / 27 * 684, 171 - value / maximum * 119
            commands.append(f'{"L" if connected else "M"}{x:.1f},{y:.1f}')
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2" fill="{color}"/>')
            connected = True
        if commands:
            parts.append(f'<path d="{" ".join(commands)}" fill="none" stroke="{color}" stroke-width="2"/>')
    if not known:
        parts.append('<text x="394" y="111" text-anchor="middle">Awaiting traffic data</text>')
    parts += ['<text x="52" y="216">UTC · current day excluded · gaps = incomplete coverage</text>', '</g></svg>']
    return "\n".join(parts) + "\n"
