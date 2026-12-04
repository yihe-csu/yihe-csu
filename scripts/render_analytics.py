"""Render a compact native README block and accessible static SVG trends."""
from __future__ import annotations

import datetime as dt
import math
from html import escape

from update_activity import OWNER
from project_catalog import DISPLAY_LIMIT, projects


def selected_projects(history):
    repos = history.get("repositories", {})
    return sorted(projects(history), key=lambda item: (
        get_metric(repos.get(item[0], {}), "clones") is None,
        -(get_metric(repos.get(item[0], {}), "clones") or 0), item[0].casefold()))[:DISPLAY_LIMIT]


def repository_series(history, now):
    repos = history.get("repositories", {})
    dates = [(now.date() - dt.timedelta(days=offset)).isoformat() for offset in range(28, 0, -1)]
    result = {}
    for name, _ in selected_projects(history):
        result[name] = []
        for date in dates:
            row = repos.get(name, {}).get("daily", {}).get(date, {})
            observed = row.get("clones_observed_at")
            # Confirmation is metric-specific; refreshing views cannot finalize clones.
            confirmed = isinstance(observed, str) and observed[:10] > date
            result[name].append(row.get("clones") if confirmed else None)
    return result


def clone_change(history, now):
    series = repository_series(history, now)
    if not series or any(value is None for values in series.values() for value in values):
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
             f"<sub>Table and chart show top {min(DISPLAY_LIMIT, len(cohort))} by clones. Totals cover all tracked projects; "
             '<a href="./data/traffic_history.json">full history</a> is retained for every project.</sub>', "",
             "| Project | Clones / cloners¹ | Views / visitors¹ | Stars · forks | Downloads² |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for name, _ in selected_projects(history):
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
        lines.append(f"| [{name}](https://github.com/{OWNER}/{name}) | {cell('clones')} | {cell('views')} | "
                     f"{cell('stars')} · {cell('forks')} | {cell('downloads')} |")
    change = clone_change(history, now)
    series = repository_series(history, now)
    covered = bool(series) and all(value is not None for values in series.values() for value in values)
    if change is not None:
        trend = f"Current top {len(series)} clones: {change:+.1f}% vs. preceding 14 complete UTC days."
    elif covered:
        trend = "Percentage change unavailable: preceding period recorded zero clones."
    else:
        trend = "Clone comparison awaits 28 complete UTC days of coverage for the current top repositories."
    updated = escape(history.get("updated_at", "Awaiting first collection"))
    if history.get("discovery", {}).get("error"):
        lines += ["", "<sub>Repository discovery is temporarily unavailable; using the last known public project list.</sub>"]
    lines += ["", "<picture>",
              '  <source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/traffic-dark.svg">',
              '  <img src="./assets/analytics/traffic-light.svg" alt="Daily clones for the top-ranked repositories by latest reported clone counts; gaps indicate missing data" width="760">',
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
    colors = (["#88aaff", "#4fd3b0", "#f6b168", "#cb9ced", "#f293a8", "#6ecde8", "#b1bbc9"]
              if dark else ["#4361d9", "#098b79", "#c66b16", "#a94eb4", "#d64f67", "#2e8da8", "#68748a"])
    patterns = ("", "6 3", "2 4", "10 3 2 3", "4 3", "1 3", "8 4")
    series = repository_series(history, now)
    known = [value for values in series.values() for value in values if value is not None]
    first = min((i for values in series.values() for i, value in enumerate(values) if value is not None), default=0)
    dates = [now.date() - dt.timedelta(days=offset) for offset in range(28, 0, -1)][first:]
    series = {name: values[first:] for name, values in series.items()}
    raw_step = max(max(known, default=0) / 5, 1)
    scale = 10 ** math.floor(math.log10(raw_step))
    step = next(factor * scale for factor in (1, 2, 5, 10) if factor * scale >= raw_step)
    maximum = max(step, math.ceil(max(known, default=0) / step) * step)
    extra_legend_height = max(math.ceil(len(series)/4)-1, 0) * 24
    left, right, top, bottom = 60, 724, 127+extra_legend_height, 278+extra_legend_height
    height = 358+extra_legend_height
    font = '-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif'
    date_range = f'{dates[0]:%d %b} – {dates[-1]:%d %b %Y}'
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" viewBox="0 0 760 {height}" role="img" aria-labelledby="title desc">',
             '<title id="title">Repository clones · top repositories</title>',
             '<desc id="desc">Individual daily clone counts for the current highest-ranked repositories over up to 28 complete UTC days. Each curve is one repository. Leading unknown dates are omitted. Missing days remain gaps, not zero. Current UTC day excluded.</desc>',
              f'<rect x="0.5" y="0.5" width="759" height="{height-1}" rx="14" fill="{bg}" stroke="{border}"/>',
              f'<g font-family="{font}">',
              f'<text x="30" y="34" fill="{ink}" font-size="20" font-weight="650" letter-spacing="-0.4">Repository clones</text>',
              f'<text x="30" y="56" fill="{muted}" font-size="12">Daily clones · {date_range} · UTC</text>',
              f'<text x="728" y="35" fill="{muted}" font-size="10" text-anchor="end" letter-spacing="1.2">TOP {len(series)} · {len(projects(history))} TRACKED</text>']
    for i, name in enumerate(series):
        x, y = 30 + (i % 4) * 180, 84 + (i // 4) * 24
        label = name if len(name) <= 21 else name[:18] + "…"
        pattern = patterns[i % len(patterns)]
        dash = f' stroke-dasharray="{pattern}"' if pattern else ''
        parts += [f'<g><title>{escape(name)}</title>',
                  f'<defs><clipPath id="legend-{i}"><rect x="{x+30}" y="{y-13}" width="140" height="20"/></clipPath></defs>',
                  f'<path d="M{x} {y}h22" stroke="{colors[i % len(colors)]}" stroke-width="2.5" stroke-linecap="round"{dash}/>',
                  f'<text x="{x+30}" y="{y+4}" fill="{ink}" font-size="11" clip-path="url(#legend-{i})">{escape(label)}</text></g>']
    parts.append(f'<text x="{left}" y="{top-13}" fill="{muted}" font-size="9" letter-spacing="1.3">CLONES</text>')
    for tick in range(int(maximum / step) + 1):
        value = tick * step
        y = bottom - value / maximum * (bottom-top)
        parts += [f'<path d="M{left} {y:.1f}H{right}" stroke="{grid}" stroke-width="1" stroke-dasharray="3 5"/>',
                  f'<text x="{left-12}" y="{y+4:.1f}" fill="{muted}" font-size="11" text-anchor="end">{value:,.0f}</text>']
    for i in sorted({round(n * (len(dates)-1) / 4) for n in range(5)}):
        x = left + i / max(len(dates)-1, 1) * (right-left)
        parts.append(f'<text x="{x:.1f}" y="{bottom+22}" fill="{muted}" font-size="11" text-anchor="middle">{dates[i]:%b %d}</text>')
    parts.append('</g>')
    for index, (name, values) in enumerate(series.items()):
        color = colors[index % len(colors)]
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
        parts.append(f'<g aria-label="{escape(name)}">')
        for segment in segments:
            commands = " ".join(f'{"M" if j == 0 else "L"}{x:.1f},{y:.1f}' for j, (x, y, _, _) in enumerate(segment))
            pattern = patterns[index % len(patterns)]
            dash = f' stroke-dasharray="{pattern}"' if pattern else ''
            parts.append(f'<path d="{commands}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"{dash}/>')
            for x, y, i, value in segment:
                unit = "clone" if value == 1 else "clones"
                parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.7" fill="{color}"><title>{dates[i].isoformat()}: {value:,} {unit}</title></circle>')
        if segments:
            x, y, _, _ = segments[-1][-1]
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{color}" stroke="{bg}" stroke-width="2"/>')
        parts.append('</g>')
    if not known:
        parts.append(f'<text x="392" y="{(top+bottom)/2:.1f}" fill="{muted}" font-family="{font}" font-size="13" text-anchor="middle">Awaiting traffic data</text>')
    parts += [f'<path d="M30 {height-38}H730" stroke="{grid}"/>',
              f'<text x="30" y="{height-17}" fill="{muted}" font-family="{font}" font-size="10">Missing days stay blank · current UTC day excluded</text>',
              '</svg>']
    return "\n".join(parts) + "\n"
