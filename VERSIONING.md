# Release numbering

Alpha test 0.2.7-alpha-test2 uses Android versionCode 128127, following test1
(128126), based on release 0.2.6. It retains the Extended package and production
certificate. It keeps the replacement alpha metadata repair and disables the
former size-based atlas alpha conversion for a standalone comparison. Test1
remained dark on the Odin 3 Portal, including Maximum Vulkan blending.

Release 0.2.6 uses Android versionCode 128125, following 0.2.5-RC4
(128124), test6 (128123) and published RC3 (128117). Package and production certificate remain
unchanged. Increase versionCode for each newly distributed APK.

The experimental_fastmem workflow input retains its historical name and defaults
to true, explicitly approved by the user for public RC4 to match test6. Saved and
per-game Fastmem Off choices remain respected. Set the input false only for a
separate diagnostic soft-memory build.
