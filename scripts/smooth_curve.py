"""Shape-preserving PCHIP slopes and cubic Bezier SVG paths (stdlib only).

Fritsch-Butland weighted harmonic slopes and one-sided endpoint limiting,
as documented by scipy.interpolate.PchipInterpolator. No observations added.
"""
import math

def pchip_slopes(points):
    if any(len(p)!=2 or not all(math.isfinite(v) for v in p) for p in points):
        raise ValueError("Curve coordinates must be finite pairs")
    n=len(points)
    if n<2:return [0.0]*n
    h=[points[i+1][0]-points[i][0] for i in range(n-1)]
    if any(v<=0 for v in h):raise ValueError("Curve x coordinates must strictly increase")
    d=[(points[i+1][1]-points[i][1])/h[i] for i in range(n-1)]
    if n==2:return [d[0],d[0]]
    m=[0.0]*n
    for i in range(1,n-1):
        if d[i-1]==0 or d[i]==0 or (d[i-1]>0)!=(d[i]>0):continue
        w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]
        m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    def endpoint(h0,h1,d0,d1):
        value=((2*h0+h1)*d0-h0*d1)/(h0+h1)
        if d0==0 or (value>0)!=(d0>0):return 0.0
        if (d0>0)!=(d1>0) and abs(value)>3*abs(d0):return 3*d0
        return value
    m[0]=endpoint(h[0],h[1],d[0],d[1])
    m[-1]=endpoint(h[-1],h[-2],d[-1],d[-2])
    return m

def pchip_path(points):
    slopes=pchip_slopes(points)
    if not points:return ""
    path=[f"M{points[0][0]:.3f},{points[0][1]:.3f}"]
    for i,((x0,y0),(x1,y1)) in enumerate(zip(points,points[1:])):
        h=(x1-x0)/3
        path.append(f"C{x0+h:.3f},{y0+h*slopes[i]:.3f} {x1-h:.3f},{y1-h*slopes[i+1]:.3f} {x1:.3f},{y1:.3f}")
    return " ".join(path)
