"""Illuminated keep-left bollard on the entrance island, for the web export."""
from math import atan2, cos, pi, sin
import numpy as np
from shapely import constrained_delaunay_triangles, orient_polygons
from shapely.affinity import rotate
from shapely.geometry import Point, Polygon, box
from kit import Frame


def rounded(x, z, width, height, radius):
    w, h = width / 2 - radius, height / 2 - radius
    return box(x-w, z-h, x+w, z+h).buffer(radius, quad_segs=3)


def markings(front):
    # In face coordinates, x runs to the viewer's right and z runs upwards.
    # Both approaches read down-left. The flanks have uninterrupted yellow.
    if not front:
        yield 'Bollard yellow', rounded(0, .533, .182, .648, .016)
        return
    disc = Point(0, .762).buffer(.136, quad_segs=12)
    arrow = Polygon([(-.084, .680), (-.084, .758), (-.044, .797),
                     (-.044, .744), (.070, .858), (.097, .831),
                     (-.017, .718), (.036, .718), (-.003, .680)])
    yield 'Bollard blue', disc - arrow
    yield 'Bollard opal', arrow
    for x in (-.124, .124):
        for z in (.640, .884):
            yield 'Bollard stud', Point(x, z).buffer(.021, quad_segs=3)

    # A small recycling mark on the reflector and a square maker's plate.
    panel = rounded(0, .405, .272, .394, .017)
    centre = (0, .288)
    ring = Point(centre).buffer(.039, quad_segs=6) - Point(centre).buffer(.035, quad_segs=6)
    arrow = Polygon([(.023, .276), (.003, .276), (.003, .281), (-.010, .269),
                     (.003, .257), (.003, .262), (.015, .262)])
    for shape in [ring, arrow, rotate(arrow, 120, centre), rotate(arrow, 240, centre)]:
        panel = panel - shape
        yield 'Bollard green', shape
    yield 'Bollard yellow', panel
    yield 'Slate', box(-.019, .159, .019, .195)


def bolts(half):
    for x in (-half*.78, 0, half*.78):
        yield 'Graphite', Point(x, .038).buffer(.011, quad_segs=2)


def housing(frame):
    """Loft a rounded casing and cut the graphics into its flat faces."""
    faces, materials = [], []

    def add(name, a, b, c):
        faces.append((a, b, c))
        materials.append(name)

    def panel(f, y, outline, name, inserts):
        # Shared edges prevent depth flicker. Constrained triangulation avoids
        # thin slivers between the roundel and the studs at millimetre precision.
        def fill(shape, material):
            triangles = orient_polygons(constrained_delaunay_triangles(shape))
            for tri in triangles.geoms:
                add(material, *(f(x, y, z) for x, z in tri.exterior.coords[:3]))

        for material, shape in inserts:
            outline = outline - shape
            fill(shape, material)
        fill(outline, name)

    # Height, half width, half depth, corner radius, material of the band
    # below this section, and optional insets. Bed the sole 3 mm into the kerb.
    profile = [
        (-.003, .197, .155, .035, 'Rubber', None),
        ( .009, .205, .163, .039, 'Rubber', None),
        ( .067, .205, .163, .039, 'Seam', 'bolts'),
        ( .076, .201, .159, .036, 'Zinc', None),
        ( .110, .197, .155, .035, 'Bollard opal', None),
        ( .145, .181, .138, .027, 'Bollard opal', None),
        ( .915, .181, .138, .027, 'Bollard opal', 'panels'),
        ( .929, .176, .133, .025, 'Bollard opal', None),
        ( .937, .164, .121, .022, 'Bollard opal', None),
        ( .947, .090, .060, .018, 'Bollard opal', None),
    ]
    lower, last_z = None, None
    for z, w, d, r, material, insets in profile:
        ring = []
        for corner, (x, y) in enumerate(((w-r, d-r), (r-w, d-r), (r-w, r-d), (w-r, r-d))):
            for j in range(5):
                angle = (corner + j / 4) * pi / 2
                ring.append(frame(x+r*cos(angle), y+r*sin(angle), z))
        for i, a in enumerate(ring):
            j = (i+1) % len(ring)
            if lower is None:
                add(material, ring[j], a, frame(0, 0, z))
            elif not insets or i % 5 != 4:
                add(material, lower[i], lower[j], ring[j])
                add(material, lower[i], ring[j], a)
        if insets:
            for side in range(4):
                f = frame.child(a=side*pi/2)
                front = side % 2 == 0
                half, depth = (w-r, d) if front else (d-r, w)
                inserts = bolts(half) if insets == 'bolts' else markings(front)
                panel(f, -depth, box(-half, last_z, half, z), material, inserts)
        lower, last_z = ring, z
    peak = frame(0, 0, .950)
    for a, b in zip(ring, ring[1:]+ring[:1]):
        add('Bollard opal', a, b, peak)
    return np.asarray(faces, np.float32), materials


def web_splitter(p, m, detail, ao, names):
    # The packed film master groups the simple post and its three yellow
    # patches with the kerb. Replace just those four boxes in the web mesh.
    local = np.linalg.norm(p[:, :, :2] - [-204.715, -42.069], axis=2) < .55
    body = local.all(1) & (m == names.index('Linen'))
    paint = local.all(1) & (m == names.index('Road yellow'))
    if body.sum() != 12 or paint.sum() != 36:
        raise ValueError('Check the entrance splitter geometry in gateway.py')
    # The two side patches are symmetric so the paint centroid points along
    # the island towards the third patch. Use the existing post as the anchor.
    centre = p[body, :, :2].mean(axis=(0, 1), dtype=np.float64)
    dx, dy = p[paint, :, :2].mean(axis=(0, 1), dtype=np.float64) - centre
    kerb = local & (m == names.index('Kerb'))[:, None]
    top = p[:, :, 2][kerb].max()
    faces, materials = housing(Frame(*centre, top, atan2(dy, dx) - pi/2))
    keep = ~(body | paint)
    if ao is not None:
        # A contact shadow at the foot, fading to unoccluded at the shoulder.
        shade = np.interp(faces[:, :, 2]-top, [0, .04, .14], [130, 207, 255])
        ao = np.concatenate((ao[keep], shade.astype(np.uint8)))
    indices = np.asarray([names.index(s) for s in materials], m.dtype)
    return (np.concatenate((p[keep], faces)), np.concatenate((m[keep], indices)),
            np.concatenate((detail[keep], np.zeros(len(faces), detail.dtype))), ao)
