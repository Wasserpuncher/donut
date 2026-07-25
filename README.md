# donut

The famous **rotating ASCII donut** — a torus rendered as spinning
ASCII art in the terminal, in pure Python (standard library only, just
`math`). It uses a Z-buffer for hidden-surface removal and a fixed light
direction for brightness shading with the classic ramp `.,-~:;=!*#$@`.

```
                                            !!!!!!!
                                        =;;;===!!!!!!!
                                      ;:~~~:;;==!!!!!!!=
                                    ;:~~~,-~:;===!!!!!!==
                                  ;;:~-,,.,:;;==!!!!!!===;
                                 =;;:~,...~;;====!!!=====;
                               ~====:-,..~:;;===========;;~
                              :=!!!!=:-.~:;============;;:~
                              =!!!!!=;~:;;;==========;;;;:
                             ;=!!!==;:;;;;========;;;;;;:~
                             ;===;;;;;;;;;=;;=;;;;;;;;::~,
                             ;;;;;;;;;;;;;;;;;;;;;;;::~~-
                             :;;;;;;;;;;;;;;;;;;;::::~~-
                             ~~::::;::;;;;:;::::::~~~-,
                             -~~:::::::::::::::~~~--,
                              ,-~~~:~::~:~~~~~~--,.
                                ,------~-----,,.
                                   ....,....
```

## Run it

```sh
python donut.py
```

This clears the screen and animates the donut in a loop with a small
pause between frames. Press `Ctrl-C` to stop. Requires Python 3 — no
third-party packages.

## How it works

The torus has its symmetry axis along the Z axis and is parameterised by
two angles:

- `theta` — around the tube cross-section (tube radius `R1 = 1`)
- `phi` — around the central axis (center radius `R2 = 2`)

```
x = (R2 + R1*cos(theta)) * cos(phi)
y = (R2 + R1*cos(theta)) * sin(phi)
z =  R1*sin(theta)
```

`surface_points()` yields these un-rotated `(x, y, z)` points.
`frame(A, B)` rotates every point about the X axis by `A` and about the
Z axis by `B`, projects it onto an 80×24 character canvas, keeps the
nearest surface with a Z-buffer, and shades each visible cell by the dot
product of the (rotated) surface normal with a fixed light direction.

## The geometric self-check

The tests do **not** merely check that the output "looks nice". They
prove the geometry:

- **On the torus.** Every point from `surface_points()` is verified to
  satisfy the implicit torus equation
  `(sqrt(x*x + y*y) - R2)**2 + z*z == R1**2` to within `1e-9`, across the
  full `(theta, phi)` domain.
- **Domain coverage.** The sampled ring distance `sqrt(x*x + y*y)`
  reaches both `R2-R1` and `R2+R1`, and `z` reaches both `+R1` and
  `-R1`, so the whole surface is covered — not just a slice.
- **Rotation preserves length.** Rotating any surface point by arbitrary
  angles leaves its distance from the origin unchanged (rotations are
  length-preserving isometries).
- **Determinism / regression.** `frame(A, B)` is a pure function:
  identical inputs give byte-identical output, confirmed via SHA-256 of
  two independent renders. Canvas dimensions are exactly 80×24 and every
  non-blank character comes from the shading ramp.
- **Rotation & Z-buffer sanity.** `frame(0, 0) != frame(1, 1)` (it
  really turns), and the painted cell count is `> 0` and well below the
  full canvas area (the Z-buffer keeps only the front surface).

## Run the tests

```sh
python -m unittest -v
```

## What it does NOT do

- **ASCII only.** Output is monospaced text characters — no color, no
  pixels, no Unicode half-blocks.
- **One shape.** It renders a single torus. There is no scene, no
  multiple objects, no camera controls.
- **Fixed light.** A single hard-coded directional light. No shadows,
  no ambient/specular terms, no physically based rendering (PBR).
- **Not a 3D engine.** No meshes, no materials, no textures, no
  transform/scene graph — just point sampling, two rotations, a
  perspective divide, and a Z-buffer.
- **Fixed canvas.** The 80×24 size and projection constants are
  compile-time constants; there is no auto-fit to your terminal size.
- **Blocking animation.** `python donut.py` runs until `Ctrl-C`; there
  are no CLI flags for speed, size, or frame count.

## License

MIT — see [LICENSE](LICENSE).
