[app]
title = Domovoy
package.name = domovoy
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,txt
version = 0.1
requirements = python3,kivy,requests,urllib3,idna,certifi,chardet,click,gtts,plyer,pyjnius
orientation = portrait
android.permissions = RECORD_AUDIO, INTERNET, WAKE_LOCK
android.api = 34
android.minapi = 21
android.archs = arm64-v8a
android.accept_sdk_license = True
android.skip_update = False
android.build_tools_version = 35.0.0
android.ndk = 28c

# ВАЖНО: ветка develop поддерживает сборку AAB
p4a.branch = develop

[buildozer]
log_level = 2
warn_on_root = 1
