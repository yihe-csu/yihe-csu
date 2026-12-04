"""Render a compact native README block and accessible static SVG trends."""
from __future__ import annotations

import datetime as dt
import math
from html import escape

from update_activity import OWNER
from project_catalog import DISPLAY_LIMIT, projects
from analytics_style import colors as palette_colors, theme
from render_metric_cards import render_metric_card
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


def card_values(record,now):
    data={metric:get_metric(record,metric) for metric in ("clones","views","stars","forks","downloads")}
    data.update(cloners=record.get("windows",{}).get("clones",{}).get("uniques"),
                visitors=record.get("windows",{}).get("views",{}).get("uniques"))
    data['stale_metrics']=[m for m in ("clones","views","stars","forks","downloads") if data[m] is not None and stale(record,m,now)]
    known=[data[m] is not None for m in ("clones","views","stars","forks","downloads")]
    data['status']=("unavailable" if not any(known) else "stale" if data['stale_metrics'] else "partial" if not all(known) else None)
    return data

def card_alt(data):
    def pair(metric,unique):return number(data[metric])+" / "+number(data[unique])+(" †" if metric in data['stale_metrics'] else "")
    return (f"Clones {pair('clones','cloners')}; Views {pair('views','visitors')}; Stars {number(data['stars'])}; "
            f"Forks {number(data['forks'])}; Downloads {number(data['downloads'])}"+(f"; {data['status']}" if data['status'] else ""))

def render_card_assets(history,now):
    selected=selected_projects(history);records=history.get('repositories',{})
    maximum=max((get_metric(records[name],'clones') or 0 for name,_ in selected),default=0)
    assets={}
    for index in range(DISPLAY_LIMIT):
        data=card_values(records[selected[index][0]] if index<len(selected) else {},now)
        for dark in (False,True):
            for mobile in (False,True):
                variant=('mobile-' if mobile else '')+('dark' if dark else 'light')
                assets[f'assets/analytics/card-{index+1}-{variant}.svg']=render_metric_card(data,index,max_clones=maximum,dark=dark,mobile=mobile)
    return assets

def render_block(history, now):
    repos=history.get('repositories',{})
    lines=['| Repository | Metrics |','| --- | --- |']
    for index,(name,_) in enumerate(selected_projects(history)):
        prefix=f'./assets/analytics/card-{index+1}'
        alt=escape(card_alt(card_values(repos[name],now)),quote=True)
        picture=(f'<picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="{prefix}-mobile-dark.svg">'
                 f'<source media="(max-width: 600px)" srcset="{prefix}-mobile-light.svg">'
                 f'<source media="(prefers-color-scheme: dark)" srcset="{prefix}-dark.svg">'
                 f'<img src="{prefix}-light.svg" width="100%" alt="{alt}"></picture>')
        lines.append(f'| [{name}](https://github.com/{OWNER}/{name}) | {picture} |')
    lines += ["", "<picture>",
              '  <source media="(prefers-color-scheme: dark)" srcset="./assets/analytics/traffic-dark.svg">',
              '  <img src="./assets/analytics/traffic-light.svg" alt="Daily clones for the top-ranked repositories by latest reported clone counts; gaps indicate missing data" width="760">',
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
