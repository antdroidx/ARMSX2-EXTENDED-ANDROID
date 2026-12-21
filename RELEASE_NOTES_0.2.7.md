# ARMSX2 Extended 0.2.7

This release fixes the Legacy texture-pack color issues reported with NCAA NEXT
and includes the performance changes from the working perf-test1 build.

## Changes

- Correct conventional opacity blending for Legacy replacement textures in Vulkan
  and OpenGL. This addresses the reported dark title, incorrect uniform numbers,
  background-dependent logo colors and purple controller graphic.
- Keep cached alpha metadata synchronized when asynchronous replacements update
  an existing texture.
- Remove the old size-based atlas alpha conversion. The correction follows the
  replacement draw's blending state; texture pixels, alpha-test inputs and stored
  alpha are unchanged.
- Reuse repeated palette and Vulkan graphics-pipeline lookups, and update VMA's
  frame index once per presentation rather than every command buffer.
- Retain 128 MB support, selectable fast memory, texture replacement modes,
  memory-card fixes, controls and existing per-game settings.

The experimental Turnip feedback path from perf-test2 is excluded after device
testing showed no clear improvement and disabling it helped. No additional CPU
or texture-cache experiments are included.

## Updating

Install `ARMSX2-Extended-v0.2.7.apk` over the existing app. The package
`com.armsx2.ncaanext` and established production signing certificate are unchanged.
VersionCode 128131 is higher than 0.2.6 and all published 0.2.7 test APKs.
Settings, memory cards and saves are preserved by the normal Android update.

Saved Hardware AA1 and Texture Barriers settings remain respected. The release
uses the previous driver routing, without perf-test2's experimental feedback
path; it does not force Texture Barriers Off globally on other GPUs.

## Validation and performance

The user confirmed correct textures with the alpha correction and perf-test1 on
their Fold using custom Turnip. Speed reports are subjective; this release makes
no quantified FPS claim or guarantee across all games and drivers. Internal
resolution, game, driver and device temperature affect performance.

The build checks source invariants, production-body host tests, ASan/UBSan,
Android ARM64 compilation, the complete release APK, production signing,
Settings bytecode and all packaged DEX invocation widths. The downloaded APK is
also checked independently before publication. These checks supplement device
testing and do not establish universal rendering correctness.

Release signing uses the existing encrypted GitHub Actions secrets. Signing
material, device captures, game data and texture-pack assets are not distributed
with this release. The accompanying `SHA256SUMS.txt` identifies the APK checksum.
