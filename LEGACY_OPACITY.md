# Legacy replacement opacity experiment (alpha-test3)

Tests 1 and 2 did not resolve the user's colour faults on the Odin 3 Portal with
Vulkan/Turnip, at Basic or Maximum blending. Test2 omitted the old size-based atlas
conversion. The title becomes briefly correct after START; numbers are dark instead
of red, logos vary with the background, and the white Xbox controller is purple.

## Evidence from the connected device

Captured GS dumps and screenshots of the dark title, team selection, USC uniform
preview and controller selection. The raw captures and pack assets remain local;
they are not committed to this repository. Device: Adreno 830, PurpleVK/Turnip
27.0.0-devel (git-4679de8e41), app 0.2.7-alpha-test2 (128127), Legacy mode, async
replacements enabled, Maximum blending. No rendering settings were changed during
capture. Screens were paused/resumed using the built-in GS dump action.

The title and controller draw both use `(Cs - Cd) * As + Cd`. The title's original
256-entry 32-bit palette has alpha 128 throughout. Its initial replacement image
has alpha 196..255. The original controller palette ranges from 0..128; the white
controller PNG ranges from 0..255. Both captured draws supply vertex alpha 127
with texture modulation, producing alpha 253 when replacement alpha is 255.

The GS blend multiplier is then `253/128`, or 1.9765625. Consequently the destination
term is negative. For a white controller texel modulated to RGB (239,233,219) over
a yellow (255,255,0) destination, the equation yields (223,211,432.9), clipping blue
to 255. This explains a route to the observed purple tint. Over a light background,
dark source channels can instead become negative and clip to black. This is a
specific, measurable compatibility mechanism; visual acceptance of the proposed
renderer change remains pending.

## Proposed change

Bound the interpolation multiplier to one for conventional opacity in explicitly
selected Legacy replacement mode. This is compatibility behaviour for legacy packs,
not a claim that all PS2 blend factors should be bounded: the GS can legitimately
use alpha above 128 for other effects.

The draw must be a replacement, use texture alpha, enable blending, and use exactly
`(Cs - Cd) * As + Cd` with colour clamping enabled. AA1, PABE and shuffles are
excluded. Current mode, original textures, unblended body draws, additive blends,
destination-alpha blends and fixed-factor blends retain their existing behaviour.
No serial, filename list, pixel-storage format or texture dimension selects it.

Only the colour interpolation factor is bounded. Sampled pixels, texture alpha,
alpha-test inputs and alpha written to the framebuffer remain intact. Thus a body
draw already using vertex alpha 64 does not acquire a second alpha reduction.
Both Vulkan and OpenGL shaders implement the same scalar helper. The CPU forces
the full shader blending path for selected draws, so hardware/mixed optimisation
does not reintroduce an unbounded factor. This also handles source alpha folded
to an AFIX constant by the existing optimiser. The selector bit is appended in
unused space, preserving existing selector field positions when it is zero.

The old atlas conversion remains disabled. The final build guard still requires
the replacement loader to match pinned upstream.

## Verification and remaining limits

The harness compiles the actual production eligibility function and both identical
GLSL scalar helpers (adapted only to use C++ `std::min`). It checks every A/B/C/D
combination, the excluded draw states, all texture-alpha bytes across multiple
vertex alphas and source/destination colours against an independent convex
interpolation reference, and the captured controller example.

The source patch applies to all six pinned renderer/backend/shader files. These
checks establish policy and scalar arithmetic, not complete GPU output. APK and
on-device tests remain required. Shader blending can cost additional destination
copies, especially on drivers without ordered framebuffer reads; overlapping
primitives and low-alpha edges require acceptance testing. Check menus, title,
logos, numbers, bodies, gear, fades, effects and Basic/Maximum blending. Stable
release defaults should not change until those checks pass.

This experiment couples opacity compatibility to the existing Legacy replacement
selection. A separate setting may be appropriate before promoting it for packs
that use legacy filenames but intentionally depend on GS factors above one.
