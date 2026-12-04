"""Render a compact native README block and accessible static SVG trends."""
from __future__ import annotations

import datetime as dt
import math
from html import escape

from update_activity import OWNER
from project_catalog import DISPLAY_LIMIT, projects
from analytics_style import colors as palette_colors, theme
from smooth_curve import pchip_path

TREND_DAYS = 7


def trend_dates(now):
    return [now.date() - dt.timedelta(days=offset) for offset in range(TREND_DAYS, 0, -1)]


def selected_projects(history):
    repos = history.get("repositories", {})
    return sorted(projects(history), key=lambda item: (
        get_metric(repos.get(item[0], {}), "clones") is None,
        -(get_metric(repos.get(item[0], {}), "clones") or 0), item[0].casefold()))[:DISPLAY_LIMIT]


def repository_series(history, now):
    repos = history.get("repositories", {})
    dates = [date.isoformat() for date in trend_dates(now)]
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


def get_metric(record, metric):
    if metric in ("views", "clones"):
        # Sum latest saved daily observations, never overlapping API-window totals.
        values = [row[metric] for row in record.get("daily", {}).values() if row.get(metric) is not None]
        return sum(values) if values else None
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


def metric_cell(record, metric, now, *, bold=False):
    value = get_metric(record, metric)
    text = number(value)
    if bold and value is not None:
        text = f'**{text}**'
    if value is not None and stale(record, metric, now):
        text += ' <sub>stale</sub>'
    return text


def render_bar_assets(history):
    selected = selected_projects(history)
    records = history.get('repositories', {})
    maximum = max((get_metric(records[name], 'clones') or 0 for name, _ in selected), default=0)
    assets = {}
    for index in range(DISPLAY_LIMIT):
        value = get_metric(records[selected[index][0]], 'clones') if index < len(selected) else None
        fraction = 0 if value is None or maximum <= 0 else min(max(value / maximum, 0), 1)
        for dark in (False, True):
            variant = 'dark' if dark else 'light'
            fill, track = ('#94a3b8', '#30363d') if dark else ('#64748b', '#e5e7eb')
            assets[f'assets/analytics/clones-{index+1}-{variant}.svg'] = (
                '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="4" viewBox="0 0 48 4">'
                '<title>Relative clones; full width is the largest displayed count</title>'
                f'<rect id="clone-track" width="48" height="4" rx="2" fill="{track}"/>'
                f'<rect id="clone-bar" width="{48*fraction:.3f}" height="4" rx="2" fill="{fill}"/>'
                '</svg>\n')
    return assets

def render_block(history, now):
    repos=history.get('repositories',{})
    dates = [date for name, _ in projects(history) for date, row in repos.get(name, {}).get('daily', {}).items()
             if row.get('clones') is not None or row.get('views') is not None]
    period = f' · since {min(dates)}' if dates else ''
    lines=[f'<sub>Recorded traffic totals{period}</sub>', '',
           '| Repository | Clones | Views | Stars | Downloads |',
           '| --- | :--- | ---: | ---: | ---: |']
    for index,(name,_) in enumerate(selected_projects(history)):
        prefix=f'./assets/analytics/clones-{index+1}'
        bar=(f'<picture><source media="(prefers-color-scheme: dark)" srcset="{prefix}-dark.svg">'
             f'<img src="{prefix}-light.svg" width="48" height="4" alt=""></picture>')
        values = [metric_cell(repos[name], m, now, bold=(m=='clones')) for m in ('clones','views','stars','downloads')]
        lines.append(f'| [{name}](https://github.com/{OWNER}/{name}) | {bar} {values[0]} | ' + ' | '.join(values[1:]) + ' |')
    lines += ["", "<picture>",
              '  <source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/traffic-dark.svg">',
              '  <img src="./assets/analytics/traffic-light.svg" alt="Daily clones over the last seven complete UTC days for the top repositories by recorded cumulative clones; legend values are for the last displayed date; gaps indicate missing data" width="760">',
              "</picture>"]
    return "\n".join(lines)


