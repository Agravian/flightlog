[app]

title = FlightLog
package.name = flightlog
package.domain = org.flightlog

source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 0.1

requirements = hostpython3==3.11.9,python3==3.11.9,kivy==2.3.1,python-dateutil
orientation = all

android.api = 34
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a
android.skip_update = False
