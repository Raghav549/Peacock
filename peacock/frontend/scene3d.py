"""Original deterministic software 3-D renderer for PEACOCK.

The renderer is a CPU triangle rasteriser driven from PEACOCK's Sanskrit source
language.  It implements:

* indexed triangle meshes (cube, UV sphere, torus, procedural height-field
  terrain), Euler rotations and a scene camera;
* perspective projection, conservative near-plane rejection, back-face culling
  and a per-sample perspective-correct depth buffer;
* smooth vertex-normal interpolation for curved meshes;
* a Cook-Torrance microfacet material (GGX normal distribution, Smith
  geometry term, Schlick Fresnel) with metallic/roughness/specular controls,
  coloured point lights, an ambient hemisphere term and procedural
  object-space patterns (solid, checker, stripes);
* optional depth-map shadows from up to four point lights;
* optional N x N supersampling (1-4 samples per axis);
* an optional two-colour sky gradient and scene-linear exposure scaling.

It remains a CPU software renderer: there is no GPU path, no ray tracing and no
image-based lighting.  Point-light shadow maps cover a 100-degree cone aimed at
the world origin (a documented limitation of point-light shadow mapping).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math

from .canvas import Canvas
from .colour import Color


class Scene3DError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Vec3:
    x: float
    y: float
    z: float

    def __add__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x - other.x, self.y - other.y, self.z - other.z)

    def scale(self, value: float) -> "Vec3":
        return Vec3(self.x * value, self.y * value, self.z * value)

    def dot(self, other: "Vec3") -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other: "Vec3") -> "Vec3":
        return Vec3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x,
        )

    def normalized(self) -> "Vec3":
        length = math.sqrt(self.dot(self))
        return self.scale(1.0 / length) if length > 1e-15 else Vec3(0.0, 0.0, 0.0)


@dataclass(frozen=True, slots=True)
class Mesh:
    vertices: tuple[Vec3, ...]
    faces: tuple[tuple[int, int, int], ...]
    normals: tuple[Vec3, ...] | None = None


@dataclass(frozen=True, slots=True)
class Material:
    """Microfacet material parameters.

    ``roughness`` and ``metallic`` follow the usual metal/roughness workflow.
    ``specular`` scales the dielectric F0 (0.5 gives the common 0.04 value).
    ``pattern`` is a procedural object-space multiplier: ``"solid"``,
    ``"checker"`` or ``"stripes"``.
    """

    roughness: float = 0.5
    metallic: float = 0.0
    specular: float = 0.5
    pattern: str = "solid"

    def __post_init__(self):
        for name, value in (("roughness", self.roughness), ("metallic", self.metallic), ("specular", self.specular)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise Scene3DError(f"material {name} must be a finite number")
            if not 0.0 <= float(value) <= 1.0:
                raise Scene3DError(f"material {name} must be between 0 and 1")
        if self.pattern not in ("solid", "checker", "stripes"):
            raise Scene3DError("material pattern must be 'solid', 'checker' or 'stripes'")


@dataclass(slots=True)
class Object3D:
    mesh: Mesh
    position: Vec3
    color: Color
    rotation: Vec3 = Vec3(0.0, 0.0, 0.0)
    material: Material = field(default_factory=Material)


@dataclass(frozen=True, slots=True)
class PointLight:
    position: Vec3
    color: Color
    intensity: float


def _finite(values: tuple[float, ...], name: str) -> None:
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) for value in values):
        raise Scene3DError(f"{name} must contain finite numbers")


def _rotate(point: Vec3, rotation: Vec3) -> Vec3:
    rx, ry, rz = (math.radians(value) for value in (rotation.x, rotation.y, rotation.z))
    x, y, z = point.x, point.y, point.z
    # X, then Y, then Z; documented fixed order, no quaternion dependency.
    y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
    x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
    x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
    return Vec3(x, y, z)


def _compute_normals(vertices: tuple[Vec3, ...], faces: tuple[tuple[int, int, int], ...]) -> tuple[Vec3, ...]:
    accum = [[0.0, 0.0, 0.0] for _ in vertices]
    for a, b, c in faces:
        normal = (vertices[b] - vertices[a]).cross(vertices[c] - vertices[a])
        for index in (a, b, c):
            accum[index][0] += normal.x
            accum[index][1] += normal.y
            accum[index][2] += normal.z
    normals = []
    for x, y, z in accum:
        vector = Vec3(x, y, z)
        normals.append(vector.normalized() if vector.dot(vector) > 1e-24 else Vec3(0.0, 1.0, 0.0))
    return tuple(normals)


def cube_mesh(size: float = 1.0) -> Mesh:
    _finite((size,), "cube size")
    if size <= 0.0:
        raise Scene3DError("cube size must be positive")
    h = size / 2.0
    quads = (
        ((-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)),
        ((h, -h, -h), (-h, -h, -h), (-h, h, -h), (h, h, -h)),
        ((h, -h, h), (h, -h, -h), (h, h, -h), (h, h, h)),
        ((-h, -h, -h), (-h, -h, h), (-h, h, h), (-h, h, -h)),
        ((-h, h, h), (h, h, h), (h, h, -h), (-h, h, -h)),
        ((-h, -h, -h), (h, -h, -h), (h, -h, h), (-h, -h, h)),
    )
    vertices: list[Vec3] = []
    faces: list[tuple[int, int, int]] = []
    normals: list[Vec3] = []
    for quad in quads:
        base = len(vertices)
        points = tuple(Vec3(*point) for point in quad)
        normal = (points[1] - points[0]).cross(points[3] - points[0]).normalized()
        vertices.extend(points)
        normals.extend((normal, normal, normal, normal))
        faces.extend(((base, base + 1, base + 2), (base, base + 2, base + 3)))
    return Mesh(tuple(vertices), tuple(faces), tuple(normals))


def sphere_mesh(radius: float = 1.0, segments: int = 16, rings: int = 8) -> Mesh:
    _finite((radius,), "sphere radius")
    if radius <= 0.0:
        raise Scene3DError("sphere radius must be positive")
    if not isinstance(segments, int) or not isinstance(rings, int) or not (3 <= segments <= 64 and 2 <= rings <= 32):
        raise Scene3DError("sphere segments must be 3–64 and rings 2–32")
    vertices = []
    normals = []
    for ring in range(rings + 1):
        theta = math.pi * ring / rings
        for segment in range(segments):
            phi = 2.0 * math.pi * segment / segments
            direction = Vec3(
                math.sin(theta) * math.cos(phi),
                math.cos(theta),
                math.sin(theta) * math.sin(phi),
            )
            vertices.append(direction.scale(radius))
            normals.append(direction)
    faces = []
    for ring in range(rings):
        for segment in range(segments):
            a = ring * segments + segment
            b = ring * segments + (segment + 1) % segments
            c = (ring + 1) * segments + (segment + 1) % segments
            d = (ring + 1) * segments + segment
            faces.extend(((a, b, c), (a, c, d)))
    return Mesh(tuple(vertices), tuple(faces), tuple(normals))


def torus_mesh(major_radius: float = 1.0, minor_radius: float = 0.35, major_segments: int = 24, minor_segments: int = 12) -> Mesh:
    _finite((major_radius, minor_radius), "torus radius")
    if major_radius <= 0.0 or minor_radius <= 0.0:
        raise Scene3DError("torus radii must be positive")
    if not (3 <= major_segments <= 64 and 3 <= minor_segments <= 32):
        raise Scene3DError("torus major segments must be 3–64 and minor segments 3–32")
    vertices = []
    normals = []
    for i in range(major_segments):
        theta = 2.0 * math.pi * i / major_segments
        radial = Vec3(math.cos(theta), 0.0, math.sin(theta))
        for j in range(minor_segments):
            phi = 2.0 * math.pi * j / minor_segments
            normal = radial.scale(math.cos(phi)) + Vec3(0.0, math.sin(phi), 0.0)
            centre = radial.scale(major_radius)
            vertices.append(centre + normal.scale(minor_radius))
            normals.append(normal)

    def index(i: int, j: int) -> int:
        return (i % major_segments) * minor_segments + (j % minor_segments)

    faces = []
    for i in range(major_segments):
        for j in range(minor_segments):
            a, b = index(i, j), index(i, j + 1)
            c, d = index(i + 1, j + 1), index(i + 1, j)
            faces.extend(((a, b, c), (a, c, d)))
    return Mesh(tuple(vertices), tuple(faces), tuple(normals))


def _hash2(x: int, y: int, seed: int) -> float:
    n = (x * 374761393 + y * 668265263 + seed * 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFFFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFFFFFF) / 0xFFFFFFFF


def _value_noise(x: float, y: float, seed: int) -> float:
    xi = math.floor(x)
    yi = math.floor(y)
    fx = x - xi
    fy = y - yi
    u = fx * fx * (3.0 - 2.0 * fx)
    v = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(xi, yi, seed)
    b = _hash2(xi + 1, yi, seed)
    c = _hash2(xi, yi + 1, seed)
    d = _hash2(xi + 1, yi + 1, seed)
    ab = a + (b - a) * u
    cd = c + (d - c) * u
    return ab + (cd - ab) * v


def _fbm(x: float, y: float, seed: int, octaves: int = 4) -> float:
    total = 0.0
    amplitude = 0.5
    frequency = 1.0
    norm = 0.0
    for i in range(octaves):
        total += amplitude * _value_noise(x * frequency, y * frequency, seed + i * 101)
        norm += amplitude
        amplitude *= 0.5
        frequency *= 2.0
    return total / norm


def terrain_mesh(width: float = 4.0, depth: float = 4.0, height: float = 1.0, segments: int = 16, seed: int = 0) -> Mesh:
    """Deterministic procedural height-field terrain (value-noise fBm)."""

    _finite((width, depth, height), "terrain dimensions")
    if width <= 0.0 or depth <= 0.0 or height < 0.0:
        raise Scene3DError("terrain width and depth must be positive and height non-negative")
    if not isinstance(segments, int) or not 2 <= segments <= 96:
        raise Scene3DError("terrain segments must be 2–96")
    if not isinstance(seed, int):
        raise Scene3DError("terrain seed must be an integer")
    stride = segments + 1
    vertices = []
    for iz in range(stride):
        v = iz / segments
        for ix in range(stride):
            u = ix / segments
            noise = _fbm(u * 3.2, v * 3.2, seed, 4)
            elevation = height * (noise - 0.32) * 1.6
            vertices.append(Vec3((u - 0.5) * width, elevation, (v - 0.5) * depth))
    faces = []
    for iz in range(segments):
        for ix in range(segments):
            a = iz * stride + ix
            b = a + 1
            d = a + stride
            c = d + 1
            faces.extend(((a, c, b), (a, d, c)))
    faces_tuple = tuple(faces)
    return Mesh(tuple(vertices), faces_tuple, _compute_normals(tuple(vertices), faces_tuple))


class Scene3D:
    def __init__(self):
        self.objects: dict[int, Object3D] = {}
        self.lights: list[PointLight] = []
        self.sky: tuple[Color, Color] | None = None
        self.last_triangle_count = 0
        self.last_shadow_maps = 0

    def _add(self, mesh: Mesh, position: Vec3, color: Color, material: Material | None = None) -> int:
        if not isinstance(color, Color):
            raise Scene3DError("object material must be a colour")
        if material is not None and not isinstance(material, Material):
            raise Scene3DError("object material must be a Material")
        _finite((position.x, position.y, position.z), "object position")
        object_id = len(self.objects)
        self.objects[object_id] = Object3D(mesh, position, color, material=material or Material())
        return object_id

    def cube(self, x: float, y: float, z: float, size: float, color: Color, material: Material | None = None) -> int:
        return self._add(cube_mesh(size), Vec3(x, y, z), color, material)

    def sphere(self, x: float, y: float, z: float, radius: float, color: Color, segments: int = 16, rings: int = 8, material: Material | None = None) -> int:
        return self._add(sphere_mesh(radius, segments, rings), Vec3(x, y, z), color, material)

    def torus(self, x: float, y: float, z: float, major_radius: float, minor_radius: float, color: Color, major_segments: int = 24, minor_segments: int = 12, material: Material | None = None) -> int:
        return self._add(torus_mesh(major_radius, minor_radius, major_segments, minor_segments), Vec3(x, y, z), color, material)

    def terrain(self, x: float, y: float, z: float, width: float, depth: float, height: float, color: Color, segments: int = 16, seed: int = 0, material: Material | None = None) -> int:
        return self._add(terrain_mesh(width, depth, height, segments, seed), Vec3(x, y, z), color, material)

    def material(self, object_id: int, roughness: float, metallic: float, specular: float, pattern: str) -> None:
        if object_id not in self.objects:
            raise Scene3DError(f"unknown 3-D object {object_id}")
        self.objects[object_id].material = Material(roughness, metallic, specular, pattern)

    def set_sky(self, top: Color, bottom: Color) -> None:
        if not isinstance(top, Color) or not isinstance(bottom, Color):
            raise Scene3DError("sky colours must be colours")
        self.sky = (top, bottom)

    def light(self, x: float, y: float, z: float, color: Color, intensity: float = 1.0) -> None:
        _finite((x, y, z, intensity), "light")
        if intensity < 0.0 or intensity > 100.0:
            raise Scene3DError("light intensity must be between 0 and 100")
        if not isinstance(color, Color):
            raise Scene3DError("light colour must be a colour")
        if len(self.lights) >= 16:
            raise Scene3DError("a scene is limited to 16 point lights")
        self.lights.append(PointLight(Vec3(x, y, z), color, intensity))

    def rotate(self, object_id: int, x: float, y: float, z: float) -> None:
        if object_id not in self.objects:
            raise Scene3DError(f"unknown 3-D object {object_id}")
        _finite((x, y, z), "object rotation")
        self.objects[object_id].rotation = Vec3(x, y, z)

    @property
    def triangle_count(self) -> int:
        return sum(len(obj.mesh.faces) for obj in self.objects.values())

    def render(
        self,
        canvas: Canvas,
        yaw: float = 25.0,
        pitch: float = 15.0,
        distance: float = 6.0,
        fov: float = 50.0,
        samples: int = 1,
        shadows: bool = False,
        exposure: float = 1.0,
    ) -> None:
        if not isinstance(canvas, Canvas):
            raise Scene3DError("3-D rendering requires a canvas")
        _finite((yaw, pitch, distance, fov, exposure), "camera")
        if distance <= 0.05 or not 5.0 <= fov <= 150.0:
            raise Scene3DError("camera distance must be positive and field of view 5–150 degrees")
        if isinstance(samples, bool) or not isinstance(samples, int) or not 1 <= samples <= 4:
            raise Scene3DError("samples must be an integer between 1 and 4")
        if not isinstance(shadows, bool):
            raise Scene3DError("shadows must be a bool")
        if not 0.0 <= exposure <= 100.0:
            raise Scene3DError("exposure must be between 0 and 100")

        scene_rotation = Vec3(pitch, yaw, 0.0)
        lights = self.lights or [PointLight(Vec3(2.0, 3.0, 4.0), Color.from_srgb(1.0, 1.0, 1.0), 1.2)]
        transformed_lights = [
            (_rotate(light.position, scene_rotation), light.color, light.intensity)
            for light in lights
        ]
        camera = Vec3(0.0, 0.0, distance)
        focal = 0.5 * canvas.height / math.tan(math.radians(fov) / 2.0)
        width, height = canvas.width, canvas.height
        pixels = width * height

        # -- build world-space triangles and cull back faces ----------------
        triangles = []  # (screen points, depths, world points, normals, color, material)
        for obj in self.objects.values():
            world = [
                _rotate(_rotate(vertex, obj.rotation) + obj.position, scene_rotation)
                for vertex in obj.mesh.vertices
            ]
            source_normals = obj.mesh.normals or _compute_normals(obj.mesh.vertices, obj.mesh.faces)
            rotated_normals = [
                _rotate(_rotate(normal, obj.rotation), scene_rotation).normalized()
                for normal in source_normals
            ]
            for face in obj.mesh.faces:
                triangle = [world[index] for index in face]
                normal = (triangle[1] - triangle[0]).cross(triangle[2] - triangle[0]).normalized()
                if normal.dot(normal) < 0.5:
                    continue  # degenerate sphere-pole triangle
                centroid = (triangle[0] + triangle[1] + triangle[2]).scale(1.0 / 3.0)
                if normal.dot(camera - centroid) <= 0.0:
                    continue
                depths = [distance - vertex.z for vertex in triangle]
                if min(depths) <= 0.05:
                    continue  # near-plane clipping is deliberately conservative
                projected = [
                    (width / 2.0 + vertex.x * focal / depth,
                     height / 2.0 - vertex.y * focal / depth)
                    for vertex, depth in zip(triangle, depths)
                ]
                face_normals = [rotated_normals[index] for index in face]
                triangles.append((projected, depths, triangle, face_normals, obj.color, obj.material))
        rendered = len(triangles)

        # -- optional shadow maps (first four lights, 100-degree cone) ------
        shadow_maps: list[tuple[tuple[float, ...], list[float], int] | None] = [None] * len(transformed_lights)
        if shadows:
            for light_index, (position, _color, _intensity) in enumerate(transformed_lights):
                if light_index >= 4:
                    break
                forward = (Vec3(0.0, 0.0, 0.0) - position)
                if forward.dot(forward) < 1e-12:
                    continue
                forward = forward.normalized()
                up = Vec3(0.0, 1.0, 0.0)
                if abs(forward.dot(up)) > 0.99:
                    up = Vec3(0.0, 0.0, 1.0)
                right = forward.cross(up).normalized()
                up = right.cross(forward).normalized()
                size = 256
                light_focal = 0.5 * size / math.tan(math.radians(100.0) / 2.0)
                depth_map = [math.inf] * (size * size)
                for obj in self.objects.values():
                    world = [
                        _rotate(_rotate(vertex, obj.rotation) + obj.position, scene_rotation)
                        for vertex in obj.mesh.vertices
                    ]
                    for face in obj.mesh.faces:
                        points = []
                        for index in face:
                            relative = world[index] - position
                            lx = relative.dot(right)
                            ly = relative.dot(up)
                            lz = relative.dot(forward)
                            if lz <= 0.05:
                                points = []
                                break
                            points.append((size / 2.0 + lx * light_focal / lz, size / 2.0 - ly * light_focal / lz, lz))
                        if len(points) != 3:
                            continue
                        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = points
                        denominator = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
                        if abs(denominator) < 1e-12:
                            continue
                        min_x = max(0, math.floor(min(x0, x1, x2)))
                        max_x = min(size - 1, math.ceil(max(x0, x1, x2)))
                        min_y = max(0, math.floor(min(y0, y1, y2)))
                        max_y = min(size - 1, math.ceil(max(y0, y1, y2)))
                        if min_x > max_x or min_y > max_y:
                            continue
                        for py in range(min_y, max_y + 1):
                            sy = py + 0.5
                            for px in range(min_x, max_x + 1):
                                sx = px + 0.5
                                w0 = ((y1 - y2) * (sx - x2) + (x2 - x1) * (sy - y2)) / denominator
                                w1 = ((y2 - y0) * (sx - x2) + (x0 - x2) * (sy - y2)) / denominator
                                w2 = 1.0 - w0 - w1
                                if w0 < -1e-9 or w1 < -1e-9 or w2 < -1e-9:
                                    continue
                                inverse = w0 / z0 + w1 / z1 + w2 / z2
                                if inverse <= 0.0:
                                    continue
                                depth = 1.0 / inverse
                                slot = py * size + px
                                if depth < depth_map[slot]:
                                    depth_map[slot] = depth
                shadow_maps[light_index] = (
                    (position.x, position.y, position.z, right.x, right.y, right.z, up.x, up.y, up.z, forward.x, forward.y, forward.z),
                    depth_map,
                    size,
                )
        self.last_shadow_maps = sum(1 for entry in shadow_maps if entry is not None)

        def shadowed(light_index: int, point: Vec3, normal: Vec3) -> bool:
            entry = shadow_maps[light_index] if light_index < len(shadow_maps) else None
            if entry is None:
                return False
            (px, py, pz, rx, ry, rz, ux, uy, uz, fx, fy, fz), depth_map, size = entry
            ox = point.x + normal.x * 0.05 - px
            oy = point.y + normal.y * 0.05 - py
            oz = point.z + normal.z * 0.05 - pz
            lz = ox * fx + oy * fy + oz * fz
            if lz <= 0.05:
                return False
            light_focal = 0.5 * size / math.tan(math.radians(100.0) / 2.0)
            sx = int(size / 2.0 + (ox * rx + oy * ry + oz * rz) * light_focal / lz)
            sy = int(size / 2.0 - (ox * ux + oy * uy + oz * uz) * light_focal / lz)
            if not (0 <= sx < size and 0 <= sy < size):
                return False
            stored = depth_map[sy * size + sx]
            return stored + 0.04 + 0.012 * lz < lz

        # -- shading --------------------------------------------------------
        light_rgb = [(color.r, color.g, color.b, intensity, index) for index, (position, color, intensity) in enumerate(transformed_lights)]
        light_positions = [position for position, _color, _intensity in transformed_lights]
        sky_background = self.sky
        if sky_background is not None:
            top, bottom = sky_background
            sky_rows = []
            for py in range(height):
                t = (py + 0.5) / height
                sky_rows.append(
                    (
                        top.r + (bottom.r - top.r) * t,
                        top.g + (bottom.g - top.g) * t,
                        top.b + (bottom.b - top.b) * t,
                    )
                )

        def shade(point: Vec3, normal: Vec3, base: Color, material: Material, view: Vec3):
            multiplier = 1.0
            if material.pattern == "checker":
                parity = (
                    math.floor(point.x * 2.2) + math.floor(point.y * 2.2) + math.floor(point.z * 2.2)
                ) & 1
                multiplier = 0.26 if parity else 1.0
            elif material.pattern == "stripes":
                multiplier = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(point.x * 9.0 + point.z * 4.0))
            ar = base.r * multiplier
            ag = base.g * multiplier
            ab = base.b * multiplier
            metallic = material.metallic
            diffuse_r = ar * (1.0 - metallic)
            diffuse_g = ag * (1.0 - metallic)
            diffuse_b = ab * (1.0 - metallic)
            dielectric = 0.08 * material.specular
            f0r = dielectric * (1.0 - metallic) + ar * metallic
            f0g = dielectric * (1.0 - metallic) + ag * metallic
            f0b = dielectric * (1.0 - metallic) + ab * metallic
            roughness = material.roughness
            alpha = max(roughness * roughness, 0.002)
            alpha2 = alpha * alpha
            n_dot_v = max(normal.dot(view), 1e-4)
            k = (roughness + 1.0) ** 2 / 8.0
            geometry_view = n_dot_v / (n_dot_v * (1.0 - k) + k)
            # ambient hemisphere: cool sky tint plus a small roughness-dependent
            # specular environment approximation (not image-based lighting).
            amb_r = 0.045 * diffuse_r + f0r * 0.06 * (1.0 - roughness)
            amb_g = 0.050 * diffuse_g + f0g * 0.06 * (1.0 - roughness)
            amb_b = 0.060 * diffuse_b + f0b * 0.06 * (1.0 - roughness)
            out_r, out_g, out_b = amb_r, amb_g, amb_b
            for light_position, (lr, lg, lb, intensity, light_index) in zip(light_positions, light_rgb):
                if shadows and shadowed(light_index, point, normal):
                    continue
                offset = light_position - point
                distance2 = max(1e-8, offset.dot(offset))
                light_dir = offset.scale(1.0 / math.sqrt(distance2))
                n_dot_l = normal.dot(light_dir)
                if n_dot_l <= 0.0:
                    continue
                half = (light_dir + view).normalized()
                n_dot_h = max(normal.dot(half), 0.0)
                v_dot_h = max(view.dot(half), 0.0)
                denominator = n_dot_h * n_dot_h * (alpha2 - 1.0) + 1.0
                distribution = alpha2 / (math.pi * denominator * denominator)
                geometry_light = n_dot_l / (n_dot_l * (1.0 - k) + k)
                geometry = geometry_view * geometry_light
                fresnel = (1.0 - v_dot_h) ** 5
                fr = f0r + (1.0 - f0r) * fresnel
                fg = f0g + (1.0 - f0g) * fresnel
                fb = f0b + (1.0 - f0b) * fresnel
                common = distribution * geometry / (4.0 * n_dot_l * n_dot_v + 1e-6)
                attenuation = intensity / (1.0 + 0.04 * distance2)
                scale = n_dot_l * attenuation * exposure
                diffuse_scale = scale / math.pi
                out_r += (diffuse_r * (1.0 - fr) * diffuse_scale + fr * common * scale) * lr
                out_g += (diffuse_g * (1.0 - fg) * diffuse_scale + fg * common * scale) * lg
                out_b += (diffuse_b * (1.0 - fb) * diffuse_scale + fb * common * scale) * lb
            return (
                0.0 if out_r < 0.0 else out_r,
                0.0 if out_g < 0.0 else out_g,
                0.0 if out_b < 0.0 else out_b,
            )

        # -- rasterise into per-sample depth buffers with accumulation -------
        offsets = [((sx + 0.5) / samples, (sy + 0.5) / samples) for sy in range(samples) for sx in range(samples)]
        sample_count = len(offsets)
        depth_buffers = [[math.inf] * pixels for _ in range(sample_count)]
        # Each subsample owns its visible surface colour; a nearer fragment
        # replaces the stored colour instead of adding to it.
        sample_colors = [[0.0] * (pixels * 3) for _ in range(sample_count)]
        sample_visible = [bytearray(pixels) for _ in range(sample_count)]

        for (projected, depths, world_points, vertex_normals, base, material) in triangles:
            xs = [point[0] for point in projected]
            ys = [point[1] for point in projected]
            min_px = max(0, math.floor(min(xs)) - 1)
            max_px = min(width - 1, math.ceil(max(xs)) + 1)
            min_py = max(0, math.floor(min(ys)) - 1)
            max_py = min(height - 1, math.ceil(max(ys)) + 1)
            if min_px > max_px or min_py > max_py:
                continue
            x0, y0 = projected[0]
            x1, y1 = projected[1]
            x2, y2 = projected[2]
            denominator = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(denominator) < 1e-12:
                continue
            z0, z1, z2 = depths
            p0, p1, p2 = world_points
            n0, n1, n2 = vertex_normals
            for sample_index, (offset_x, offset_y) in enumerate(offsets):
                depth_buffer = depth_buffers[sample_index]
                colour_buffer = sample_colors[sample_index]
                visible_buffer = sample_visible[sample_index]
                for py in range(min_py, max_py + 1):
                    sample_y = py + offset_y
                    row = py * width
                    for px in range(min_px, max_px + 1):
                        sample_x = px + offset_x
                        w0 = ((y1 - y2) * (sample_x - x2) + (x2 - x1) * (sample_y - y2)) / denominator
                        w1 = ((y2 - y0) * (sample_x - x2) + (x0 - x2) * (sample_y - y2)) / denominator
                        w2 = 1.0 - w0 - w1
                        if w0 < -1e-9 or w1 < -1e-9 or w2 < -1e-9:
                            continue
                        inverse_depth = w0 / z0 + w1 / z1 + w2 / z2
                        if inverse_depth <= 0.0:
                            continue
                        depth = 1.0 / inverse_depth
                        pixel = row + px
                        if depth >= depth_buffer[pixel]:
                            continue
                        depth_buffer[pixel] = depth
                        # perspective-correct barycentric weights
                        a0 = (w0 / z0) / inverse_depth
                        a1 = (w1 / z1) / inverse_depth
                        a2 = (w2 / z2) / inverse_depth
                        point = Vec3(
                            p0.x * a0 + p1.x * a1 + p2.x * a2,
                            p0.y * a0 + p1.y * a1 + p2.y * a2,
                            p0.z * a0 + p1.z * a1 + p2.z * a2,
                        )
                        normal = Vec3(
                            n0.x * a0 + n1.x * a1 + n2.x * a2,
                            n0.y * a0 + n1.y * a1 + n2.y * a2,
                            n0.z * a0 + n1.z * a1 + n2.z * a2,
                        ).normalized()
                        view = (camera - point).normalized()
                        r, g, b = shade(point, normal, base, material, view)
                        colour_buffer[pixel * 3] = r
                        colour_buffer[pixel * 3 + 1] = g
                        colour_buffer[pixel * 3 + 2] = b
                        visible_buffer[pixel] = 1

        # -- composite over the background / sky gradient --------------------
        inverse_samples = 1.0 / sample_count
        data = canvas.data
        for py in range(height):
            for px in range(width):
                pixel = py * width + px
                index = pixel * 4
                visible = 0
                fg_r = fg_g = fg_b = 0.0
                for sample_index in range(sample_count):
                    if sample_visible[sample_index][pixel]:
                        visible += 1
                        slot = pixel * 3
                        colour_buffer = sample_colors[sample_index]
                        fg_r += colour_buffer[slot]
                        fg_g += colour_buffer[slot + 1]
                        fg_b += colour_buffer[slot + 2]
                coverage = visible * inverse_samples
                if coverage <= 0.0 and sky_background is None:
                    continue
                if sky_background is not None:
                    bg_r, bg_g, bg_b = sky_rows[py]
                    bg_a = 1.0
                else:
                    bg_r, bg_g, bg_b, bg_a = data[index], data[index + 1], data[index + 2], data[index + 3]
                fg_r *= inverse_samples
                fg_g *= inverse_samples
                fg_b *= inverse_samples
                inverse_coverage = 1.0 - coverage
                data[index] = fg_r + bg_r * inverse_coverage
                data[index + 1] = fg_g + bg_g * inverse_coverage
                data[index + 2] = fg_b + bg_b * inverse_coverage
                data[index + 3] = coverage + bg_a * inverse_coverage

        canvas.draw_calls += 1
        self.last_triangle_count = rendered
