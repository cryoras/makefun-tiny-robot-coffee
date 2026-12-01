"""Coffee, held with both hands. Deterministic, dependency-free illustration."""

import math
import argparse
from pathlib import Path
import zlib
import struct


SCALE = 2
INK = '#653e30'
CREAM = '#fff2d7'


def rgb(color):
    return bytes.fromhex(color[1:])


class Raster:
    """RGB scanline rasterizer; large filled areas use bytearray slices."""

    def __init__(self, width, height, background):
        self.width = width
        self.height = height
        self.pixels = bytearray(rgb(background) * (width * height))

    def span(self, y, left, right, color):
        left = max(0, math.ceil(left))
        right = min(self.width - 1, math.floor(right))
        if 0 <= y < self.height and left <= right:
            offset = (y * self.width + left) * 3
            self.pixels[offset:offset + (right-left+1)*3] = color * (right-left+1)

    def oval(self, coords, color):
        x0, y0, x1, y1 = coords
        # Inclusive pixel bounds mirror the existing drawing coordinates.
        rx, ry = (x1-x0+1)/2, (y1-y0+1)/2
        if rx <= 0 or ry <= 0:
            return
        cx, cy = (x0+x1)/2, (y0+y1)/2
        for y in range(max(0, math.ceil(y0)), min(self.height-1, math.floor(y1))+1):
            dx = rx * math.sqrt(max(0, 1-((y-cy)/ry)**2))
            self.span(y, cx-dx, cx+dx, color)

    def ellipse(self, coords, fill, outline=None, width=1):
        self.oval(coords, rgb(outline or fill))
        if outline and fill:
            x0, y0, x1, y1 = coords
            self.oval((x0+width, y0+width, x1-width, y1-width), rgb(fill))

    def round_fill(self, coords, radius, color):
        x0, y0, x1, y1 = coords
        if x1 < x0 or y1 < y0:
            return
        r = max(0, min(radius, (x1-x0+1)/2, (y1-y0+1)/2))
        for y in range(max(0, math.ceil(y0)), min(self.height-1, math.floor(y1))+1):
            distance = max(y0+r-.5-y, y-(y1-r+.5), 0)
            inset = r-math.sqrt(max(0, r*r-distance*distance)) if r else 0
            self.span(y, x0+inset, x1-inset, color)

    def rounded_rectangle(self, coords, radius, fill, outline=None, width=1):
        self.round_fill(coords, radius, rgb(outline or fill))
        if outline and fill:
            x0, y0, x1, y1 = coords
            self.round_fill((x0+width, y0+width, x1-width, y1-width),
                            max(0, radius-width), rgb(fill))

    def polygon(self, points, fill):
        color = rgb(fill)
        edges = list(zip(points, points[1:] + points[:1]))
        for y in range(max(0, math.ceil(min(p[1] for p in points))),
                       min(self.height, math.ceil(max(p[1] for p in points)))):
            hits = []
            for (x0,y0), (x1,y1) in edges:
                if min(y0,y1) <= y+.5 < max(y0,y1):
                    hits.append(x0 + (y+.5-y0)*(x1-x0)/(y1-y0))
            hits.sort()
            for i in range(0, len(hits)-1, 2):
                self.span(y, hits[i], hits[i+1], color)

    def line(self, points, fill, width, joint='curve'):
        color = rgb(fill)
        radius = width/2
        for (x0,y0), (x1,y1) in zip(points, points[1:]):
            length = math.hypot(x1-x0, y1-y0)
            if length:
                dx, dy = -(y1-y0)*radius/length, (x1-x0)*radius/length
                self.polygon([(x0+dx,y0+dy),(x1+dx,y1+dy),
                              (x1-dx,y1-dy),(x0-dx,y0-dy)], fill)
        for x,y in points:
            self.oval((x-radius,y-radius,x+radius,y+radius), color)

    def save_png(self, path):
        """2x2 box average, then RGB PNG with filter zero on every row."""
        width, height = self.width//2, self.height//2
        source = self.pixels
        stride = self.width*3
        rows = bytearray(height*(width*3+1))
        for y in range(height):
            start = y*2*stride
            target = y*(width*3+1)+1
            # Read both source scanlines once. Unroll the three channels to
            # avoid a Python inner loop for every output pixel. Empty filter
            # bytes remain zero in the preallocated destination buffer.
            upper = source[start:start+stride]
            lower = source[start+stride:start+2*stride]
            for x in range(width):
                a = x*6
                b = target+x*3
                rows[b] = (upper[a]+upper[a+3]+lower[a]+lower[a+3]+2)//4
                rows[b+1] = (upper[a+1]+upper[a+4]+lower[a+1]+lower[a+4]+2)//4
                rows[b+2] = (upper[a+2]+upper[a+5]+lower[a+2]+lower[a+5]+2)//4

        def chunk(kind, data):
            return (struct.pack('>I', len(data)) + kind + data
                    + struct.pack('>I', zlib.crc32(kind+data) & 0xffffffff))

        header = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
        path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
                         + chunk(b'IDAT', zlib.compress(rows, 9))
                         + chunk(b'IEND', b''))


