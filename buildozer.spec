[app]

title = FlightLog
package.name = flightlog
package.domain = org.flightlog

source.dir = .
# Only main.py belongs to this single-file app, even in Termux's home directory.
source.exclude_patterns = *
source.include_patterns = main.py
version = 0.1

requirements = hostpython3==3.11.9,python3==3.11.9,kivy==2.3.1,python_dateutil==2.9.0.post0
orientation = all

android.api = 34
android.minapi = 24
android.ndk = 28c
android.archs = arm64-v8a
# CI sets APP_ANDROID_SDK_PATH to a prepared SDK with stable Build Tools.
android.sdk_path =
android.skip_update = True
android.ant_path = /usr/share/ant

# python-for-android v2026.05.09
p4a.branch = master
p4a.commit = 58d21141f17c889bf8585f5665921d72028f8831
