"""Render the other five toolbar demos offline using the pilot's visual style."""

from math import cos, hypot, pi, sin
import sys

from PIL import ImageDraw

from render_extend import (
    BG, BLUE, GIF, S, TEAL, body, caption, cursor, mix, render, ring, smooth, xy,
)

STEEL = ((45, 64, 86), (135, 162, 187))
JADE = ((6, 93, 106), (36, 203, 176))
PICK = ((12, 76, 170), (48, 176, 255))
SILVER = "#c9e1f4"


def line(d, points, color, width=1):
    d.line(points, fill=color, width=round(width*S), joint="curve")


def outline(d, pts, color, width=1):
    line(d, pts+[pts[0]], color, width)


def arrow(d, start, end, color=TEAL):
    dx, dy = end[0]-start[0], end[1]-start[1]
    length = hypot(dx, dy)
    if length < 6:
        return
    x, y = end
    u, v = dx/length, dy/length
    pts = [xy(x-5*u+k*v, y-5*v-k*u) for k in (-4, 4)]
    line(d, [xy(*start), xy(*end)], color, 2)
    line(d, [pts[0], xy(*end), pts[1]], color, 2)


def pick(d, t, x, y):
    if t < 1.85:
        ease = 1-smooth(t/.7)
        cursor(d, x+52*ease, y+35*ease, (t-.7)/.44)


def sheet(d, position, palette, edge, grid=True):
    # Project a ruled patch. Each strip shares its vertices with the next.
    rows = [[position(i/64, v) for i in range(65)] for v in (0, 1)]
    a, b = rows
    for i in range(64):
        light = .54+.42*cos(pi*(i/64-.27))
        d.polygon([a[i], a[i+1], b[i+1], b[i]], fill=mix(*palette, light))
    if grid:
        for k in (.25, .5, .75):
            line(d, [position(k, 0), position(k, 1)], edge, .45)
            line(d, [position(i/64, k) for i in range(65)], edge, .45)
    outline(d, a+b[::-1], edge, 1.25)


