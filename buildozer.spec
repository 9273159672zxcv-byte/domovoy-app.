[app]
# Имя и версия приложения
title = Domovoy
package.name = domovoy
package.domain = org.domovoy

# Точка входа
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,ttf,ogg,wav,mp3
source.exclude_dirs = tests,bin,.buildozer,.git,__pycache__

version = 1.0

# Зависимости Python
requirements = python3,kivy,pillow,requests

# Ориентация
orientation = portrait
fullscreen = 0

[app:android]
# Версии API/NDK — ключевые исправления
android.api = 33
android.minapi = 21
android.ndk = 25b
android.sdk = 24
android.buildtools = 30.0.3

# Разрешения
android.permissions = INTERNET,ACCESS_NETWORK_STATE

# Не использовать legacy NDK (gfortran не нужен, если нет scipy/numpy)
android.archs = arm64-v8a,armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 0
