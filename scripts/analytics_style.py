"""Frozen paired maximin palette; generated offline, no runtime color dependencies."""
LIGHT_COLORS=("#0060b5","#009f00","#aa004a","#00958a","#75400b","#753575","#6a8a40")
DARK_COLORS=("#1c94ff","#06ff06","#ff1179","#00fbe9","#d27313","#b55bb5","#9dbe72")
FONT="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"

def colors(dark=False):return DARK_COLORS if dark else LIGHT_COLORS

def theme(dark=False):
    keys=("bg","ink","muted","grid","border","panel")
    values=(("#0d1117","#e6edf3","#9198a1","#212b37","#30363d","#161f2a") if dark
            else ("#ffffff","#1f2937","#64748b","#e8edf4","#d8e0eb","#f4f7fb"))
    return dict(zip(keys,values))