def stitch(t):
    im = BG.copy()
    d = ImageDraw.Draw(im)
    step = int(t//2)
    # Two neighboring faces on the same gently twisted surface.
    def project(x, v):
        return xy(180+105*x-56*(v-.5),
                  92+70*(v-.5)+24*sin(3*x)+16*x*(v-.5))

    for side in (-1, 1):
        chosen = t > (.7 if side < 0 else 2.7)
        palette, edge = (PICK, BLUE) if chosen else (STEEL, SILVER)
        if step >= 2:
            palette, edge = (JADE, TEAL) if step == 3 else (STEEL, SILVER)
        sheet(d, lambda u, v: project(side*u, v), palette, edge, False)
    if step < 2:
        cursor(d, 128+104*smooth((t-2)/.7)+46*(1-smooth(t/.7)),
               68+48*smooth((t-2)/.7)+36*(1-smooth(t/.7)), (t%2-.7)/.44)
    else:
        if step == 2:
            for v in (0, 1):
                line(d, [project(i/64, v) for i in range(-64, 65)], "#ff5248", 2)
            for x in (-1, 1):
                line(d, [project(x, 0), project(x, 1)], "#ff5248", 2)
        progress = smooth((t-4)/1.65)
        line(d, [project(0, 0), project(0, progress)], "#082d40", 4)
        line(d, [project(0, 0), project(0, progress)], TEAL, 1.6)
        for i in range(1, 7):
            v = i/7
            if v < progress and t < 6.2:
                line(d, [project(-.045, v), project(.045, v)], "white", 1.6)
    return caption(im, t, ["Pick the first face", "Ctrl-select its neighbor",
                           "Preview · red edges are open", "Apply for an open shell"])


def inspector(t):
    im = BG.copy()
    d = ImageDraw.Draw(im)
    step = int(t//2)
    gap = 4 + 10 * smooth((t-4)/1.5)

    def project(x, v):
        return xy(180+106*x-42*(v-.5), 91+82*(v-.5)+23*sin(3*x))

    for side in (-1, 1):
        def position(u, v):
            return project(side*(gap/212+u), v)
        sheet(d, position, PICK if step == 0 else STEEL, SILVER, False)
        if step >= 1:
            line(d, [position(0, 0), position(0, 1)], "#ffb630", 2.2)
        if step in (1, 3):
            for v in (0, 1):
                line(d, [position(i/64, v) for i in range(65)], "#ff5248", 1.7)
            line(d, [position(1, 0), position(1, 1)], "#ff5248", 1.7)
    pick(d, t, 127, 74)
    return caption(im, t, ["Select neighboring surfaces", "Inspect · see free edges",
                           "Pick a near pair to isolate it", "Show all edges · close to exit"])


def solid(t):
    im = BG.copy()
    angle = .57+.16*sin(t*pi/4)
    section = (76, 48, 2)
    selected = .7 < t < 3.6
    level = smooth((t-3.8)/1.9)
    edge = BLUE if selected else SILVER
    lower, upper = [ring(*section, z, angle) for z in (0, 70)]
    d = ImageDraw.Draw(im)
    outline(d, lower, edge)
    for i in range(0, len(lower), 13):
        line(d, [lower[i],upper[i]], edge)
    if level:
        body(im, section, 0, 70*level, angle, JADE, "#23c9b4", TEAL)
    if level < 1:
        body(im, section, 70*level, 70, angle, PICK if selected else STEEL,
             "#2198f5" if selected else "#91a9be", edge, .38)
    d = ImageDraw.Draw(im)
    if level < 1:
        outline(d, upper, edge, 1.4)
    if 2 <= t < 4:
        for i in range(0, len(upper), 13):
            x, y = upper[i]
            r = round(S*(2.4+sin(5*t)))
            d.ellipse((x-r,y-r,x+r,y+r), fill=TEAL)
    pick(d,t,176,58)
    return caption(im, t, ["Select a shell in the tree", "Check that the shell is closed",
                           "Apply to create a solid", "One solid with positive volume"])


def native(t):
    im = BG.copy()
    d = ImageDraw.Draw(im)
    angle = .72+.045*sin(t*pi/4)

    def arc(u, v, radius):
        a = angle*(2*u-1)
        return xy(180+radius*sin(a)-52*(v-.5), 240-radius*cos(a)+46*(v-.5))

    selected = .7 < t < 3.8
    sheet(d, lambda u,v: arc(u,v,146), PICK if selected else STEEL,
          BLUE if selected else SILVER)
    amount = smooth((t-4)/1.6)
    if amount:
        sheet(d, lambda u,v: arc(u,v,146+55*amount), JADE, TEAL)
    if 2 <= t < 6.4:
        for u in (.16, .5, .84):
            a = angle*(2*u-1)
            length = 39*smooth((t-2)/.7)+5*sin(t*pi)
            x,y = arc(u,1,148)
            x,y = x/S,y/S
            arrow(d,(x,y),(x+length*sin(a),y-length*cos(a)), "white")
    pick(d,t,175,93)
    return caption(im,t,["Select a curved face", "Choose Outward and a distance",
                         "Apply Native Offset", "Original and offset surfaces"])


def normals(t):
    im = BG.copy()
    angle = .36+.12*sin(t*pi/4)
    outer = (94, 52, 21)
    inner = (75, 33, 10)
    start = smooth((t-2)/1.3)
    fill = smooth((t-4)/1.6)
    opacity = 1-.78*start-.22*smooth((t-5.6)/.8)
    selected = .7 < t < 3.5
    if fill:
        body(im,inner,17,17+44*fill,angle,JADE,"#23c9b4",TEAL)
    if opacity:
        body(im,outer,0,61,angle,STEEL,"#2198f5" if selected else "#91a9be",
             BLUE if selected else SILVER,opacity)
    d = ImageDraw.Draw(im)
    if start and t < 5.65:
        section = tuple(a+(b-a)*start for a,b in zip(outer,inner))
        for z in (17*start,61):
            outline(d,ring(*section,z,angle),TEAL,1.6)
        if t < 4:
            for sign in (-1,1):
                arrow(d,(180+sign*125,93),(180+sign*(125-36*start),93))
            arrow(d,(180,165),(180,165-26*start))
    if t >= 6:
        # Show the original outer boundary on the plane that was preserved.
        outline(d,ring(*outer,61,angle),BLUE,1.2)
    pick(d,t,182,62)
    return caption(im,t,["Pick a plane to preserve", "Set the inward distance",
                         "Rebuild the inner solid", "The selected plane stays fixed"])


def caps(t):
    im = BG.copy()
    d = ImageDraw.Draw(im)
    selected = .7 < t < 2.25
    palette = PICK if selected else (STEEL if t < 2.25 else JADE)
    edge = BLUE if selected else (SILVER if t < 2.25 else TEAL)
    shift = 14*smooth((t-2)/1.6)
    separation = 21*(1-smooth((t-4.35)/1.3))
    slope = .22+.045*sin(t*pi/4)

    def rim(y, r):
        return [xy(180+r*cos(i*pi/48),y+r*slope*sin(i*pi/48)) for i in range(96)]

    # A smooth waist with two circular rims, each formed by a single edge.
    r = 77-shift
    for y in (47,133):
        if shift and t < 4:
            outline(d,rim(y,77),"#59748b")
    if t >= 4:
        bottom = rim(133+separation,r)
        d.polygon(bottom,fill="#279d98")
        outline(d,bottom,TEAL,1.5)
    else:
        outline(d,rim(133,r),edge)
    for i in range(64):
        u, v = i/64,(i+1)/64
        a,b = [rim(47+86*k,r-20*sin(pi*k)) for k in (u,v)]
        for j in range(48):
            light = .09+.9*(cos((j-31)*pi/48)**2)
            d.polygon([a[j],a[j+1],b[j+1],b[j]],fill=mix(*palette,light))
        for j in (0,48):
            line(d,[a[j],b[j]],edge)
    line(d,rim(133,r)[:49],edge,1.3)
    opening = rim(47,r)
    d.polygon(opening,fill="#0c2437")
    outline(d,opening,edge,1.3)
    if t >= 4:
        lid = rim(47-separation,r)
        d.polygon(lid,fill="#23c9b4")
        outline(d,lid,TEAL,1.5)
    if 2 <= t < 4:
        for sign in (-1,1):
            arrow(d,(180+sign*100,92),(180+sign*63,92))
    pick(d,t,166,93)
    return caption(im,t,["Pick one side with two rims", "Set the inward offset",
                         "Rebuild both end caps", "Inspect the capped solid"])


if __name__ == "__main__":
    demos = {"stitch": stitch, "solid": solid, "offset": native, "normals": normals,
             "caps": caps, "inspector": inspector}
    for name in sys.argv[1:] or demos:
        render(GIF.with_name(name+".gif"), demos[name])
        print(name, flush=True)
