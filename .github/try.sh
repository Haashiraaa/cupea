adb install frontend/android/app/build/outputs/apk/release/app-release.apk
adb logcat -c
adb shell am start -W -n com.kaixisblock.cupea/.MainActivity
sleep 12; adb exec-out screencap -p > /tmp/1-first.png
adb shell input tap 540 520; sleep 2; adb shell input text cupea.example.com; sleep 2; adb exec-out screencap -p > /tmp/2-typed.png
adb shell input keyevent 66; sleep 13; adb exec-out screencap -p > /tmp/3-answer.png
adb shell input keyevent 4; sleep 1; adb shell input keyevent 4; sleep 2; adb exec-out screencap -p > /tmp/4-back.png
adb shell input keyevent 3; adb shell input swipe 540 1800 540 300; sleep 3; adb exec-out screencap -p > /tmp/5-icon.png
adb logcat -d | grep -i -E "capacitor|AndroidRuntime|chromium" | tail -60 > /tmp/log.txt
