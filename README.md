# ARMSX2 Extended

An Android ARM64 build based on ARMSX2, with 128 MB EE RAM support for NCAA NEXT,
Legacy/Current texture replacement methods, per-game settings and purple branding.

## 0.2.7

Corrects Legacy replacement-texture opacity and asynchronous alpha metadata,
including the dark title, uniform numbers, logos and controller colors reported
with NCAA NEXT packs. The old size-based atlas alpha conversion is disabled;
texture pixels, alpha tests and stored alpha remain unchanged.

Includes the tested perf-test1 palette/pipeline lookup efficiencies and per-frame
VMA update. The experimental Turnip feedback path from perf-test2 is excluded
following slower device feedback. Existing settings and 128 MB support remain.

[Download 0.2.7](https://github.com/antdroidx/ARMSX2-EXTENDED-ANDROID/releases/tag/v0.2.7)
and see the [release notes](RELEASE_NOTES_0.2.7.md). VersionCode 128131 updates over
0.2.6 and all 0.2.7 test builds using the existing production package/certificate.

## 0.2.7-perf-test1 (experimental)

Retains alpha-test3's color compatibility and adds two upstream GS efficiencies:
last-palette/TFX-pipeline lookup caches and one VMA frame-index update per present.
VersionCode 128129. No device FPS gain is claimed yet. See the
[upstream comparison and acceptance plan](UPSTREAM_PERFORMANCE.md).

## 0.2.7-alpha-test3 (experimental)

Based on release 0.2.6, versionCode 128128. Repairs stale alpha-range metadata
when asynchronous texture replacements update existing cached sources. Applies
to every game, texture size and supported replacement format; pixels are unchanged.
The former size-based NCAA atlas alpha conversion is disabled. Test3 adds
[Legacy replacement opacity compatibility](LEGACY_OPACITY.md) in Vulkan/OpenGL,
bounding the colour interpolation factor for standard source-alpha blending.
Texture pixels, alpha-test inputs and stored alpha are unchanged. The selection
depends on Legacy mode, replacement status and draw state, with no game/size lists.
Test1 and Test2 did not resolve the reported Odin 3 Portal colour problems.

See the [investigation and device comparison plan](ALPHA_RENDERING_INVESTIGATION.md).
This is a test build; correct alpha across all scenes has not yet been established.
The package and production signing certificate match the existing Extended app.

## 0.2.5-RC4

RC4 follows the tested RC4-test6 candidate. See [release notes](RELEASE_NOTES_RC4.md)
for changes and compatibility information. The new version code is 128124, above
test6 (128123). The existing Extended package and production certificate allow
updates over RC2/RC3 and RC4 tests without removing settings or saves.

### Changes

- Persistent texture filename index for faster repeat boots, with manual refresh.
- Reduced texture-cache, upload-queue and pixel-conversion overhead.
- ARM64 VIF copy efficiencies and corrected skip-range handling.
- Selectable EE fast memory enabled by default with 128 MB mapping and fallback fixes.
- Fewer redundant Vulkan upload transitions and identical fallback copies.
- Bounded retry work for rejected Android audio-affinity requests.
- NCAA 06 / NEXT (SLUS-21214) defaults: mipmapping Off, bilinear PS2, trilinear PS2,
  retaining the existing VU clamp fix and per-game overrides.
- GS Multi-Threading Off for fresh defaults/presets; saved choices are preserved.

### Performance and known issues

Testers report working gameplay and faster repeat boots. Fast memory reduced
reported EE load; no consistent FPS gain from the latest Vulkan changes was
established. Device, driver, game and settings affect results. OpenGL code was
unchanged by the latest Vulkan efficiencies.

The NCAA NEXT Press Start artwork can still appear too dark. If Fastmem causes
problems in a game, turn it Off and restart the game.

## Build and validation

Run **Full ARMSX2 NCAA NEXT Native Build** with `enhancements=cpu-audio`.
`experimental_fastmem` retains its historical input name and defaults to true,
matching test6. Saved/per-game Fastmem Off choices remain respected. Set the
workflow input false only for a separate diagnostic soft-memory build. Use `validate_only=true` for source
and native checks without compiling an APK. Signing uses encrypted repository
secrets; signing material is not included in the source or release downloads.

Pinned upstream: SgtBilko76/ARMSX2-3D at
`f4904cb5e3b322178e3815683e221f3ab9354d2e`. The workflow applies Extended changes
to that source, including complete 128 MB recompiler LUT/snapshot/mirror spans.

Tests include production-body differential checks, ASan/UBSan, ARM64 compilation,
VIXL instruction simulation, Android builds, signing, Settings bytecode and DEX
audits. Host/simulator checks do not replace physical-device gameplay testing.

Implementation notes: [core efficiencies](CORE_EFFICIENCY.md),
[fast memory](FASTMEM_128.md), [Vulkan transfers](VULKAN_TRANSFERS.md),
[NCAA filtering](NCAA_FILTERING_AND_SAMPLERS.md), [texture streaming](TEXTURE_STREAMING.md),
and [versioning](VERSIONING.md). Earlier investigation records remain in
[DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md).
