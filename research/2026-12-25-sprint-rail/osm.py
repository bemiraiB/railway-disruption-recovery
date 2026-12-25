"""Count parallel tracks in OpenStreetMap (same method as tracks.py)."""
import functools, math, shapely, pyarrow.parquet as pq
from shapely import STRtree, LineString, Point
G = []
for r in pq.read_table('/tmp/w/data/rail.parquet', columns=['geometry', 'class', 'rail_flags']).to_pylist():
    fl = {v for f in r['rail_flags'] or [] for v in f['values']}
    if r['class'] in ('standard_gauge', 'unknown') and not fl & {'is_under_construction', 'is_abandoned', 'is_disused'}: G.append(shapely.from_wkb(r['geometry']))
tree = STRtree(G)
def cut(x, y, ang, half):
    kx = 111320 * math.cos(math.radians(y)); ky = 110570
    dx, dy = -math.sin(ang) * half / kx, math.cos(ang) * half / ky
    c = LineString([(x - dx, y - dy), (x + dx, y + dy)]); pts = []
    for i in tree.query(c, predicate='intersects'):
        g = G[i].intersection(c)
        for p in getattr(g, 'geoms', [g]):
            p = p.centroid; pts.append(c.project(p) / c.length * 2 * half)
    pts.sort(); return sum(1 for i, p in enumerate(pts) if i == 0 or p - pts[i - 1] > 2.5)
def near(x, y, far):
    P = Point(x, y); best = None
    for i in tree.query(shapely.box(x - far / 1e5, y - far / 1e5, x + far / 1e5, y + far / 1e5)):
        d = G[i].distance(P) * 1.07e5
        if d < far and (best is None or d < best[0]): best = (d, i)
    if not best: return None
    g = G[best[1]]; s = g.project(P); a, b, q = g.interpolate(max(0, s - 3e-4)), g.interpolate(min(g.length, s + 3e-4)), g.interpolate(s)
    return q.x, q.y, math.atan2(b.y - a.y, (b.x - a.x) * math.cos(math.radians(y)))
@functools.lru_cache(None)
def _station(x, y):
    q = near(x, y, 1500)
    if not q: return 0
    kx = math.cos(math.radians(y)); u, v = math.cos(q[2]), math.sin(q[2])
    return max(cut(q[0] + u * m / 1.1132e5 / kx, q[1] + v * m / 1.1057e5, q[2], 120) for m in (-450, -300, -150, 0, 150, 300, 450))
def station_tracks(p): return _station(*p)
@functools.lru_cache(None)
def _between(a, b, c, d):
    s = []
    for f in (.3, .4, .5, .6, .7):
        z = near(a + (c - a) * f, b + (d - b) * f, 2500)
        if z: s.append(cut(z[0], z[1], z[2], 60))
    return sorted(s)[len(s) // 2] if s else 1
def between_tracks(p, q):
    p, q = sorted((tuple(p), tuple(q))); return _between(*p, *q)
