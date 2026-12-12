[app]

title = ReyaAI
package.name = reyaai
package.domain = org.reyaai

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json

version = 1.0

requirements = python3,kivy

orientation = portrait
fullscreen = 0

android.permissions = INTERNET

android.api = 35
android.minapi = 23
android.ndk = 27b
android.archs = arm64-v8a

android.build_tools_version = 35.0.0
android.accept_sdk_license = True
[buildozer]

log_level = 2
warn_on_root = 1
