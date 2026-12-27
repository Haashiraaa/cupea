adb install frontend/android/app/build/outputs/apk/release/app-release.apk
adb logcat -c
shot() { adb exec-out screencap -p > /tmp/$1.png; }
adb shell am start -W -n com.kaixisblock.cupea/.MainActivity
sleep 10; shot 01-first
adb shell input keyevent 66; sleep 1; shot 02-enter-1s; sleep 5; shot 03-enter-6s
adb shell dumpsys activity activities | grep -E "ResumedActivity|mCurrentFocus" > /tmp/out2.txt; adb shell dumpsys power | grep -E "mWakefulness=" >> /tmp/out2.txt
sleep 14; shot 04-idle-20s
adb shell am start -W -n com.kaixisblock.cupea/.MainActivity; sleep 3; shot 05-again
adb shell input tap 540 737; sleep 2; adb shell input text cupea.kaixisblock.com; sleep 2; shot 06-typed
adb shell input keyevent 66; sleep 8; shot 07-answer
adb shell am force-stop com.kaixisblock.cupea; adb shell am start -W -n com.kaixisblock.cupea/.MainActivity; sleep 6; shot 08-reopened
P=$(adb shell pidof com.kaixisblock.cupea); adb logcat -d > /tmp/all.txt; grep -E "kaixisblock|Capacitor|WindowManager|PowerManager|FATAL|$P" /tmp/all.txt | tail -250 | cut -c1-260 > /tmp/log.txt
