[app]
title = Domovoy
package.name = domovoy
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,txt,mp3
version = 0.1

requirements = python3,kivy,requests,plyer,pyjnius

orientation = portrait
android.permissions = RECORD_AUDIO,INTERNET,WAKE_LOCK,FOREGROUND_SERVICE
android.api = 34
android.minapi = 21
android.archs = arm64-v8a
android.accept_sdk_license = True
android.skip_update = False
android.build_tools_version = 34.0.0
android.ndk = 26b
android.private_storage = True
android.entrypoint = org.kivy.android.PythonActivity
android.allow_backup = True

# ВАЖНО: убрали ветку develop, ставим стабильную
p4a.branch = master

[buildozer]
log_level = 2
warn_on_root = 1
