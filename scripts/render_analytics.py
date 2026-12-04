"""Render a compact native README block and accessible static SVG trends."""
from __future__ import annotations

import datetime as dt
import math
from html import escape

from update_activity import OWNER
from project_catalog import DISPLAY_LIMIT, projects
from analytics_style import colors as palette_colors, theme
from smooth_curve import pchip_path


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
              '  <img src="./assets/analytics/traffic-light.svg" alt="Daily clones for the top repositories by recorded cumulative clones; gaps indicate missing data" width="760">',
              "</picture>"]
    return "\n".join(lines)


def render_chart(history, now, *, dark=False):
    """Draw observed daily counts, preserving gaps and genuine zero values."""
    t=theme(dark)
    bg,ink,muted,grid,border=(t[k] for k in ("bg","ink","muted","grid","border"))
    colors=palette_colors(dark)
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
    height = 320+extra_legend_height
    font = '-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif'
    date_range = f'{dates[0]:%d %b} – {dates[-1]:%d %b %Y}'
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" viewBox="0 0 760 {height}" role="img" aria-labelledby="title desc">',
             '<title id="title">Repository clones · top repositories</title>',
             '<desc id="desc">Individual daily clone counts for the current highest-ranked repositories over up to 28 complete UTC days. Each curve is one repository. Leading unknown dates are omitted. Missing days remain gaps, not zero. Current UTC day excluded.</desc>',
              f'<rect x="0.5" y="0.5" width="759" height="{height-1}" rx="14" fill="{bg}" stroke="{border}"/>',
              f'<g font-family="{font}">',
              f'<text x="30" y="34" fill="{ink}" font-size="20" font-weight="650" letter-spacing="-0.4">Repository clones</text>',
              f'<text x="30" y="56" fill="{muted}" font-size="12">{date_range} · UTC</text>']
    for i, name in enumerate(series):
        x, y = 30 + (i % 4) * 180, 84 + (i // 4) * 24
        label = name if len(name) <= 21 else name[:18] + "…"
        parts += [f'<g><title>{escape(name)}</title>',
                  f'<defs><clipPath id="legend-{i}"><rect x="{x+30}" y="{y-13}" width="140" height="20"/></clipPath></defs>',
                  f'<path d="M{x} {y}h22" stroke="{colors[i % len(colors)]}" stroke-width="3" stroke-linecap="round"/>',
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
            commands = pchip_path([(x,y) for x,y,_,_ in segment])
            parts.append(f'<path d="{commands}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
            for x, y, i, value in segment:
                unit = "clone" if value == 1 else "clones"
                parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.7" fill="{color}"><title>{dates[i].isoformat()}: {value:,} {unit}</title></circle>')
        if segments:
            x, y, _, _ = segments[-1][-1]
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{color}" stroke="{bg}" stroke-width="2"/>')
        parts.append('</g>')
    if not known:
        parts.append(f'<text x="392" y="{(top+bottom)/2:.1f}" fill="{muted}" font-family="{font}" font-size="13" text-anchor="middle">Awaiting traffic data</text>')
    parts += ['</svg>']
    return "\n".join(parts) + "\n"
