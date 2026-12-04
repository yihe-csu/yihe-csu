"""Render a compact native README block and accessible static SVG trends."""
from __future__ import annotations

import datetime as dt
import math
from html import escape

from update_activity import OWNER
from project_catalog import DISPLAY_LIMIT, projects
from analytics_style import colors as palette_colors, theme
from smooth_curve import pchip_path

def trend_dates(history, now):
    records = history.get('repositories', {})
    dates = [dt.date.fromisoformat(date) for name, _ in selected_projects(history)
             for date, row in records.get(name, {}).get('daily', {}).items() if row.get('clones') is not None]
    if not dates:
        return [now.date()]
    first, last = min(dates), max(dates)
    return [first + dt.timedelta(days=i) for i in range((last-first).days+1)]


def selected_projects(history):
    repos = history.get("repositories", {})
    return sorted(projects(history), key=lambda item: (
        get_metric(repos.get(item[0], {}), "clones") is None,
        -(get_metric(repos.get(item[0], {}), "clones") or 0), item[0].casefold()))[:DISPLAY_LIMIT]


def repository_series(history, now):
    repos = history.get("repositories", {})
    dates = [date.isoformat() for date in trend_dates(history, now)]
    result = {}
    for name, _ in selected_projects(history):
        result[name] = []
        total = 0
        for date in dates:
            row = repos.get(name, {}).get("daily", {}).get(date, {})
            value = row.get('clones')
            if value is None:
                result[name].append(None)
            else:
                # Same recorded observations as the cumulative table, including provisional days.
                total += value
                result[name].append(total)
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
              '  <img src="./assets/analytics/traffic-light.svg" alt="Recorded cumulative clones across saved history for the top repositories; legend values match the cumulative table; gaps mark unobserved dates" width="760">',
              "</picture>"]
    return "\n".join(lines)


def _legend_width(text):
    """Conservative ASCII glyph bounds at 11px; actual suffix layout uses SVG tspan."""
    return sum(11 if c in 'MW@%&…' else 9.5 if c in 'mw' else 3.5 if c in " ilI.,:;|!'`·"
               else 4.5 if c in 'rtf-()[]' else 8.5 if c.isupper() else 6.5 if c.isdigit() else 7 for c in text)


def _legend_label(name, suffix, width=148):
    if _legend_width(name)+4+_legend_width(suffix) <= width:
        return name
    label = name
    while label and _legend_width(label+'…')+4+_legend_width(suffix) > width:
        label = label[:-1]
    return label+'…'


def render_chart(history, now, *, dark=False):
    """Draw recorded cumulative counts across saved history, leaving unobserved dates blank."""
    t=theme(dark)
    bg,ink,muted,grid=(t[k] for k in ("bg","ink","muted","grid"))
    colors=palette_colors(dark)
    series = repository_series(history, now)
    known = [value for values in series.values() for value in values if value is not None]
    dates = trend_dates(history, now)
    raw_step = max(max(known, default=0) / 5, 1)
    scale = 10 ** math.floor(math.log10(raw_step))
    step = math.ceil(next(factor * scale for factor in (1, 2, 2.5, 5, 10) if factor * scale >= raw_step))
    maximum = max(step, math.ceil(max(known, default=0) / step) * step)
    extra_legend_height = max(math.ceil(len(series)/4)-1, 0) * 20
    left, right, top, bottom = 48, 740, 86+extra_legend_height, 320
    height = 350
    font = '-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif'
    date_range = (f'{dates[0]:%d %b %Y} – {dates[-1]:%d %b %Y}' if dates[0].year != dates[-1].year
                  else f'{dates[0]:%d %b} – {dates[-1]:%d %b %Y}')
    subtitle = f'{date_range} · UTC' if known else 'Awaiting recorded history'
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" viewBox="0 0 760 {height}" role="img" aria-labelledby="title desc">',
             '<title id="title">Cumulative clones · top repositories</title>',
             '<desc id="desc">Recorded cumulative clone counts across the saved history of the top repositories. Each point sums the latest recorded daily counts through its date, including provisional observations. Unobserved dates remain gaps; later points resume the sum of known observations. Legend totals match the cumulative table, not daily increments.</desc>',
              f'<rect x="0.5" y="0.5" width="759" height="{height-1}" rx="6" fill="{bg}" stroke="{grid}"/>',
              f'<g font-family="{font}">',
              f'<text x="20" y="25" fill="{ink}" font-size="16" font-weight="650">Cumulative clones</text>',
              f'<text x="20" y="44" fill="{muted}" font-size="11">{subtitle}</text>']
    for i, name in enumerate(series):
        x, y = 20 + (i % 4) * 180, 64 + (i // 4) * 20
        latest = number(get_metric(history.get('repositories', {}).get(name, {}), 'clones'))
        suffix = '· '+latest
        label = _legend_label(name, suffix)
        parts += [f'<g><title>{escape(name)}</title>',
                  f'<desc>Recorded cumulative total: {latest} clones</desc>',
                  f'<defs><clipPath id="legend-{i}"><rect x="{x+22}" y="{y-12}" width="148" height="18"/></clipPath></defs>',
                  f'<path d="M{x} {y}h14" stroke="{colors[i % len(colors)]}" stroke-width="2.4" stroke-linecap="round"/>',
                  f'<text x="{x+22}" y="{y+4}" fill="{ink}" font-size="11" clip-path="url(#legend-{i})">{escape(label)}<tspan dx="4" fill="{muted}" font-weight="600">{suffix}</tspan></text></g>']
    for tick in range(int(maximum / step) + 1):
        value = tick * step
        y = bottom - value / maximum * (bottom-top)
        parts += [f'<path d="M{left} {y:.1f}H{right}" stroke="{grid}" stroke-width="1" stroke-dasharray="3 5"/>',
                  f'<text x="{left-12}" y="{y+4:.1f}" fill="{muted}" font-size="11" text-anchor="end">{value:,.0f}</text>']
    for i in sorted({round(n*(len(dates)-1)/5) for n in range(6)}):
        x = left + i / max(len(dates)-1, 1) * (right-left)
        label = dates[i].strftime('%b %Y' if (dates[-1]-dates[0]).days>=365 else '%b %d')
        parts.append(f'<text x="{x:.1f}" y="{bottom+22}" fill="{muted}" font-size="11" text-anchor="middle">{label}</text>')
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
