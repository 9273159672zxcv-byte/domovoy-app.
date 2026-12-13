workflows:
  android-build:
    name: Android Build
    instance_type: mac_mini_m2
    max_build_duration: 120
    environment:
      java: 17
    scripts:
      - name: Install dependencies
        script: |
          brew install python3
          pip3 install --upgrade pip
          pip3 install buildozer cython==0.29.33
      - name: Clean and Build
        script: |
          rm -rf .buildozer
          yes | buildozer android debug
    artifacts:
      - bin/*.apk
