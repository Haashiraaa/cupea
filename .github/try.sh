adb install frontend/android/app/build/outputs/apk/release/app-release.apk
adb logcat -c
shot() { adb exec-out screencap -p > /tmp/$1.png; }
adb shell am start -W -n com.kaixisblock.cupea/.MainActivity
sleep 12; shot 01-first
adb shell input tap 540 520; sleep 2; adb shell input text cupea.example.com; sleep 2; shot 02-typed
adb shell input keyevent 66; sleep 1; shot 03-1s; sleep 4; shot 04-5s; sleep 8; shot 05-13s
adb shell dumpsys activity activities | grep -E "ResumedActivity|mCurrentFocus" > /tmp/out2.txt; adb shell dumpsys window | grep -E "mCurrentFocus|mDreaming|mScreen" >> /tmp/out2.txt; adb shell dumpsys power | grep -E "mWakefulness=" >> /tmp/out2.txt
sleep 5; shot 06-20s
adb logcat -d | tail -400 | cut -c1-220 > /tmp/log.txt