def render_chart(history, now, *, dark=False):
    """Draw observed daily counts, preserving gaps and genuine zero values."""
    t=theme(dark)
    bg,ink,muted,grid=(t[k] for k in ("bg","ink","muted","grid"))
    colors=palette_colors(dark)
    series = repository_series(history, now)
    known = [value for values in series.values() for value in values if value is not None]
    dates = trend_dates(now)
    raw_step = max(max(known, default=0) / 5, 1)
    scale = 10 ** math.floor(math.log10(raw_step))
    step = next(factor * scale for factor in (1, 2, 5, 10) if factor * scale >= raw_step)
    maximum = max(step, math.ceil(max(known, default=0) / step) * step)
    extra_legend_height = max(math.ceil(len(series)/4)-1, 0) * 20
    left, right, top, bottom = 48, 740, 86+extra_legend_height, 320
    height = 350
    font = '-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif'
    date_range = f'{dates[0]:%d %b} – {dates[-1]:%d %b %Y}'
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" viewBox="0 0 760 {height}" role="img" aria-labelledby="title desc">',
             '<title id="title">Daily clones · top repositories</title>',
             '<desc id="desc">Daily clone counts for the top repositories by recorded cumulative clones over the last seven complete UTC dates. Each curve is one repository. Legend values are for the last displayed date; unavailable is not zero. Missing days remain gaps. Current UTC day excluded.</desc>',
              f'<rect x="0.5" y="0.5" width="759" height="{height-1}" rx="6" fill="{bg}" stroke="{grid}"/>',
              f'<g font-family="{font}">',
              f'<text x="20" y="25" fill="{ink}" font-size="16" font-weight="650">Daily clones</text>',
              f'<text x="20" y="44" fill="{muted}" font-size="11">{date_range} · UTC</text>',
              f'<text x="740" y="25" fill="{muted}" font-size="10.5" text-anchor="end">Latest day · {dates[-1]:%b %d}</text>']
    for i, name in enumerate(series):
        x, y = 20 + (i % 4) * 180, 64 + (i // 4) * 20
        label = name if len(name) <= 21 else name[:18] + "…"
        latest = number(series[name][-1])
        value_width = max(24, len(latest)*7)
        label_width = max(0, 174-22-8-value_width)
        parts += [f'<g><title>{escape(name)}</title>',
                  f'<desc>{dates[-1].isoformat()}: {latest} clones</desc>',
                  f'<defs><clipPath id="legend-{i}"><rect x="{x+22}" y="{y-12}" width="{label_width}" height="18"/></clipPath></defs>',
                  f'<path d="M{x} {y}h14" stroke="{colors[i % len(colors)]}" stroke-width="2.4" stroke-linecap="round"/>',
                  f'<text x="{x+22}" y="{y+4}" fill="{ink}" font-size="11" clip-path="url(#legend-{i})">{escape(label)}</text>',
                  f'<text x="{x+170}" y="{y+4}" fill="{muted}" font-size="11" font-weight="600" text-anchor="end">{latest}</text></g>']
    for tick in range(int(maximum / step) + 1):
        value = tick * step
        y = bottom - value / maximum * (bottom-top)
        parts += [f'<path d="M{left} {y:.1f}H{right}" stroke="{grid}" stroke-width="1" stroke-dasharray="3 5"/>',
                  f'<text x="{left-12}" y="{y+4:.1f}" fill="{muted}" font-size="11" text-anchor="end">{value:,.0f}</text>']
    for i in range(len(dates)):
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
            commands = pchip_path([(x,y) for x,y,_,_ in segment])
            parts.append(f'<path d="{commands}" fill="none" stroke="{color}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>')
            for x, y, i, value in segment:
                unit = "clone" if value == 1 else "clones"
                parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.7" fill="{color}" stroke="{bg}" stroke-width="1"><title>{dates[i].isoformat()}: {value:,} {unit}</title></circle>')
        if segments:
            x, y, _, _ = segments[-1][-1]
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.8" fill="{color}" stroke="{bg}" stroke-width="1.5"/>')
        parts.append('</g>')
    if not known:
        parts.append(f'<text x="392" y="{(top+bottom)/2:.1f}" fill="{muted}" font-family="{font}" font-size="13" text-anchor="middle">Awaiting traffic data</text>')
    parts += ['</svg>']
    return "\n".join(parts) + "\n"
