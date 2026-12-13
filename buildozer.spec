[app]
title = Domovoy
package.name = domovoy
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,txt,mp3
version = 0.1
requirements = python3,kivy==2.3.0,requests,gtts,plyer,pyjnius,speechrecognition,yt-dlp,urllib3,chardet,certifi,idna
orientation = portrait
android.permissions = RECORD_AUDIO, INTERNET, WAKE_LOCK, FOREGROUND_SERVICE, ACCESS_NETWORK_STATE, READ_EXTERNAL_STORAGE, WRITE_EXTERNAL_STORAGE
android.api = 34
android.minapi = 21
android.archs = arm64-v8a
android.accept_sdk_license = True
android.skip_update = True
android.build_tools_version = 35.0.0
android.ndk = 26b
p4a.branch = develop

[buildozer]
log_level = 2
warn_on_root = 1
