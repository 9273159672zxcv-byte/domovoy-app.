[app]
title = Domovoy
package.name = domovoy
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,txt
version = 0.1

# Убрали speechrecognition (ломает сборку на Android), 
# оставили только нужное
requirements = python3,kivy,requests,plyer,pyjnius

orientation = portrait
android.permissions = RECORD_AUDIO,INTERNET,WAKE_LOCK,FOREGROUND_SERVICE
android.api = 34
android.minapi = 21
android.archs = arm64-v8a
android.accept_sdk_license = True
android.skip_update = True
android.build_tools_version = 35.0.0
android.ndk = 26b
android.private_storage = True
android.entrypoint = org.kivy.android.PythonActivity
android.allow_backup = True

p4a.branch = develop

[buildozer]
log_level = 2
warn_on_root = 1
