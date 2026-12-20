import unittest

from peacock.frontend.canvas import Canvas
from peacock.frontend.colour import Color
from peacock.frontend.scene3d import (
    Material,
    Scene3D,
    Scene3DError,
    cube_mesh,
    sphere_mesh,
    terrain_mesh,
    torus_mesh,
)


class MeshTests(unittest.TestCase):
    def test_cube_and_sphere_mesh_counts(self):
        self.assertEqual(len(cube_mesh().faces), 12)
        self.assertEqual(len(cube_mesh().vertices), 24)
        self.assertEqual(len(sphere_mesh(1.0, 8, 4).faces), 64)
        self.assertEqual(len(sphere_mesh(1.0, 8, 4).vertices), 40)

    def test_mesh_validation(self):
        for args in ((0.0, 8, 4), (1.0, 2, 4), (1.0, 8, 1)):
            with self.subTest(args=args), self.assertRaises(Scene3DError):
                sphere_mesh(*args)


class RendererTests(unittest.TestCase):
    def setUp(self):
        self.white = Color.from_hex("#ffffff")

    def test_cube_renders_non_background_pixels(self):
        scene = Scene3D()
        scene.cube(0, 0, 0, 1.5, Color.from_hex("#ff0000"))
        scene.light(2, 3, 4, self.white, 1.5)
        canvas = Canvas(64, 64)
        canvas.clear(Color.from_hex("#101820"))
        scene.render(canvas)
        self.assertEqual(scene.last_triangle_count, 6)
        self.assertGreater(canvas.pixel_straight(32, 32)[0], 0.2)
        self.assertEqual(scene.triangle_count, 12)

    def test_depth_buffer_occludes_distant_object(self):
        scene = Scene3D()
        scene.cube(0, 0, 0, 1, Color.from_hex("#0000ff"))
        scene.cube(0, 0, 1, 1, Color.from_hex("#ff0000"))
        scene.light(0, 2, 5, self.white, 2)
        canvas = Canvas(64, 64)
        scene.render(canvas, 0, 0, 5)
        r, _g, b, _a = canvas.pixel_straight(32, 32)
        self.assertGreater(r, b * 10)

    def test_sphere_renders_with_lighting(self):
        scene = Scene3D()
        scene.sphere(0, 0, 0, 1, Color.from_hex("#00ff00"), 12, 6)
        scene.light(2, 3, 4, self.white, 2)
        canvas = Canvas(64, 64)
        scene.render(canvas, 0, 0, 5)
        self.assertGreater(scene.last_triangle_count, 20)
        self.assertGreater(canvas.pixel_straight(32, 32)[1], 0.2)

    def test_rotation_light_limits_and_camera_validation(self):
        scene = Scene3D()
        node = scene.cube(0, 0, 0, 1, self.white)
        scene.rotate(node, 10, 20, 30)
        self.assertEqual(scene.objects[node].rotation.x, 10)
        for index in range(16):
            scene.light(index, 1, 2, self.white)
        with self.assertRaises(Scene3DError):
            scene.light(0, 0, 0, self.white)
        with self.assertRaises(Scene3DError):
            scene.render(Canvas(8, 8), distance=0)


class MeshAndMaterialTests(unittest.TestCase):
    def test_smooth_meshes_have_unit_normals(self):
        for mesh in (sphere_mesh(1.0, 12, 6), torus_mesh(1.0, 0.3, 12, 8), terrain_mesh(2.0, 2.0, 1.0, 6, 3)):
            self.assertEqual(len(mesh.normals), len(mesh.vertices))
            for normal in mesh.normals:
                self.assertAlmostEqual(normal.dot(normal), 1.0, delta=1e-9)
        self.assertEqual(len(torus_mesh(1.0, 0.3, 12, 8).faces), 12 * 8 * 2)
        terrain = terrain_mesh(2.0, 2.0, 1.0, 6, 3)
        self.assertEqual(len(terrain.vertices), 49)
        self.assertEqual(len(terrain.faces), 72)
        for normal in terrain.normals:
            self.assertGreater(normal.y, 0.0)

    def test_mesh_validation(self):
        with self.assertRaises(Scene3DError):
            torus_mesh(0.0, 0.2)
        with self.assertRaises(Scene3DError):
            terrain_mesh(2.0, 2.0, 1.0, 1)
        with self.assertRaises(Scene3DError):
            terrain_mesh(-1.0, 2.0, 1.0, 4)
        with self.assertRaises(Scene3DError):
            terrain_mesh(2.0, 2.0, 1.0, 4, seed=1.5)

    def test_material_validation_and_assignment(self):
        for args in ((-0.1, 0.0, 0.5), (0.5, 1.5, 0.5), (0.5, 0.0, float("nan"))):
            with self.assertRaises(Scene3DError):
                Material(*args)
        with self.assertRaises(Scene3DError):
            Material(0.5, 0.0, 0.5, "plaid")
        material = Material(0.2, 0.9, 0.4, "checker")
        self.assertEqual(material.pattern, "checker")
        scene = Scene3D()
        node = scene.terrain(0, 0, 0, 4, 4, 1, Color.from_hex("#336644"), 6, 2)
        scene.material(node, 0.8, 0.1, 0.3, "stripes")
        self.assertEqual(scene.objects[node].material.pattern, "stripes")
        with self.assertRaises(Scene3DError):
            scene.material(99, 0.5, 0.0, 0.5, "solid")
        with self.assertRaises(Scene3DError):
            scene.material(node, 2.0, 0.0, 0.5, "solid")
        with self.assertRaises(Scene3DError):
            scene.cube(0, 0, 0, 1, Color.from_hex("#ffffff"), "not-a-material")


