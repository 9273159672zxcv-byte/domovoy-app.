- name: Pre-install Android Build-Tools
  run: |
    # Папка, которую ждет Buildozer
    SDK_DIR="$HOME/.buildozer/android/platform/android-sdk"
    mkdir -p "$SDK_DIR"
    
    # Копируем системный SDK (он уже есть на GitHub Actions)
    cp -R /usr/local/lib/android/sdk/* "$SDK_DIR/"
    
    # Проверяем, что aidl на месте
    [ -f "$SDK_DIR/build-tools/34.0.0/aidl" ] || { echo "ERROR: aidl not found"; exit 1; }
