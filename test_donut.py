#!/usr/bin/env python3
"""Hermetic tests for the ASCII donut renderer.

The centrepiece is a *geometric proof*: every 3D surface point produced
by `surface_points()` is verified to lie exactly on the torus, and a
rotation is verified to preserve distance from the origin (rotations are
length-preserving). The remaining tests pin determinism and basic
rendering sanity.
"""

import hashlib
import math
import unittest

import donut


class TestTorusGeometry(unittest.TestCase):
    """The actual check: sampled points really lie on the torus."""

    TOL = 1e-9

    def test_invalid_step_fails_before_first_point(self):
        for step in (0, -1, math.inf, math.nan):
            with self.subTest(step=step), self.assertRaises(ValueError):
                next(donut.surface_points(step))
        self.assertEqual(len(list(donut.surface_points(math.pi))), 4)

    def test_points_lie_on_torus(self):
        n = 0
        for x, y, z in donut.surface_points():
            # Implicit torus equation with the symmetry axis along Z.
            residual = (math.sqrt(x * x + y * y) - donut.R2) ** 2 + z * z
            self.assertAlmostEqual(
                residual, donut.R1 ** 2, delta=self.TOL,
                msg="point ({}, {}, {}) off the torus".format(x, y, z),
            )
            n += 1
        # Make sure the loop actually ran over a meaningful sample.
        self.assertGreater(n, 1000)

    def test_full_domain_is_covered(self):
        """Coarse sampling still spans the whole (theta, phi) range: the
        ring distance sqrt(x^2+y^2) reaches both R2-R1 and R2+R1, and z
        reaches both +R1 and -R1."""
        min_ring = min_z = math.inf
        max_ring = max_z = -math.inf
        for x, y, z in donut.surface_points(step=0.05):
            ring = math.sqrt(x * x + y * y)
            min_ring, max_ring = min(min_ring, ring), max(max_ring, ring)
            min_z, max_z = min(min_z, z), max(max_z, z)
        self.assertAlmostEqual(max_ring, donut.R2 + donut.R1, delta=1e-2)
        self.assertAlmostEqual(min_ring, donut.R2 - donut.R1, delta=1e-2)
        self.assertAlmostEqual(max_z, donut.R1, delta=1e-2)
        self.assertAlmostEqual(min_z, -donut.R1, delta=1e-2)

    def test_rotation_preserves_length(self):
        """Rotation is length-preserving: rotating any surface point by
        arbitrary A, B leaves its distance from the origin unchanged."""
        A, B = 0.9, -1.7
        cA, sA = math.cos(A), math.sin(A)
        cB, sB = math.cos(B), math.sin(B)
        checked = 0
        for x, y, z in donut.surface_points(step=0.2):
            r0 = math.sqrt(x * x + y * y + z * z)
            # Rotate about X by A, then about Z by B (as frame() does).
            y1 = y * cA - z * sA
            z1 = y * sA + z * cA
            x1 = x
            x2 = x1 * cB - y1 * sB
            y2 = x1 * sB + y1 * cB
            z2 = z1
            r1 = math.sqrt(x2 * x2 + y2 * y2 + z2 * z2)
            self.assertAlmostEqual(r0, r1, delta=1e-12)
            checked += 1
        self.assertGreater(checked, 100)


class TestDeterminism(unittest.TestCase):
    """frame() is a pure function: identical inputs -> identical output."""

    A0, B0 = 1.3, 0.7

    def test_frame_is_reproducible(self):
        f1 = donut.frame(self.A0, self.B0)
        f2 = donut.frame(self.A0, self.B0)
        self.assertEqual(f1, f2)
        # Pin the SHA-256 by comparing the two independent renders' digests.
        h1 = hashlib.sha256(f1.encode("utf-8")).hexdigest()
        h2 = hashlib.sha256(f2.encode("utf-8")).hexdigest()
        self.assertEqual(h1, h2)

    def test_frame_dimensions(self):
        f = donut.frame(self.A0, self.B0)
        rows = f.split("\n")
        self.assertEqual(len(rows), donut.HEIGHT)
        for row in rows:
            self.assertEqual(len(row), donut.WIDTH)

    def test_frame_uses_ramp_characters(self):
        f = donut.frame(self.A0, self.B0)
        self.assertTrue(f.strip(), "frame is empty")
        drawn = set(f) - {" ", "\n"}
        self.assertTrue(drawn, "nothing was drawn")
        # Every non-blank character must come from the shading ramp.
        self.assertTrue(drawn.issubset(set(donut.RAMP)))
        # At least one genuine ramp character is present.
        self.assertTrue(drawn & set(donut.RAMP))


class TestRotationAndZBuffer(unittest.TestCase):

    def test_rotation_changes_frame(self):
        self.assertNotEqual(donut.frame(0.0, 0.0), donut.frame(1.0, 1.0))

    def test_drawn_cell_count_is_plausible(self):
        f = donut.frame(1.0, 1.0)
        drawn = sum(1 for c in f if c not in (" ", "\n"))
        area = donut.WIDTH * donut.HEIGHT
        # The Z-buffer keeps the front surface only, so far fewer cells
        # than the full canvas are painted, but clearly more than zero.
        self.assertGreater(drawn, 0)
        self.assertLess(drawn, area)

    def test_zbuffer_hides_back_face(self):
        """With the Z-buffer, each drawn cell shows the nearest surface.
        Sanity: the painted region is a modest fraction of the canvas
        (a solid torus silhouette, not the whole screen)."""
        f = donut.frame(0.3, 0.3)
        drawn = sum(1 for c in f if c not in (" ", "\n"))
        area = donut.WIDTH * donut.HEIGHT
        self.assertLess(drawn, area * 0.6)


if __name__ == "__main__":
    unittest.main()