draw = Raster(2048, 2048, '#f8e6d3')


def box(coords):
    return tuple(round(v * SCALE) for v in coords)


def ellipse(coords, fill, outline=None, width=1):
    draw.ellipse(box(coords), fill, outline, round(width * SCALE))


def rounded(coords, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box(coords), radius * SCALE, fill, outline,
                           round(width * SCALE))


def line(points, fill, width):
    points = [(round(x * SCALE), round(y * SCALE)) for x, y in points]
    draw.line(points, fill, round(width * SCALE), joint='curve')
    r = width * SCALE / 2
    for x, y in (points[0], points[-1]):
        draw.ellipse((int(x-r), int(y-r), int(x+r), int(y+r)), fill)


def curve(points, fill, width):
    """Sample a cubic Bezier into a clean round-ended raster line."""
    a, b, c, d = points
    samples = []
    for i in range(81):
        t = i / 80
        u = 1 - t
        samples.append((u**3*a[0]+3*u*u*t*b[0]+3*u*t*t*c[0]+t**3*d[0],
                        u**3*a[1]+3*u*u*t*b[1]+3*u*t*t*c[1]+t**3*d[1]))
    line(samples, fill, width)


def shape(segments, fill, outline=None, width=1):
    """Closed silhouette made from connected cubic Bezier segments."""
    points = []
    for a, b, c, d in segments:
        for i in range(41):
            t = i / 40
            u = 1-t
            points.append((u**3*a[0]+3*u*u*t*b[0]+3*u*t*t*c[0]+t**3*d[0],
                           u**3*a[1]+3*u*u*t*b[1]+3*u*t*t*c[1]+t**3*d[1]))
    draw.polygon([(round(x*SCALE), round(y*SCALE)) for x, y in points], fill)
    if outline:
        line(points + [points[0]], outline, width)


def heart(cx, cy, size, fill, outline=None, width=1):
    def p(x, y):
        return (cx+x*size, cy+y*size)
    shape([(p(0,.8),p(-1.5,-.15),p(-.8,-1.1),p(0,-.45)),
           (p(0,-.45),p(.8,-1.1),p(1.5,-.15),p(0,.8))],
          fill, outline, width)


def bean(cx, cy, size, angle):
    def p(x, y):
        return (cx+size*(x*math.cos(angle)-y*math.sin(angle)),
                cy+size*(x*math.sin(angle)+y*math.cos(angle)))
    shape([(p(0,-1),p(1,-1),p(1,1),p(0,1)),
           (p(0,1),p(-1,1),p(-1,-1),p(0,-1))], '#c59470')
    curve([p(.12,-.7),p(-.55,-.2),p(.55,.2),p(-.12,.7)], '#f8e6d3', 3)


