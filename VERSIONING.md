# Release numbering

Performance test 0.2.7-perf-test2 uses versionCode 128130 after perf-test1.
It adds the upstream barrier-kept Turnip feedback path with its dynamic declaration
and synchronization dependencies, retaining alpha-test3 and perf-test1 changes.
It uses the same production package/certificate and needs GPU acceptance.

Performance test 0.2.7-perf-test1 uses versionCode 128129 after alpha-test3.
It preserves the production package/certificate and alpha compatibility while
backporting upstream palette/pipeline lookup caches and per-frame VMA updates.
It remains an experimental comparison until measured on-device.

Alpha test 0.2.7-alpha-test3 uses Android versionCode 128128, following test2
(128127) and test1 (128126), based on release 0.2.6. It retains the Extended package
and production certificate. It keeps the metadata repair and disables the old
atlas pixel conversion. Test3 adds Legacy replacement opacity interpolation in
Vulkan/OpenGL; tests 1 and 2 did not resolve the reported Odin colour faults.

Release 0.2.6 uses Android versionCode 128125, following 0.2.5-RC4
(128124), test6 (128123) and published RC3 (128117). Package and production certificate remain
unchanged. Increase versionCode for each newly distributed APK.

The experimental_fastmem workflow input retains its historical name and defaults
to true, explicitly approved by the user for public RC4 to match test6. Saved and
per-game Fastmem Off choices remain respected. Set the input false only for a
separate diagnostic soft-memory build.
