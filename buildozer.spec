[app]
title = Domovoy
package.name = domovoy
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,txt,mp3
version = 0.1

# ВАЖНО: Все нужные библиотеки
requirements = python3,kivy==2.3.0,requests,gtts,plyer,pyjnius,speechrecognition,yt-dlp,urllib3,chardet,certifi,idna

orientation = portrait

# ВАЖНО: Разрешения
android.permissions = RECORD_AUDIO, INTERNET, WAKE_LOCK, FOREGROUND_SERVICE, ACCESS_NETWORK_STATE, READ_EXTERNAL_STORAGE, WRITE_EXTERNAL_STORAGE

# ВАЖНО: Стабильная версия build-tools (чтобы не было ошибки Aidl)
android.api = 34
android.minapi = 21
android.archs = arm64-v8a
android.accept_sdk_license = True
android.skip_update = True
android.build_tools_version = 34.0.0
android.ndk = 26b

[buildozer]
log_level = 2
warn_on_root = 1