def render(output_directory='/output'):
    # Quiet, flat peach backdrop, with a soft oval pool of morning light.
    ellipse((113,107,913,927), '#faecd8')
    for x,y,r in [(167,314,14),(831,280,21),(875,581,9),(166,672,20),
                  (753,156,10),(247,183,9),(806,801,14)]:
        ellipse((x-r,y-r,x+r,y+r), '#fff4e4')
    bean(211,510,16,-.5)
    bean(873,362,14,.5)
    bean(228,810,12,.7)
    ellipse((261,861,778,921), '#ead1b5')
    ellipse((306,872,734,905), '#dfbc9c')

    # Feet, round belly and short mechanical shoulder sockets.
    rounded((344,788,465,889),42,'#cc9561',INK,8)
    rounded((546,788,667,889),42,'#cc9561',INK,8)
    rounded((352,811,457,878),32,'#edbd7d')
    rounded((554,811,659,878),32,'#edbd7d')
    line([(369,864),(437,864)], '#fff0c8',5)
    line([(570,864),(639,864)], '#fff0c8',5)
    rounded((322,496,701,839),135,'#d5a16b',INK,9)
    rounded((336,502,685,808),120,'#f0c58a')
    ellipse((345,511,650,778),'#f6d49d')
    rounded((470,514,551,588),20,'#ba7b52',INK,6)
    ellipse((289,571,379,664),'#c48a59',INK,8)
    ellipse((649,571,739,664),'#c48a59',INK,8)

    # Bean-heart antenna, and the cream enamel head.
    curve([(502,278),(500,251),(519,232),(509,207)],INK,14)
    heart(507,190,28,'#c76d52',INK,6)
    curve([(491,180),(490,173),(497,171),(500,175)],'#f6ba91',4)
    rounded((232,348,293,453),25,'#ce945d',INK,8)
    rounded((731,348,792,453),25,'#ce945d',INK,8)
    rounded((249,355,273,433),11,'#f5ce92')
    rounded((752,355,776,433),11,'#f5ce92')
    rounded((265,265,759,562),105,'#d9ac7b',INK,10)
    rounded((275,271,749,545),98,CREAM)
    curve([(305,324),(322,289),(370,286),(410,286)],'#ffffff',8)
    rounded((300,312,724,522),77,'#b5845d',INK,7)
    rounded((310,320,714,513),70,'#523a31')
    curve([(336,357),(355,332),(395,331),(421,332)],'#725246',5)

    # Bright round eyes look toward the precious coffee below.
    for x,y in [(369,365),(566,357)]:
        ellipse((x,y,x+91,y+104),'#fff0c8')
        ellipse((x+24,y+34,x+75,y+96),'#bd784a')
        ellipse((x+29,y+37,x+70,y+88),'#52372c')
        ellipse((x+34,y+39,x+53,y+60),'#fffaf0')
        ellipse((x+57,y+70,x+64,y+77),'#ffdf9d')
    ellipse((333,451,388,479),'#ce7e6b')
    ellipse((645,443,699,471),'#ce7e6b')
    # Short blush glints and raised brows make the gaze feel softly delighted.
    line([(346,457),(349,465)],'#f3b19a',3)
    line([(359,455),(362,463)],'#f3b19a',3)
    line([(662,449),(665,457)],'#f3b19a',3)
    line([(675,447),(678,455)],'#f3b19a',3)
    curve([(381,350),(397,341),(416,343),(428,348)],'#cfa17a',5)
    curve([(588,340),(605,332),(623,335),(636,341)],'#cfa17a',5)
    curve([(480,464),(493,482),(522,483),(538,459)],'#f7c297',7)

    # A little scarf peeks out above the mug.
    rounded((365,544,661,586),20,'#b75c48',INK,7)
    curve([(384,553),(454,574),(569,578),(641,552)],'#de8b63',6)
    shape([((388,575),(387,608),(368,628),(374,662)),
           ((374,662),(393,678),(418,673),(431,658)),
           ((431,658),(428,628),(430,607),(438,582)),
           ((438,582),(420,579),(400,578),(388,575))], '#c86c50', INK,6)

    # Oversized ceramic mug: visible open handle, deep coffee, heart foam.
    ellipse((639,626,782,773),'#bd674c',INK,9)
    ellipse((670,651,753,742),'#f6d49d',INK,7)
    shape([((403,634),(405,693),(405,759),(441,791)),
           ((441,791),(475,825),(615,822),(647,786)),
           ((647,786),(680,752),(679,685),(680,634)),
           ((680,634),(590,616),(478,617),(403,634))], '#c97450',INK,9)
    shape([((421,649),(423,711),(426,760),(451,780)),
           ((451,780),(472,800),(569,803),(593,790)),
           ((593,790),(541,794),(475,768),(470,658)),
           ((470,658),(449,651),(436,649),(421,649))], '#e99c66')
    ellipse((399,593,685,687),'#f6c894',INK,8)
    ellipse((417,609,667,670),'#77472f')
    ellipse((426,617,657,666),'#a46439')
    curve([(434,644),(448,620),(479,619),(499,620)],'#dca463',4)
    heart(546,638,34,'#ffedbf')
    curve([(439,700),(440,733),(446,754),(454,761)],'#ffe1ac',7)

    # Both tiny hands clasp the cup, connecting the pose into one silhouette.
    curve([(334,629),(307,670),(332,716),(398,729)],INK,58)
    curve([(334,629),(307,670),(332,716),(398,729)],'#e5ba80',41)
    rounded((367,692,432,755),26,CREAM,INK,7)
    curve([(401,707),(411,709),(415,713),(416,719)],'#c59c75',3)
    curve([(701,625),(728,650),(721,690),(680,712)],INK,56)
    curve([(701,625),(728,650),(721,690),(680,712)],'#e5ba80',40)
    rounded((649,688,709,748),25,CREAM,INK,7)
    curve([(665,703),(659,706),(658,711),(658,716)],'#c59c75',3)

    # Steam rises beside the face and curls into a small airy heart.
    curve([(623,607),(630,565),(823,597),(849,520)],'#e2b393',8)
    curve([(849,520),(863,485),(827,484),(825,459)],'#e2b393',8)
    curve([(825,459),(800,431),(801,411),(818,410)],'#e2b393',7)
    curve([(818,410),(830,408),(836,419),(836,426)],'#e2b393',7)
    curve([(836,426),(856,391),(883,420),(825,459)],'#e2b393',7)

    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    draw.save_png(output / 'entry.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', default='/output',
                        help='Local preview override; harness default is /output.')
    render(parser.parse_args().output_dir)
