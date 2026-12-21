# Alpha rendering investigation

Scope: correct rendering of all textures and scenes, including original textures,
replacements, uniforms, numbers, menus, fades and framebuffer effects. Reported
device: Odin 3 Portal, Vulkan. The NEXT 27 title artwork is one reproduction,
not the boundary of the problem. No device was connected during this investigation.

## Device result and standalone comparison

Test2 also failed on the connected Odin 3 Portal with custom Turnip, at Basic and
Maximum blending. The user reports a dark START screen that briefly becomes
correct after START, wrong number colours, background-dependent logos and a purple
controller graphic. Four native GS dump/screenshot captures were collected using
the existing app, with no diagnostic rendering modifications. The packet and pack
alpha evidence motivates the [Legacy opacity experiment](LEGACY_OPACITY.md).

The user reports that 0.2.7-alpha-test1 remains dark on the Odin 3 Portal using
Vulkan, including Maximum blending after restarting the game. That build retained
the old size-based atlas alpha conversion alongside the metadata repair. The
combined change did not resolve the reported darkness; neither the metadata defect
nor a blending-accuracy setting has been established as its cause.

Test2 (versionCode 128127) retains the metadata repair and omits
`patch_atlas_alpha.py`. The final source check compares `LoadReplacementTexture`
with pinned upstream and rejects the atlas conversion markers. This isolates the
repair from the old workaround. It does not introduce another brightness or alpha
correction. Compare numbers/logos and player/gear opacity as well as the dark screen.

## Confirmed findings

1. `scripts/patch_atlas_alpha.py` is an asset heuristic, not a renderer repair.
   It scales alpha by 128/255 only for NCAA legacy, unregioned, square PSMT4 keys
   with original dimensions of 128 or 256. These are the dimensions encoded in
   the replacement key, not necessarily the replacement image dimensions. There
   is no evidence that alpha faults are limited to that category.
2. The pinned ARMSX2 source has a cache coherence defect affecting asynchronous
   replacements of any game, size or supported image format. In
   `GSTextureCache::InjectHashCacheTexture`, the hash entry receives the new
   `alpha_minmax`, but `SourceMap::SwapTexture` updates only `m_texture` for live
   sources. Their copied `m_alpha_minmax` and `m_valid_alpha_minmax` stay stale.
   A freshly created source copies the replacement's range, so the two paths
   can disagree. `GSRendererHW` consumes this range in `CalcAlphaMinMax` and
   reevaluates alpha-test decisions; blending also uses the resulting range.
   This establishes a defect, not its responsibility for the reported darkness.
3. PCSX2 v1.7.4029 loads replacement pixels without computing replacement alpha
   bounds. Its `GSState::CalcAlphaMinMax()` derives indexed alpha bounds from
   the original CLUT; direct 32-bit sources use a broad range. ARMSX2 computes
   replacement bounds and feeds them into the renderer after texture lookup.
   Restoring the old filename/hash algorithm does not restore that behavior.
   Incorrectly authored replacement alpha or an optimization bug can therefore
   manifest differently even when the same filenames load successfully.
4. Both inspected Vulkan shaders perform texture modulation using division by
   128 and construct source blend factors using alpha/128. ARMSX2 also has
   render-target alpha scaling, mixed hardware/shader blending and mobile driver
   feature policies. This is not evidence of a missing universal PNG divide-by-two.

## First repair in this change

`patch_replacement_alpha_tracking.py` extends `SourceMap::SwapTexture` so all
matching live sources receive the replacement alpha bounds and validity along
with the texture pointer. The injection call passes the same bounds it stores
in the hash entry. No pixels are converted. Source/header/call-site drift is
rejected before writing either file. The native workflow applies the repair.

The production-function harness covers opaque-to-transparent range changes,
narrowing and widening, alpha above 128, multiple sources sharing a texture,
unrelated sources, previously unknown ranges, repeated swaps and an empty map.
It is compiled and executed by the workflow verifier.

Local validation: applied to the pinned upstream source; the generated production
function compiled with MSVC C++17 `/W4 /WX` and passed the harness. The same
harness rejects the old pointer-only behavior. The patched function also compiled
for Android ARM64 using the installed NDK. Python tests passed (14 passed,
2 existing compiler-dependent tests skipped). Test1 subsequently passed full
GitHub Actions APK compilation, signing and DEX audits, plus independent downloaded
APK verification. The user's physical-device result is recorded above. This change
is not a universal visual fix claim.

