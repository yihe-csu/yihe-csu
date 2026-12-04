"""Small accessible SVG metric cards, paired with native repository links."""
from html import escape
from analytics_style import FONT,colors,theme

def number(value):return "—" if value is None else f"{value:,}"

def render_metric_card(data,index,*,max_clones=1,dark=False,mobile=False):
    t=theme(dark);color=colors(dark)[index%7]
    width,height=(260,164) if mobile else (560,88)
    x1,x2,x3,x4=(16,146,16,146) if mobile else (20,196,340,452)
    top1,top2=(17,101) if mobile else (20,20)
    value1,value2=(44,128) if mobile else (46,46)
    bar_y=67 if mobile else 73
    bar_width=104 if mobile else 138
    value=data.get('clones')
    fraction=0 if value is None or max_clones<=0 else min(max(value/max_clones,0),1)
    title=(f"Clones {number(value)} / {number(data.get('cloners'))}; Views {number(data.get('views'))} / {number(data.get('visitors'))}; "
           f"Stars {number(data.get('stars'))}; Forks {number(data.get('forks'))}; Downloads {number(data.get('downloads'))}")
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">',
           f'<title id="title">{escape(title)}</title>',
           f'<rect x="0.5" y="0.5" width="{width-1}" height="{height-1}" rx="10" fill="{t["bg"]}" stroke="{t["border"]}"/>',
           f'<rect x="1" y="1" width="{128 if mobile else 178}" height="{80 if mobile else 86}" rx="9" fill="{color}" opacity="0.055"/>',
           f'<rect x="1" y="14" width="3" height="{height-28}" rx="1.5" fill="{color}"/>',
           f'<g font-family="{FONT}">']
    if mobile:
        parts += [f'<path d="M16 82H244" stroke="{t["grid"]}"/>']
    else:
        for x in [180,324,436]:parts.append(f'<path d="M{x} 20V66" stroke="{t["grid"]}"/>')
    label_size,secondary_size=(12,12) if mobile else (9.5,10.5)
    def label(x,y,text):parts.append(f'<text x="{x}" y="{y}" fill="{t["muted"]}" font-size="{label_size}" letter-spacing="0.5">{text}</text>')
    def large(x,y,text,accent=False):
        limit=104 if mobile else (138 if x==x1 else 94)
        size=min(26 if mobile else 24,max(11,limit/(max(len(text),1)*.62)))
        parts.append(f'<text x="{x}" y="{y}" fill="{color if accent else t["ink"]}" font-size="{size:.1f}" font-weight="650">{escape(text)}</text>')
    label(x1,top1,"CLONES");large(x1,value1,number(value),True)
    parts += [f'<text x="{x1}" y="{value1+15}" fill="{t["muted"]}" font-size="{secondary_size}">{number(data.get("cloners"))} cloners</text>',
              f'<rect id="clone-track" x="{x1}" y="{bar_y}" width="{bar_width}" height="4" rx="2" fill="{t["panel"]}"/>',
              f'<rect id="clone-bar" x="{x1}" y="{bar_y}" width="{bar_width*fraction:.3f}" height="4" rx="2" fill="{color}"/>']
    label(x2,top1,"VIEWS");large(x2,value1,number(data.get('views')))
    parts.append(f'<text x="{x2}" y="{value1+15}" fill="{t["muted"]}" font-size="{secondary_size}">{number(data.get("visitors"))} visitors</text>')
    label(x3,top2,"STARS / FORKS");large(x3,value2,f'{number(data.get("stars"))} / {number(data.get("forks"))}')
    label(x4,top2,"DOWNLOADS");large(x4,value2,number(data.get('downloads')))
    status=data.get('status')
    if status:
        x,y=(width-79,height-20)
        fill,ink=("#352b16","#f1c66b") if dark else ("#fff3d5","#8a5b00")
        parts += [f'<rect x="{x}" y="{y}" width="68" height="14" rx="7" fill="{fill}"/>',
                  f'<text x="{x+34}" y="{y+10}" text-anchor="middle" fill="{ink}" font-size="10">{escape(status)}</text>']
    parts += ['</g></svg>']
    return '\n'.join(parts)+'\n'
