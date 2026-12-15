import math
from types import SimpleNamespace
import numpy as np
from numba import njit
import mat


@njit(cache=True)
def fill(img, depth, xs, ys, zs, tris, shade, use):
    h, w = depth.shape
    for t in range(len(tris)):
        a, b, c = tris[t, 0], tris[t, 1], tris[t, 2]
        area = (xs[b] - xs[a]) * (ys[c] - ys[a]) - (xs[c] - xs[a]) * (ys[b] - ys[a])
        if abs(area) < 1e-9:
            continue
        x0, x1 = max(int(min(xs[a], xs[b], xs[c])), 0), min(int(max(xs[a], xs[b], xs[c])) + 1, w)
        y0, y1 = max(int(min(ys[a], ys[b], ys[c])), 0), min(int(max(ys[a], ys[b], ys[c])) + 1, h)
        for y in range(y0, y1):
            for x in range(x0, x1):
                px, py = x + 0.5, y + 0.5
                u = ((xs[b] - px) * (ys[c] - py) - (xs[c] - px) * (ys[b] - py)) / area
                v = ((xs[c] - px) * (ys[a] - py) - (xs[a] - px) * (ys[c] - py)) / area
                if u < -1e-9 or v < -1e-9 or 1 - u - v < -1e-9:
                    continue
                z = u * zs[a] + v * zs[b] + (1 - u - v) * zs[c]
                if use and z >= depth[y, x]:
                    continue
                depth[y, x] = z
                img[y, x, 0] = 215 * shade[t]
                img[y, x, 1] = 170 * shade[t]
                img[y, x, 2] = 90 * shade[t]


def eye_pos(c):
    cp = math.cos(c.pitch)
    return (c.target[0] + c.dist * cp * math.sin(c.yaw), c.target[1] + c.dist * math.sin(c.pitch),
            c.target[2] - c.dist * cp * math.cos(c.yaw))


def project(clip, w, h):
    ok = [c[3] > 1e-6 for c in clip]
    pts = [((c[0] / c[3] + 1) / 2 * w, (1 - c[1] / c[3]) / 2 * h, c[2] / c[3]) if k else None
           for c, k in zip(clip, ok)]
    return pts, ok


def faces(world, tris, det, eye, light):
    normals, front, shade, area = [], [], [], 0.0
    for a, b, c in tris:
        pa, pb, pc = world[a][:3], world[b][:3], world[c][:3]
        n = mat.cross(mat.sub(pb, pa), mat.sub(pc, pa))
        n = n if det > 0 else (-n[0], -n[1], -n[2])
        mid = tuple((pa[i] + pb[i] + pc[i]) / 3 for i in range(3))
        lam = max(0.0, mat.dot(mat.unit(n), mat.unit(mat.sub(light, mid))))
        area += math.sqrt(mat.dot(n, n)) / 2
        normals.append(n)
        front.append(mat.dot(n, mat.sub(eye, mid)) > 0)
        shade.append(0.15 + 0.85 * lam)
    return normals, front, shade, area


def build(model, m, cam, w, h, light):
    eye = eye_pos(cam)
    view = mat.look_at(eye, cam.target, (0, 1, 0))
    proj = mat.perspective(cam.fov, w / h, 10, 3000)
    full = mat.mul(proj, mat.mul(view, m))
    world = [mat.apply(m, v) for v in model.verts]
    pts, ok = project([mat.apply(full, v) for v in model.verts], w, h)
    normals, front, shade, area = faces(world, model.tris, mat.det3(m), eye, light)
    return SimpleNamespace(eye=eye, full=full, world=world, pts=pts, ok=ok, front=front,
                           shade=shade, area=area, tris=model.tris, w=w, h=h)


def visible(s):
    return [i for i, t in enumerate(s.tris) if s.front[i] and all(s.ok[v] for v in t)]


def solid(s, use):
    img = np.full((s.h, s.w, 3), 245, np.uint8)
    depth = np.full((s.h, s.w), 1e9, np.float32)
    index = visible(s)
    if not index:
        return img
    xs, ys, zs = (np.array([p[k] if p else 0.0 for p in s.pts]) for k in range(3))
    tris = np.array([s.tris[i] for i in index], np.int64)
    fill(img, depth, xs, ys, zs, tris, np.array([s.shade[i] for i in index]), use)
    return img


def wire(s, culled):
    index = visible(s) if culled else [i for i, t in enumerate(s.tris) if all(s.ok[v] for v in t)]
    pairs = {tuple(sorted(e)) for i in index for e in ((s.tris[i][0], s.tris[i][1]),
             (s.tris[i][1], s.tris[i][2]), (s.tris[i][2], s.tris[i][0]))}
    return [(s.pts[a][:2], s.pts[b][:2]) for a, b in pairs]


def stats(model, world):
    n = len(world)
    return [sum(v[k] for v in world) / n for k in range(3)]
