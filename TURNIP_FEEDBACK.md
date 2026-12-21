# Turnip feedback experiment: perf-test2

The user reports perf-test1 works, textures remain correct, and 3x may be slightly
faster; no controlled speed comparison has established the gain. Perf-test2 keeps
that build's changes and adds the next upstream graphics path on a separate branch,
`codex/upstream-feedback-test2`.

Latest device feedback: perf-test2 seems unchanged or possibly slower than
perf-test1. This is a preliminary subjective result, without matched timings or
the new route's startup log. No NEXT speedup is established; keep perf-test1 as
the baseline and do not promote the feedback experiment on this evidence.
For the next comparison, disable Hardware AA1 in both runs, then compare Texture
Barriers Auto versus Off in the same warmed, uncapped scene, restarting the game
after each setting change. This controls the AA1 capability difference described
below. The startup log is needed to distinguish dynamic declaration from the
potentially slower pipeline-flag fallback.

## Upstream source and scope

Backport/adaptation of ARMSX2
[170ba0058beb](https://github.com/ARMSX2/ARMSX2/commit/170ba0058beb1c4a8e0a38ea445ef7db83c9992a)
and its supporting declared-loop machinery, inspected at that commit. The two
policy headers in `patches/upstream-feedback` are copied unchanged from that tree:
`GSSelfReadRoadPolicy.h` and `GSDynamicFeedbackLoopPolicy.h`. They retain upstream
copyright/license and assertions. `GSExtendedFeedbackPolicy.h` adapts the driver
predicate to our older profile interface; unused measurement arms and driver-order
inputs stay at their off/false defaults.

The preference applies to **Vulkan + resolved Mesa Turnip**, on Adreno 722, Adreno
730 and above in the 7xx family, and the 8xx family. It requires the attachment
feedback-loop layout extension/feature and Texture Barriers on Auto. A forced Off
keeps copies. A forced On retains the old explicit override behavior, matching
upstream policy. Qualcomm's proprietary driver, OpenGL and other GPU profiles do
not select this new route. No game IDs, texture dimensions or filenames select it.

The old driver workaround remains in the profile. The new driver preference
outranks it only for the qualified declared-loop route; without the required
features or under a forced Off override, the old copy route still applies.

## What is integrated

- Resolve the color read to the live attachment in
  `VK_IMAGE_LAYOUT_ATTACHMENT_FEEDBACK_LOOP_OPTIMAL_EXT`, instead of a per-draw
  snapshot. The shader uses its existing sampled-image layout variant. Image usage,
  descriptors, shader macros, pipeline declarations and render-pass dependencies
  all follow `UseFeedbackLoopLayout()` after the decision, before resource creation.
- Keep **all existing per-draw/per-overlap-group texture barriers**. This port
  claims no driver ordering, does not enable an ordered/no-barrier arm, and sets
  framebuffer fetch false on the new route. Its existing overlap-order bit follows
  framebuffer fetch and therefore stays false.
- Request the optional dynamic-declaration extension on Adreno, probe its feature
  before creating the device, enable only supported features, reconcile after
  creation, and load the setter as an optional entry point. Non-qualifying profiles
  do not use the new declaration behavior even if the extension was enabled.
- On the new route, use dynamic feedback declarations if the feature and function
  pointer are usable. Only feedback-capable TFX pipelines declare the dynamic
  state; ordinary pipelines do not receive its setter. Declaration is issued after
  every successful TFX bind, including alpha/multipass and shadow-helper paths.
- Reset the first-reader latch for each normal/clear render pass. The first reader
  writes zero then its aspects so Mesa sees a state change even when the preceding
  pass ended with identical aspects. Non-readers in a carried feedback pass declare
  no color read. Without dynamic declaration, retain the pipeline-create-flag
  fallback and log it; upstream found that fallback can be slower on Turnip.
- Suppress the input-attachment rasterization-order color subpass flag on the
  sampled-layout route, matching the existing pipeline's non-fetch blend flags.
- Adapt upstream's NonReaders color carry to the older carry helper. Carry remains
  per target and refuses draws asking for their own barrier. The new color-loop
  carry never carries depth bits. Other profiles' carry behavior is unchanged.
- Preserve the existing dual-source fast shadow-counter path on a declared loop,
  as upstream does; changing `texture_barrier` alone would otherwise disable it.
- Keep Adreno depth testing-and-sampling disabled, and explicitly disable in-pass
  depth feedback on the selected color route, even if HWROV is enabled. Color
  barriers are not evidence that the depth read is reliable.

The existing AA1 capability check still follows feedback availability; on a newly
capable color route an enabled HWAA1 setting may now become effective. Keep its
setting consistent when comparing, and check AA1 lines/edges too. This port does
not change the saved setting.

Legacy opacity, alpha tests/stored alpha, replacement metadata tracking and the
disabled size-based atlas conversion are retained. No source pixels are rewritten.
The perf-test1 caches/VMA update, 128 MB mappings, controls, memory cards and
production package/signing identity remain.

## Verification and remaining acceptance

The test harness includes the copied upstream policy headers and their assertions.
It executes the production declaration and `SendHWDraw` methods using a counted
Vulkan substitute. It checks 6,144 route combinations (driver/family/model,
extensions, fetch availability, workaround and barrier override), color/depth
carry, shadow exclusions, static versus dynamic pipelines, selected alpha-pass
shader reads, first-reader resets, and 32 barrier-command traces including every
overlapping primitive group. The barrier emitter and its three mask/dependency
helpers are checked against hashes of the pinned originals.

Source checks pin feature-probe/enable order, optional function loading, every
successful TFX bind's declaration, render-pass resets, layout/subpass compatibility,
depth exclusion and unchanged shader alpha policy. Local C++20 execution passes
MSVC with warnings as errors; the harness compiles for Android ARM64. CI also runs
ASan/UBSan and the complete APK build. These are policy/command models, **not
physical-driver execution or pixel-equivalence proof**.

Additional NDK ARM64 syntax checks pass for the actual `GSDeviceVK.cpp`,
`VKLoader.cpp` and `GSUtil.cpp` translation units with real project headers and
the Legacy/cache patches applied. This preflight omits optional Rust integration;
the complete release build checks the production configuration.

No Android device was connected during implementation. On the actual driver,
compare the title, logos, USC numbers, controller, bodies/gear, shadows, AA1,
effects, save/load and repeated launches against perf-test1. Check a full game,
not only a menu or dump replay. With identical pack, resolution, blending, AA1,
driver, power mode and temperatures, compare warmed, uncapped runs at 3x and 2x.
An upstream improvement on Sly 3 or Stuntman is not a measured NEXT improvement.

The log prints `Extended feedback: Turnip declared color loop; barriers KEPT`
when selected, and states `dynamic per draw` or `pipeline create flag`.
**Vulkan + Turnip + Texture Barriers Auto** is the intended test. To compare with
the old copy path inside this APK, set Texture Barriers Off and restart the game.
This does not disable the Legacy color correction.

Texture-lookup memoization, readback scheduling and CPU register/flag changes from
the wider audit are not mixed into this candidate. They need separate dependency
and acceptance work so a result here can be attributed to this route.

## Published build

[Actions 50709589279](https://github.com/antdroidx/ARMSX2-EXTENDED-ANDROID/actions/runs/50709589279)
passed at `478891cc9ba0c4fce2750844b09ec551eb087407`, including sanitizer/harness
checks, ARM64 compilation, the complete production release build, signing and DEX
audits. The downloaded APK independently passed certificate, package/version
(128130 / 0.2.7-perf-test2), non-debuggable status, ARM64 ABI, checksum and every
packaged DEX invocation check. Its native library contains the feedback route,
fallback diagnostic and dynamic-declaration entry point. Build metadata confirms
`turnipDeclaredFeedback=true`, `upstreamGsEfficiency=true`,
`legacyReplacementOpacity=true` and `atlasAlphaConversion=false`.

[Direct test APK](https://github.com/antdroidx/ARMSX2-EXTENDED-ANDROID/releases/download/v0.2.7-perf-test2/ARMSX2-Extended-v0.2.7-perf-test2.apk)
is published as a prerelease with the production package/certificate. Its GitHub
asset digest matches the locally verified SHA-256:
`5ac4f0e3d7e7fd8dec092e32e130ed793698a63887a05cd31d06e4e2712eb224`.
The tag points to the compiled commit above; this build record is a documentation
follow-up. Stable latest remains v0.2.6.

The user confirms their working perf-test1 comparison used custom Turnip on the
Fold. Keep that driver version for the next comparison. No device is connected;
this candidate has no on-device rendering or speed acceptance yet.
