"""Trim FAA CIFP (FAACIFP18) into a compact JSON for the app.

Keeps: VHF navaids (VOR/VORTAC/VOR-DME), enroute fixes, airports, airways,
and SID/STAR legs with altitude and speed restrictions. Drops approaches.

Usage: python3 build_navdata.py <FAACIFP18> <cycle e.g. 2612> <out.json>
"""
import json
import sys


def dms(s):
    hemi = s[0]
    if hemi in "NS":
        d, m, sec = int(s[1:3]), int(s[3:5]), int(s[5:9]) / 100
    else:
        d, m, sec = int(s[1:4]), int(s[4:6]), int(s[6:10]) / 100
    v = d + m / 60 + sec / 3600
    return round(-v if hemi in "SW" else v, 6)


def main(path, cycle, out):
    vors, fixes, airports, airways, procs = {}, {}, {}, {}, {}
    for l in open(path, encoding="latin-1"):
        if not l.startswith("SUSA"):
            continue
        sec = l[4]
        if sec == "D" and l[5] == " " and l[13:17].strip() and l[32] in "NS" and l[27] == "V":
            vors[l[13:17].strip()] = [dms(l[32:41]), dms(l[41:51]), int(l[22:27]), l[93:123].strip()]
        elif sec == "E" and l[5] == "A" and l[6:10] == "ENRT":
            fixes.setdefault(l[13:18].strip(), [dms(l[32:41]), dms(l[41:51])])
        elif sec == "E" and l[5] == "R":
            airways.setdefault(l[13:18].strip(), []).append((int(l[25:29]), l[29:34].strip()))
        elif sec == "P" and l[12] == "A" and l[21] == "0":
            airports[l[6:10].strip()] = [dms(l[32:41]), dms(l[41:51])]
        elif sec == "P" and l[12] in "DE":
            fix = l[29:34].strip()
            if not fix:
                continue
            key = f"{l[6:10].strip()}|{l[13:19].strip()}"
            leg = [l[20:25].strip(), int(l[26:29]), fix, l[47:49].strip(),
                   l[82].strip(), l[84:89].strip(), l[89:94].strip(), l[99:102].strip()]
            p = procs.setdefault(key, {"t": l[12], "legs": []})
            p["legs"].append(leg)
            # Terminal waypoints (procedure-only fixes) live under the airport.
    # Terminal waypoints used by procedures
    for l in open(path, encoding="latin-1"):
        if l.startswith("SUSAP ") and l[12] == "C" and l[32] in "NS":
            fixes.setdefault(l[13:18].strip(), [dms(l[32:41]), dms(l[41:51])])

    data = {
        "cycle": cycle,
        "vors": vors,
        "fixes": fixes,
        "airports": airports,
        "airways": {k: [f for _, f in sorted(v)] for k, v in airways.items()},
        "procs": {k: v for k, v in procs.items()},
    }
    with open(out, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print({k: len(v) for k, v in data.items() if isinstance(v, dict)})


if __name__ == "__main__":
    main(*sys.argv[1:4])
