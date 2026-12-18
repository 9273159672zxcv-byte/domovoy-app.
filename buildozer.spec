[app]
title = Domovoy
package.name = domovoy
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,txt,mp3
version = 0.1

requirements = python3==3.11,hostpython3==3.11,kivy==2.3.1,requests,gtts,plyer,pyjnius,urllib3,chardet,certifi,idna

orientation = portrait
android.permissions = RECORD_AUDIO, INTERNET, WAKE_LOCK, FOREGROUND_SERVICE, FOREGROUND_SERVICE_MICROPHONE, ACCESS_NETWORK_STATE, READ_EXTERNAL_STORAGE, WRITE_EXTERNAL_STORAGE, READ_MEDIA_AUDIO

android.api = 33
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.build_tools_version = 34.0.0
android.ndk = 25b
android.skip_update = True

p4a.branch = master

[buildozer]
log_level = 2
warn_on_root = 1
