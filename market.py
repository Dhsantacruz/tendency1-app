[app]
title = Tendency
package.name = tendency
package.domain = org.tendencyapp

source.dir = .
source.include_exts = py,kv,png,jpg,atlas

version = 1.0
requirements = python3,kivy==2.3.1,requests,certifi,idna,urllib3,charset_normalizer

orientation = portrait
fullscreen = 0

# Basic icon/presplash can be added later:
# icon.filename = %(source.dir)s/icon.png
# presplash.filename = %(source.dir)s/presplash.png

android.permissions = INTERNET
android.api = 34
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a, armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 1