## Remaining investigation and acceptance

Keep the original pack bytes available. Run comparisons at the same scene and
game state, restarting between settings changes. Record APK/version, driver,
blending accuracy, replacement mode and async loading. Use identical pack files
and the exact PCSX2 build/settings for desktop comparisons.

| Comparison | What it distinguishes |
| --- | --- |
| Replacements off vs on | Original rendering vs replacement-dependent faults; artwork differs |
| Async off vs on, cold and repeat visits | Source creation vs async-injection metadata |
| Vulkan Basic vs Maximum blending | Dependence on hardware/mixed blending approximations |
| Vulkan vs OpenGL, with the same pack | Backend/driver-specific behavior |
| PCSX2 1.7.4029 vs ARMSX2, same pack and scene | Old alpha analysis and rendering behavior vs the newer pipeline |

Maximum blending still runs on the GPU and is a diagnostic comparison, not proof
of correct rendering. Driver feedback limitations and overlapping draws can still
matter. A desktop software-renderer reference can validate original game output;
first verify replacement support before treating any renderer as a pack reference.

If the fault remains with synchronous loading, the cache repair cannot explain
it alone. Capture a GS dump where supported and identify the first incorrect draw,
including the loaded replacement key and alpha distribution; TEX0 TCC/TFX;
vertex alpha; TEXA; ALPHA A/B/C/D/FIX; PABE; alpha test; framebuffer format/mask;
destination alpha range/scaling; selected shader/hardware blend; and device
feedback/dual-source capabilities. Compare actual pixel results rather than
assuming a suspicious alpha range establishes the cause. Retain both an affected
scene and an unaffected uniform/gear scene when testing a proposed correction.

The durable renderer correction should select a mathematically valid blend path
from draw state and actual GPU capabilities, including a correct destination-read
fallback when needed. Optimizations must preserve alpha tests, destination alpha,
overlapping primitives and values above 128. A conventional PNG opacity of 255
and a GS blend factor of 255 are not interchangeable descriptions. Arbitrary packs
cannot have their intended alpha convention inferred reliably from dimensions,
file format, or maximum alpha alone; a deliberately different convention needs
explicit pack metadata or a documented compatibility mode.

Test2 disables the atlas heuristic specifically for an experimental comparison.
Acceptance still requires correct numbers/logos as well as bodies/gear, menus,
fades and effects before changing a stable release. Test another game and a
current-format pack too; a general fix must not depend on the NCAA serial or
the Legacy filename mode.

## Source references

- [Pinned ARMSX2 cache](https://github.com/SgtBilko76/ARMSX2-3D/blob/f4904cb5e3b322178e3815683e221f3ab9354d2e/pcsx2/GS/Renderers/HW/GSTextureCache.cpp): `CreateSource`, `InjectHashCacheTexture`, `SourceMap::SwapTexture`.
- [Pinned ARMSX2 renderer](https://github.com/SgtBilko76/ARMSX2-3D/blob/f4904cb5e3b322178e3815683e221f3ab9354d2e/pcsx2/GS/Renderers/HW/GSRendererHW.cpp): source alpha reevaluation, `DetermineAlphaScaling`, `EmulateBlending`.
- [PCSX2 1.7.4029 alpha analysis](https://github.com/PCSX2/pcsx2/blob/v1.7.4029/pcsx2/GS/GSState.cpp): `CalcAlphaMinMax`.
- [PCSX2 1.7.4029 replacement loader](https://github.com/PCSX2/pcsx2/blob/v1.7.4029/pcsx2/GS/Renderers/HW/GSTextureReplacements.cpp): `LoadReplacementTexture`.
- [PCSX2 1.7.4029 shader](https://github.com/PCSX2/pcsx2/blob/v1.7.4029/bin/resources/shaders/vulkan/tfx.glsl) and [ARMSX2 shader](https://github.com/SgtBilko76/ARMSX2-3D/blob/f4904cb5e3b322178e3815683e221f3ab9354d2e/bin/resources/shaders/vulkan/tfx.glsl): modulation, alpha blend factors, output alpha.
- [NCAA setup guidance](https://www.ncaanext.com/p/pcsx2-set-up.html) explicitly identifies v1.7.4029 as the upper bound for its older compatible PCSX2 builds. This supports using that tag as the initial comparison, not assuming every 1.7 release behaves identically.