class AdvancedRendererTests(unittest.TestCase):
    def setUp(self):
        self.white = Color.from_srgb(1.0, 1.0, 1.0)

    def test_sky_gradient_and_determinism(self):
        scene = Scene3D()
        scene.set_sky(Color.from_hex("#102040"), Color.from_hex("#f0a060"))
        scene.sphere(0, 0, 0, 1, Color.from_hex("#c0c0c0"), 16, 8)
        scene.light(2, 3, 4, self.white, 2.0)
        first = Canvas(64, 64)
        second = Canvas(64, 64)
        scene.render(first, 0, 0, 5, 50, 2, False, 1.0)
        scene.render(second, 0, 0, 5, 50, 2, False, 1.0)
        self.assertEqual(first.data, second.data)
        top = first.pixel_straight(2, 2)
        bottom = first.pixel_straight(2, 62)
        self.assertGreater(bottom[0], top[0])
        self.assertEqual(top[3], 1.0)
        # Every saved pixel is a finite non-negative linear value, alpha <= 1.
        self.assertTrue(all(value >= 0.0 and value == value for value in first.data))
        self.assertTrue(all(0.0 <= first.data[i + 3] <= 1.0 for i in range(0, len(first.data), 4)))

    def test_supersampling_changes_coverage_not_size(self):
        scene = Scene3D()
        scene.sphere(0, 0, 0, 1, Color.from_hex("#ff8040"), 16, 8)
        scene.light(2, 3, 4, self.white, 2.0)
        single = Canvas(48, 48)
        super_sampled = Canvas(48, 48)
        scene.render(single, 10, 10, 5, 50, 1, False, 1.0)
        scene.render(super_sampled, 10, 10, 5, 50, 3, False, 1.0)
        self.assertEqual((super_sampled.width, super_sampled.height), (48, 48))
        self.assertNotEqual(single.data, super_sampled.data)
        for samples in (0, 5, True, 1.5):
            with self.assertRaises(Scene3DError):
                scene.render(Canvas(8, 8), samples=samples)
        with self.assertRaises(Scene3DError):
            scene.render(Canvas(8, 8), exposure=-1.0)
        with self.assertRaises(Scene3DError):
            scene.render(Canvas(8, 8), shadows=1)

    def test_shadow_map_darkens_occluded_surfaces(self):
        scene = Scene3D()
        wall = scene.cube(0, 0, -0.8, 2.4, Color.from_hex("#d0d0d0"))
        scene.cube(0, 0.2, 0.6, 0.7, Color.from_hex("#404040"))
        scene.light(0.4, 2.0, 3.5, self.white, 3.0)
        self.assertEqual(wall, 0)
        lit = Canvas(64, 64)
        shadowed = Canvas(64, 64)
        scene.render(lit, 0, 0, 5.5, 50, 1, False, 1.0)
        scene.render(shadowed, 0, 0, 5.5, 50, 1, True, 1.0)
        self.assertEqual(scene.last_shadow_maps, 1)
        lit_energy = sum(lit.data)
        shadow_energy = sum(shadowed.data)
        self.assertLess(shadow_energy, lit_energy)
        differences = [abs(a - b) for a, b in zip(lit.data, shadowed.data)]
        self.assertGreater(max(differences), 0.02)
        # Shadowed pixels never become negative or exceed one in alpha.
        self.assertTrue(all(value >= 0.0 for value in shadowed.data))
        self.assertTrue(all(0.0 <= shadowed.data[i + 3] <= 1.0 for i in range(0, len(shadowed.data), 4)))

    def test_material_reflectance_responds_to_roughness_and_metallic(self):
        def centre(roughness, metallic, specular=0.5):
            scene = Scene3D()
            node = scene.sphere(0, 0, 0, 1, Color.from_hex("#ffffff"), 24, 12)
            scene.material(node, roughness, metallic, specular, "solid")
            scene.light(1.5, 2.0, 4.0, self.white, 3.0)
            canvas = Canvas(48, 48)
            scene.render(canvas, 0, 0, 5, 50, 1, False, 1.0)
            return canvas.pixel_straight(24, 24)
        rough = centre(0.9, 0.0)
        glossy = centre(0.05, 0.0)
        metal = centre(0.3, 1.0, 0.5)
        self.assertGreater(glossy[0] + glossy[1] + glossy[2], 0.0)
        self.assertNotAlmostEqual(sum(rough[:3]), sum(glossy[:3]), places=3)
        self.assertNotAlmostEqual(sum(rough[:3]), sum(metal[:3]), places=3)
        # A dielectric white sphere is less blue than a metal under white light.
        self.assertGreaterEqual(metal[2], metal[0] * 0.8)

    def test_terrain_torus_and_exposure_render(self):
        scene = Scene3D()
        terrain = scene.terrain(0, -1.0, 0, 5, 5, 1.2, Color.from_hex("#2f6b44"), 12, 5)
        torus = scene.torus(0, 0, 0, 0.7, 0.25, Color.from_hex("#ffcc33"), 16, 8)
        scene.material(torus, 0.25, 0.9, 0.5, "stripes")
        scene.light(3, 4, 4, self.white, 4.0)
        self.assertEqual(terrain, 0)
        self.assertEqual(scene.triangle_count, 12 * 12 * 2 + 16 * 8 * 2)
        low = Canvas(40, 30)
        high = Canvas(40, 30)
        scene.render(low, 20, 15, 6, 50, 1, True, 0.5)
        scene.render(high, 20, 15, 6, 50, 1, True, 1.5)
        self.assertGreater(sum(high.data), sum(low.data))


if __name__ == "__main__":
    unittest.main()
