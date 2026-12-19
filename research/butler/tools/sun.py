# Solar position by the NOAA "General Solar Position" spreadsheet algorithm (Meeus-based),
# with NOAA's atmospheric-refraction approximation. Optional cross-check with PyEphem.
# usage: python -I sun.py <lat> <lon(east+)> <YYYY-MM-DDTHH:MM:SS> <utc offset hours>
import sys, math
from datetime import datetime, timedelta, timezone

def noaa_sun(lat, lon, dt_utc):
    rad, deg = math.radians, math.degrees
    # Julian day (UTC)
    y, m = dt_utc.year, dt_utc.month
    d = dt_utc.day + (dt_utc.hour + (dt_utc.minute + (dt_utc.second + dt_utc.microsecond / 1e6) / 60) / 60) / 24
    if m <= 2: y -= 1; m += 12
    A = y // 100; Bc = 2 - A + A // 4
    JD = int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + Bc - 1524.5
    T = (JD - 2451545.0) / 36525.0
    L0 = (280.46646 + T * (36000.76983 + T * 0.0003032)) % 360
    M = 357.52911 + T * (35999.05029 - 0.0001537 * T)
    e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T)
    C = (math.sin(rad(M)) * (1.914602 - T * (0.004817 + 0.000014 * T))
         + math.sin(rad(2 * M)) * (0.019993 - 0.000101 * T) + math.sin(rad(3 * M)) * 0.000289)
    true_long = L0 + C
    omega = 125.04 - 1934.136 * T
    app_long = true_long - 0.00569 - 0.00478 * math.sin(rad(omega))
    eps0 = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * math.cos(rad(omega))
    decl = deg(math.asin(math.sin(rad(eps)) * math.sin(rad(app_long))))
    yv = math.tan(rad(eps / 2)) ** 2
    eot = 4 * deg(yv * math.sin(2 * rad(L0)) - 2 * e * math.sin(rad(M))
                  + 4 * e * yv * math.sin(rad(M)) * math.cos(2 * rad(L0))
                  - 0.5 * yv * yv * math.sin(4 * rad(L0)) - 1.25 * e * e * math.sin(2 * rad(M)))
    minutes_utc = dt_utc.hour * 60 + dt_utc.minute + (dt_utc.second + dt_utc.microsecond / 1e6) / 60
    tst = (minutes_utc + eot + 4 * lon) % 1440
    ha = tst / 4 + 180 if tst / 4 < 0 else tst / 4 - 180
    cz = (math.sin(rad(lat)) * math.sin(rad(decl))
          + math.cos(rad(lat)) * math.cos(rad(decl)) * math.cos(rad(ha)))
    zen = deg(math.acos(max(-1, min(1, cz))))
    elev = 90 - zen
    te = math.tan(rad(elev))
    if elev > 85: refr = 0
    elif elev > 5: refr = 58.1 / te - 0.07 / te ** 3 + 0.000086 / te ** 5
    elif elev > -0.575: refr = 1735 + elev * (-518.2 + elev * (103.4 + elev * (-12.79 + elev * 0.711)))
    else: refr = -20.772 / te
    refr /= 3600
    ca = ((math.sin(rad(lat)) * math.cos(rad(zen))) - math.sin(rad(decl))) / (math.cos(rad(lat)) * math.sin(rad(zen)))
    a = deg(math.acos(max(-1, min(1, ca))))
    az = (a + 180) % 360 if ha > 0 else (540 - a) % 360
    return dict(jd=JD, decl=decl, eot_min=eot, hour_angle=ha, elev_geometric=elev,
                refraction=refr, elev_apparent=elev + refr, azimuth=az)

lat, lon = float(sys.argv[1]), float(sys.argv[2])
local = datetime.fromisoformat(sys.argv[3]); off = float(sys.argv[4])
utc = (local - timedelta(hours=off)).replace(tzinfo=timezone.utc)
r = noaa_sun(lat, lon, utc)
print('UTC', utc.isoformat())
for k, v in r.items(): print(f"  {k:15s} {v:.4f}")
# sunset (apparent elevation -0.833 deg incl. refraction + solar radius), by bisection on the NOAA model
def elev_at(t): s = noaa_sun(lat, lon, t); return s['elev_geometric']
lo_t, hi_t = utc, utc + timedelta(hours=4)
for _ in range(60):
    mid = lo_t + (hi_t - lo_t) / 2
    if elev_at(mid) > -0.833: lo_t = mid
    else: hi_t = mid
print('  sunset (local)  ', (lo_t + timedelta(hours=off)).strftime('%H:%M:%S'), 'azimuth', round(noaa_sun(lat, lon, lo_t)['azimuth'], 2))
try:
    import ephem
    o = ephem.Observer(); o.lat, o.lon = str(lat), str(lon); o.date = utc.strftime('%Y/%m/%d %H:%M:%S')
    o.pressure = 0; s = ephem.Sun(o)
    print('  ephem (no refraction): elev %.4f az %.4f' % (math.degrees(s.alt), math.degrees(s.az)))
    o.pressure = 1010; o.temp = 30; s = ephem.Sun(o)
    print('  ephem (1010 hPa, 30 C): elev %.4f az %.4f' % (math.degrees(s.alt), math.degrees(s.az)))
except ImportError:
    print('  (PyEphem not installed; no cross-check)')
