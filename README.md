# propilot-navdata

US navigation data for TheProPilotApp's Route feature, trimmed from the FAA's
Coded Instrument Flight Procedures (CIFP) file: VORs, enroute fixes, airports,
airways, and SID/STAR legs with altitude and speed restrictions.

- `cifp_navdata.json` — the data the app downloads
- `manifest.json` — cycle, effective and expiry dates, size and SHA-256
- `.github/workflows/update.yml` — runs daily; rebuilds when a new FAA cycle takes effect

Source: FAA CIFP (public domain). Not for navigation; for reference and
situational awareness only.
