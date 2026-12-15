import math


def eye():
    return [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def apply(m, v):
    return [sum(m[i][k] * v[k] for k in range(4)) for i in range(4)]


def translate(x, y, z):
    m = eye()
    m[0][3], m[1][3], m[2][3] = x, y, z
    return m


def scale(x, y, z):
    m = eye()
    m[0][0], m[1][1], m[2][2] = x, y, z
    return m


def rot_x(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = eye()
    m[1][1], m[1][2], m[2][1], m[2][2] = c, -s, s, c
    return m


def rot_y(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = eye()
    m[0][0], m[0][2], m[2][0], m[2][2] = c, s, -s, c
    return m


def rot_z(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = eye()
    m[0][0], m[0][1], m[1][0], m[1][1] = c, -s, s, c
    return m


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a):
    n = math.sqrt(dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-12 else (0.0, 0.0, 0.0)


def rot_axis(p1, p2, deg):
    ux, uy, uz = unit(sub(p2, p1))
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    k = 1 - c
    r = eye()
    r[0][:3] = [c + ux * ux * k, ux * uy * k - uz * s, ux * uz * k + uy * s]
    r[1][:3] = [uy * ux * k + uz * s, c + uy * uy * k, uy * uz * k - ux * s]
    r[2][:3] = [uz * ux * k - uy * s, uz * uy * k + ux * s, c + uz * uz * k]
    back = translate(-p1[0], -p1[1], -p1[2])
    return mul(translate(*p1), mul(r, back))


def det3(m):
    a, b, c = m[0][:3], m[1][:3], m[2][:3]
    return dot(a, cross(b, c))


def look_at(eye_pos, target, up):
    f = unit(sub(target, eye_pos))
    r = unit(cross(f, up))
    u = cross(r, f)
    m = eye()
    m[0][:3], m[1][:3], m[2][:3] = list(r), list(u), [-f[0], -f[1], -f[2]]
    m[0][3], m[1][3], m[2][3] = -dot(r, eye_pos), -dot(u, eye_pos), dot(f, eye_pos)
    return m


def perspective(fov, aspect, near, far):
    f = 1 / math.tan(math.radians(fov) / 2)
    m = [[0.0] * 4 for _ in range(4)]
    m[0][0], m[1][1] = f / aspect, f
    m[2][2], m[2][3] = (far + near) / (near - far), 2 * far * near / (near - far)
    m[3][2] = -1.0
    return m


def apply_all(m, verts):
    return [apply(m, v) for v in verts]
