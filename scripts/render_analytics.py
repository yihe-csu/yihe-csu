"""Render a compact native README block and accessible static SVG trends."""
from __future__ import annotations

import datetime as dt
import math
from html import escape

from update_activity import OWNER
from project_catalog import CATEGORIES, DISPLAY_LIMIT, projects


def category_series(history, now):
    repos = history.get("repositories", {})
    cohort = projects(history)
    dates = [(now.date() - dt.timedelta(days=offset)).isoformat() for offset in range(28, 0, -1)]
    result = {}
    for category in CATEGORIES:
        names = [name for name, cat in cohort if cat == category]
        if cohort and not names:
            continue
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
            result[category].append(sum(values) if values and all(value is not None for value in values) else None)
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
    cohort = projects(history)
    def total(metric):
        values = [get_metric(repos.get(name, {}), metric) for name, _ in cohort]
        available = bool(cohort) and all(value is not None and not stale(repos.get(name, {}), metric, now) for (name, _), value in zip(cohort, values))
        if metric in ("views", "clones"):
            bounds = {(repos.get(name, {}).get("windows", {}).get(metric, {}).get("start_date"),
                       repos.get(name, {}).get("windows", {}).get(metric, {}).get("end_date")) for name, _ in cohort}
            available = available and len(bounds) == 1 and all(start and end for start, end in bounds)
        return number(sum(values)) if available else "—"

    lines = [f"**{len(cohort)} projects tracked** · **{total('stars')} stars** · **{total('forks')} forks** · "
             f"**{total('views')} views / {total('clones')} clones** (reported windows)", "",
             f"<sub>Showing top {min(DISPLAY_LIMIT, len(cohort))} by views. Totals and chart cover all tracked projects; "
             '<a href="./data/traffic_history.json">full history</a> is retained for every project.</sub>', "",
             "| Project | Views / visitors¹ | Clones / cloners¹ | Stars · forks | Downloads² |",
             "| --- | ---: | ---: | ---: | ---: |"]
    ordered = sorted(cohort, key=lambda item: (
        get_metric(repos.get(item[0], {}), "views") is None,
        -(get_metric(repos.get(item[0], {}), "views") or 0), item[0].casefold()))
    for name, _ in ordered[:DISPLAY_LIMIT]:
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
    covered = bool(cohort) and all(value is not None for values in category_series(history, now).values() for value in values)
    if change is not None:
        trend = f"Views: {change:+.1f}% vs. preceding 14 complete UTC days."
    elif covered:
        trend = "Percentage change unavailable: preceding period recorded zero views."
    else:
        trend = "Comparison awaits 28 complete UTC days of coverage."
    updated = escape(history.get("updated_at", "Awaiting first collection"))
    if history.get("discovery", {}).get("error"):
        lines += ["", "<sub>Repository discovery is temporarily unavailable; using the last known public project list.</sub>"]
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
    """Draw observed daily counts, preserving gaps and genuine zero values."""
    bg, ink, muted, grid, border = (("#0d1117", "#e6edf3", "#9198a1", "#212b37", "#30363d")
                                    if dark else ("#ffffff", "#1f2937", "#64748b", "#e8edf4", "#d8e0eb"))
    colors = ["#79a9ff", "#47d4b5", "#f1b862"] if dark else ["#4361d9", "#098b79", "#b7791f"]
    series = category_series(history, now)
    known = [value for values in series.values() for value in values if value is not None]
    first = min((i for values in series.values() for i, value in enumerate(values) if value is not None), default=0)
    dates = [now.date() - dt.timedelta(days=offset) for offset in range(28, 0, -1)][first:]
    series = {category: values[first:] for category, values in series.items()}
    raw_step = max(max(known, default=0) / 5, 1)
    scale = 10 ** math.floor(math.log10(raw_step))
    step = next(factor * scale for factor in (1, 2, 5, 10) if factor * scale >= raw_step)
    maximum = max(step, math.ceil(max(known, default=0) / step) * step)
    left, right, top, bottom = 60, 724, 127, 278
    font = '-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif'
    date_range = f'{dates[0]:%d %b} – {dates[-1]:%d %b %Y}'
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="358" viewBox="0 0 760 358" role="img" aria-labelledby="title desc">',
             '<title id="title">Repository traffic · daily views</title>',
             '<desc id="desc">All tracked public projects by category over up to 28 complete UTC days. Leading unknown dates are omitted. Missing days remain gaps, not zero. Current UTC day excluded.</desc>',
             '<defs>']
    for i, color in enumerate(colors):
        parts.append(f'<linearGradient id="area-{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{color}" stop-opacity="0.16"/><stop offset="100%" stop-color="{color}" stop-opacity="0.01"/></linearGradient>')
    parts += ['</defs>', f'<rect x="0.5" y="0.5" width="759" height="357" rx="14" fill="{bg}" stroke="{border}"/>',
              f'<g font-family="{font}">',
              f'<text x="30" y="34" fill="{ink}" font-size="20" font-weight="650" letter-spacing="-0.4">Repository traffic</text>',
              f'<text x="30" y="56" fill="{muted}" font-size="12">Daily views · {date_range} · UTC</text>',
              f'<text x="728" y="35" fill="{muted}" font-size="10" text-anchor="end" letter-spacing="1.4">{len(projects(history))} PROJECTS</text>']
    for i, category in enumerate(series):
        style = CATEGORIES.index(category)
        x = 30 + i * 236
        label = "Developer tools" if category == "AI developer tool" else category
        project_count = sum(cat == category for _, cat in projects(history))
        dash = ' stroke-dasharray="5 4"' if style == 1 else (' stroke-dasharray="2 4"' if style == 2 else '')
        parts += [f'<path d="M{x} 84h24" stroke="{colors[style]}" stroke-width="2.8" stroke-linecap="round"{dash}/>',
                  f'<text x="{x+34}" y="88" fill="{ink}" font-size="12">{label}</text>',
                  f'<text x="{x+174}" y="88" fill="{muted}" font-size="11">{project_count} projects</text>']
    parts.append(f'<text x="{left}" y="114" fill="{muted}" font-size="9" letter-spacing="1.3">VIEWS</text>')
    for tick in range(int(maximum / step) + 1):
        value = tick * step
        y = bottom - value / maximum * (bottom-top)
        parts += [f'<path d="M{left} {y:.1f}H{right}" stroke="{grid}" stroke-width="1" stroke-dasharray="3 5"/>',
                  f'<text x="{left-12}" y="{y+4:.1f}" fill="{muted}" font-size="11" text-anchor="end">{value:,.0f}</text>']
    for i in sorted({round(n * (len(dates)-1) / 4) for n in range(5)}):
        x = left + i / max(len(dates)-1, 1) * (right-left)
        parts.append(f'<text x="{x:.1f}" y="300" fill="{muted}" font-size="11" text-anchor="middle">{dates[i]:%b %d}</text>')
    parts.append('</g>')
    for category, values in series.items():
        index = CATEGORIES.index(category)
        color = colors[index]
        segments, current = [], []
        for i, value in enumerate(values):
            if value is None:
                if current:
                    segments.append(current)
                    current = []
            else:
                current.append((left + i / max(len(dates)-1, 1) * (right-left), bottom - value / maximum * (bottom-top), i, value))
        if current:
            segments.append(current)
        parts.append(f'<g aria-label="{escape(category)}">')
        for segment in segments:
            commands = " ".join(f'{"M" if j == 0 else "L"}{x:.1f},{y:.1f}' for j, (x, y, _, _) in enumerate(segment))
            if len(segment) > 1:
                area = f'M{segment[0][0]:.1f},{bottom} ' + " ".join(f'L{x:.1f},{y:.1f}' for x, y, _, _ in segment) + f' L{segment[-1][0]:.1f},{bottom}Z'
                parts.append(f'<path d="{area}" fill="url(#area-{index})"/>')
            dash = ' stroke-dasharray="5 4"' if index == 1 else (' stroke-dasharray="2 4"' if index == 2 else '')
            parts.append(f'<path d="{commands}" fill="none" stroke="{color}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"{dash}/>')
            for x, y, i, value in segment:
                unit = "view" if value == 1 else "views"
                parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2" fill="{color}"><title>{dates[i].isoformat()}: {value:,} {unit}</title></circle>')
        if segments:
            x, y, _, _ = segments[-1][-1]
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{color}" stroke="{bg}" stroke-width="2"/>')
        parts.append('</g>')
    if not known:
        parts.append(f'<text x="392" y="207" fill="{muted}" font-family="{font}" font-size="13" text-anchor="middle">Awaiting traffic data</text>')
    parts += [f'<path d="M30 320H730" stroke="{grid}"/>',
              f'<text x="30" y="341" fill="{muted}" font-family="{font}" font-size="10">Missing days stay blank · current UTC day excluded</text>',
              '</svg>']
    return "\n".join(parts) + "\n"
