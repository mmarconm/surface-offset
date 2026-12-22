"""Build the offline tooltip GIF with Pillow. Not imported by the workbench."""

from math import cos, sin, pi
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
GIF = ROOT / "surface_offset/resources/help/extend.gif"
W, H, S = 360, 230, 3
TEAL = "#44ebcf"
BLUE = "#76caff"
STEPS = ["Pick the inner face", "Pick the outer face",
         "Extend past the outer face", "Open with Part → Cut"]


def font(size, bold=True):
    for name in (("segoeuib.ttf", "DejaVuSans-Bold.ttf") if bold
                 else ("segoeui.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size * S)
        except OSError:
            continue
    raise RuntimeError("Install Segoe UI or DejaVu Sans to render the demo.")


TITLE, NUMBER = font(15), font(12)


def xy(x, y):
    return round(x*S), round(y*S)


def smooth(t):
    t = max(0, min(t, 1))
    return t*t*(3-2*t)


def background():
    im = Image.new("RGB", (W*S, H*S), "#101925")
    d = ImageDraw.Draw(im)
    for y in range(10, 178, 16):
        for x in range(12, W, 16):
            d.ellipse([xy(x-0.7, y-0.7), xy(x+0.7, y+0.7)], fill="#2b3c50")
    shadow = Image.new("L", im.size)
    ImageDraw.Draw(shadow).ellipse([xy(71, 135), xy(293, 166)], fill=190)
    im.paste("#020911", (0, 0, *im.size), shadow.filter(ImageFilter.GaussianBlur(10*S)))
    return im


BG = background()


def ring(a, b, r, z, angle):
    # Project a rounded rectangular section at height z, looking down at the opening.
    points = []
    for j, (x, y) in enumerate(((a-r, b-r), (-a+r, b-r), (-a+r, -b+r), (a-r, -b+r))):
        for i in range(13):
            theta = (j + i/12)*pi/2
            u, v = x+r*cos(theta), y+r*sin(theta)
            points.append(xy(180+u*cos(angle)-v*sin(angle),
                             126-z+0.44*(u*sin(angle)+v*cos(angle))))
    return points


def mix(start, end, t):
    return tuple(round(a+(b-a)*t) for a, b in zip(start, end))


def body(im, section, base, top, angle, palette, color, edge, opacity=1):
    lower, upper = [ring(*section, z, angle) for z in (base, top)]
    layer = im.copy()
    draw = ImageDraw.Draw(layer)
    for i, p in enumerate(upper):
        prev = upper[i-1]
        if p[0] >= prev[0]:
            continue
        dx, dy = p[0]-prev[0], (p[1]-prev[1])/0.44
        light = min(1, max(0, 0.42 - 0.54*dy/(dx*dx+dy*dy)**0.5))
        draw.polygon([prev, p, lower[i], lower[i-1]], fill=mix(*palette, light))
        draw.line([lower[i-1], lower[i]], fill=edge, width=S)
    draw.polygon(upper, fill=color)
    draw.line(upper+[upper[0]], fill=edge, width=S, joint="curve")
    im.paste(Image.blend(im, layer, opacity))
    return upper


def cursor(d, x, y, pulse):
    if 0 < pulse < 1:
        r = 3 + pulse*13
        d.ellipse([xy(x-r,y-r),xy(x+r,y+r)], outline="white", width=S)
    arrow = [xy(x+i,y+j) for i,j in [(0,0),(2,19),(7,14),(11,22),(15,20),
                                      (11,13),(18,12),(0,0)]]
    d.polygon(arrow, fill="white")
    d.line(arrow, fill="#102035", width=round(1.3*S), joint="curve")


def frame(t):
    im = BG.copy()
    step = int(t//2)
    angle = .41 + .095*sin(t*pi/4)
    steel = ((45, 64, 86), (135, 162, 187))
    jade = ((6, 93, 106), (36, 203, 176))
    shell, core = (98, 55, 21), (78, 36, 13)
    grow = smooth((t-4.2)/1.1)
    outer = smooth((t-1.98)/.45)
    reveal = smooth((t-3.6)/.48)
    opening = smooth((t-6)/.44)
    top = 36+44*grow
    if opening < 1:
        body(im, core, 13, top, angle, jade,
             "#2198f5" if .70<t<2 else "#23c9b4", BLUE if t<2 else TEAL, 1-opening)
    if outer:
        body(im, shell, 0, 56, angle, steel,
             "#2198f5" if 2.73<t<3.67 else "#91a9be", "#c9e1f4",
             outer*(1-.735*reveal+.735*opening))
    d = ImageDraw.Draw(im)
    if step == 2:
        # A vertical dimension between the starting face and the cutter end.
        x, y = 309, 107
        h = max(9, 44*grow)
        for yy in (y, y-h):
            d.line([xy(x-6,yy), xy(x+6,yy)], fill=TEAL, width=S)
        d.line([xy(x,y),xy(x,y-h)],fill=TEAL,width=2*S)
        d.line([xy(x-4,y-h+5),xy(x,y-h),xy(x+4,y-h+5)],fill=TEAL,width=2*S)
    if opening:
        # Clip the cavity walls and recessed floor to the rim.
        rim = ring(*core,56,angle)
        mask = Image.new("L", im.size)
        ImageDraw.Draw(mask).polygon(rim, fill=round(255*opening))
        cavity = Image.new("RGB",im.size,"#344d66")
        c = ImageDraw.Draw(cavity)
        floor = ring(*core,13,angle)
        for i, p in enumerate(rim):
            prev = rim[i-1]
            if p[0] > prev[0]:
                c.polygon([prev,p,floor[i],floor[i-1]],
                          fill="#15283b" if prev[1]<p[1] else "#233c54")
        c.polygon(floor, fill="#4c667e")
        c.line(floor+[floor[0]],fill="#112436",width=S)
        im.paste(cavity,mask=mask)
        d.line(rim+[rim[0]],fill=TEAL,width=round(1.6*S),joint="curve")
    if t<3.65:
        x = 180+60*(1-smooth(t/.7))-24*smooth((t-2)/.73)
        y = 86+40*(1-smooth(t/.7))-20*smooth((t-2)/.73)
        cursor(d,x,y,(t%2-.7)/.44)
    return caption(im, t, STEPS)


def caption(im, t, steps):
    step = int(t // 2)
    d = ImageDraw.Draw(im)
    d.rectangle([xy(0,181),xy(W,H)],fill="#182536")
    for i in range(4):
        x = 14+84*i
        d.rounded_rectangle([xy(x,180),xy(x+80,183)],radius=S,
                            fill=TEAL if i==step else "#3b4c60")
    d.text(xy(15,205),f"0{step+1}",font=NUMBER,fill=TEAL,anchor="lm")
    d.text(xy(47,205),steps[step],font=TITLE,fill="#f1f6ff",anchor="lm")
    return im.resize((W,H),Image.Resampling.LANCZOS)


def render(path, draw):
    path.parent.mkdir(exist_ok=True, parents=True)
    frames = [draw(i/12.5) for i in range(100)]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=80, loop=0,
                   disposal=1, optimize=True)


if __name__ == "__main__":
    render(GIF, frame)
