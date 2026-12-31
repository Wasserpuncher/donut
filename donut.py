#!/usr/bin/env python3
"""Rotating ASCII donut (torus) renderer -- pure Python stdlib.

The classic spinning-donut demo: a torus is sampled as a cloud of 3D
surface points, rotated by two angles (A, B), projected onto a fixed
character canvas with a Z-buffer, and shaded with a fixed light
direction using the brightness ramp ".,-~:;=!*#$@".

Only the standard library `math` module is used.

Geometry convention
-------------------
The *un-rotated* torus has its symmetry axis along the Z axis. A point
is parameterised by two angles:

    theta  -- around the tube cross-section (tube radius R1)
    phi    -- around the central axis        (center radius R2)

    x = (R2 + R1*cos(theta)) * cos(phi)
    y = (R2 + R1*cos(theta)) * sin(phi)
    z =  R1*sin(theta)

Every such point satisfies the implicit torus equation exactly:

    (sqrt(x*x + y*y) - R2)**2 + z*z == R1**2

`surface_points()` exposes these un-rotated points so the geometry can
be proven correct by a test, independently of any rendering.
"""

import math
import sys
import time

# --- Torus geometry -------------------------------------------------------
R1 = 1.0  # tube radius   (Roehre)
R2 = 2.0  # center radius  (Mitte)

# --- Canvas ---------------------------------------------------------------
WIDTH = 80
HEIGHT = 24

# --- Projection -----------------------------------------------------------
K2 = 5.0                       # viewer distance from the torus center
# K1 scales the projection so the torus comfortably fills the canvas.
# The y-scale is halved to compensate for the ~2:1 aspect ratio of
# terminal character cells (a cell is about twice as tall as it is wide).
K1 = 25.0

# --- Shading --------------------------------------------------------------
RAMP = ".,-~:;=!*#$@"          # dark -> bright, 12 levels
# Fixed light direction (normalised), pointing up-and-toward the viewer.
_LIGHT = (0.0, 1.0, -1.0)
_LN = math.sqrt(sum(c * c for c in _LIGHT))
LIGHT = tuple(c / _LN for c in _LIGHT)

# --- Sampling density -----------------------------------------------------
THETA_STEP = 0.07              # around the tube
PHI_STEP = 0.02                # around the central axis


def _torus_points(step_theta=THETA_STEP, step_phi=PHI_STEP):
    """Yield (x, y, z, nx, ny, nz): un-rotated surface points and their
    outward unit normals, covering the full (theta, phi) domain."""
    if not all(math.isfinite(step) and step > 0 for step in (step_theta, step_phi)):
        raise ValueError("sampling steps must be positive and finite")
    theta = 0.0
    while theta < 2.0 * math.pi:
        ct, st = math.cos(theta), math.sin(theta)
        phi = 0.0
        while phi < 2.0 * math.pi:
            cp, sp = math.cos(phi), math.sin(phi)
            ring = R2 + R1 * ct          # distance from Z axis
            x = ring * cp
            y = ring * sp
            z = R1 * st
            # Outward unit normal: (point - tube-center) / R1
            nx = ct * cp
            ny = ct * sp
            nz = st
            yield (x, y, z, nx, ny, nz)
            phi += step_phi
        theta += step_theta


def surface_points(step=None):
    """Yield (x, y, z) un-rotated 3D points on the torus surface.

    Every yielded point satisfies the torus equation
    ``(sqrt(x*x + y*y) - R2)**2 + z*z == R1**2`` to machine precision.

    `step` (if given) sets both the theta and phi sampling steps.
    """
    if step is None:
        for x, y, z, _, _, _ in _torus_points():
            yield (x, y, z)
    else:
        for x, y, z, _, _, _ in _torus_points(step, step):
            yield (x, y, z)


def frame(A: float, B: float) -> str:
    """Render one frame of the torus rotated by angles A and B.

    A rotates about the X axis, B rotates about the Z axis. Returns a
    string of HEIGHT lines each WIDTH characters wide (newline-joined,
    no trailing newline).
    """
    cA, sA = math.cos(A), math.sin(A)
    cB, sB = math.cos(B), math.sin(B)

    chars = [" "] * (WIDTH * HEIGHT)
    zbuf = [0.0] * (WIDTH * HEIGHT)   # stores 1/z_view; larger = closer

    cx = WIDTH / 2.0
    cy = HEIGHT / 2.0

    for x, y, z, nx, ny, nz in _torus_points():
        # Rotate point about X axis by A, then about Z axis by B.
        # --- X-axis rotation ---
        y1 = y * cA - z * sA
        z1 = y * sA + z * cA
        x1 = x
        # --- Z-axis rotation ---
        x2 = x1 * cB - y1 * sB
        y2 = x1 * sB + y1 * cB
        z2 = z1

        z_view = z2 + K2
        if z_view <= 0.0:
            continue
        ooz = 1.0 / z_view

        xp = int(cx + K1 * ooz * x2)
        yp = int(cy - 0.5 * K1 * ooz * y2)
        if not (0 <= xp < WIDTH and 0 <= yp < HEIGHT):
            continue

        # Rotate the normal the same way, then dot with the light.
        m1y = ny * cA - nz * sA
        m1z = ny * sA + nz * cA
        m1x = nx
        m2x = m1x * cB - m1y * sB
        m2y = m1x * sB + m1y * cB
        m2z = m1z
        lum = m2x * LIGHT[0] + m2y * LIGHT[1] + m2z * LIGHT[2]

        idx = yp * WIDTH + xp
        if ooz > zbuf[idx]:
            zbuf[idx] = ooz
            if lum <= 0.0:
                ci = 0
            else:
                ci = int(lum * (len(RAMP) - 1) / _LN)
                if ci >= len(RAMP):
                    ci = len(RAMP) - 1
            chars[idx] = RAMP[ci]

    rows = ["".join(chars[r * WIDTH:(r + 1) * WIDTH]) for r in range(HEIGHT)]
    return "\n".join(rows)


def animate():
    """Animate the torus in the terminal until interrupted."""
    A = 0.0
    B = 0.0
    try:
        # Clear screen once.
        sys.stdout.write("\x1b[2J")
        while True:
            # Move cursor home, then draw.
            sys.stdout.write("\x1b[H")
            sys.stdout.write(frame(A, B))
            sys.stdout.flush()
            A += 0.07
            B += 0.03
            time.sleep(0.03)
    except KeyboardInterrupt:
        sys.stdout.write("\x1b[2J\x1b[H")
        sys.stdout.flush()
    except BrokenPipeError:
        # Output was piped into a consumer that closed early (e.g. `head`).
        pass


if __name__ == "__main__":
    animate()
