"""Builds research/butler/timeline.json and research/butler/TIMELINE.md from the data modules in this folder.

    python -I research/butler/tools/build_timeline.py

All data lives in timeline_sources.py, timeline_events.py, timeline_detail.py and (optional)
timeline_news.py; this script only assembles, checks and formats.
"""
import json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
BUTLER = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from timeline_sources import SOURCES
from timeline_events import EVENTS, LATER
import timeline_detail as det

try:
    import timeline_news as news
except ImportError:
    news = None

if news:
    SOURCES.update(news.SOURCES)
    EVENTS.extend(news.EVENTS)

T0 = datetime.datetime.strptime("2024-07-13 " + det.T0, "%Y-%m-%d %H:%M:%S")


def clock(t_rel):
    t = T0 + datetime.timedelta(seconds=t_rel)
    return t.strftime("%H:%M:%S") + (".%02d" % round(t.microsecond / 1e4) if t.microsecond else "")


# ---- derive clock times for events placed relative to the first shot
for e in EVENTS:
    if e.get("t_rel_s") is not None and e["precision"] == "relative":
        e["time"] = clock(e["t_rel_s"])
        e.setdefault("note", "")
        if "derived" not in e["note"]:
            e["note"] = (e["note"] + " " if e["note"] else "") + \
                "Clock time derived as T0 %s + %.2f s (estimated)." % (det.T0, e["t_rel_s"])
for s in det.SHOTS:
    s["clock_est"] = clock(s["t_rel_s"])


def sort_key(e):
    t = e.get("time") or "00:00:00"
    return (e["date"], t, e.get("t_rel_s") if e.get("t_rel_s") is not None else -1)


EVENTS.sort(key=sort_key)

# ---- checks
problems = []
def check_src(lst, where):
    for s in lst:
        if s["id"] not in SOURCES:
            problems.append("unknown source %s in %s" % (s["id"], where))

for e in EVENTS:
    check_src(e["src"], e["id"])
    if e["status"] not in ("documented", "reported", "estimated"):
        problems.append("bad status in %s" % e["id"])
for name in ("SHOT_FACTS", "WEAPONS", "KIT"):
    for k, v in getattr(det, name).items():
        check_src(v["src"], name + "." + k)
for p in det.PEOPLE:
    check_src(p["src"], "PEOPLE " + p["who"])
for d in det.DISTANCES:
    check_src(d["src"], "DISTANCES " + d["what"])
for a in det.SHOT_ANALYSES:
    check_src(a["src"], "SHOT_ANALYSES " + a["id"])
for sid, s in SOURCES.items():
    loc = s.get("local", "")
    first = loc.split(" ")[0].split(";")[0].strip()
    if first and not os.path.exists(os.path.join(BUTLER, first)):
        problems.append("missing local file for %s: %s" % (sid, first))
if problems:
    print("\n".join(problems))
    sys.exit(1)

# ---- JSON
out = {
    "case": "butler-2024-07-13",
    "title": "Attempted assassination of Donald J. Trump, Butler Farm Show, Butler, PA - 13 July 2024",
    "built": datetime.date.today().isoformat(),
    "timezone": "America/New_York (EDT, UTC-4)",
    "legend": {
        "status": {
            "documented": "stated in an official record (congressional report, agency report, sworn testimony, "
                          "FBI/USSS statement). Statements by individual members or senators are flagged as such.",
            "reported": "news reporting only (not in the official record)",
            "measured": "measured by me from an official image with a scale",
            "derived": "computed from documented values",
            "estimated": "my inference; reasoning in the note",
        },
        "precision": {
            "second": "to the second in a timestamped record (radio log, camera, e-mail header)",
            "minute": "to the minute", "approx": "stated as approximate", "range": "time .. time_end",
            "relative": "placed by its offset from the first shot (t_rel_s); clock time derived",
            "day": "date only",
        },
    },
    "replay_anchor": {"first_shot_clock": det.T0, "basis": "HTF Appendix V (18:11:32); radio-log window "
                      "18:11:30-18:11:33", "uncertainty_s": 2},
    "clock_notes": det.CLOCK_NOTES,
    "sources": SOURCES,
    "timeline": EVENTS,
    "later_events": [{"time": t, "text": x, "src": [{"id": s, "loc": l} for s, l in src]} for t, x, src in LATER],
    "shots": {
        "analyses": det.SHOT_ANALYSES,
        "sequence": det.SHOTS,
        "facts": det.SHOT_FACTS,
        "not_documented": det.NOT_DOCUMENTED,
    },
    "weapons": det.WEAPONS,
    "kit": det.KIT,
    "distances": det.DISTANCES,
    "people": det.PEOPLE,
    "figures": [{"file": a, "what": b} for a, b in det.FIGURES],
}
if news:
    out["news"] = news.FACTS
    out["shots"]["news_analyses"] = getattr(news, "SHOT_ANALYSES", [])

with open(os.path.join(BUTLER, "timeline.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, ensure_ascii=False)

# ---- Markdown
def cite(lst):
    return "; ".join(("%s %s" % (s["id"], s["loc"])).strip() for s in lst)

def esc(x):
    return str(x).replace("|", "/").replace("\n", " ")

PREC = {"second": "exact", "minute": "minute", "approx": "approx.", "range": "range", "relative": "derived",
        "day": "date"}

L = []
w = L.append
w("# Butler, PA, 13 July 2024: documented timeline and shot record\n")
w("Built %s by `tools/build_timeline.py` from the data modules in `tools/`; the same data is in "
  "`timeline.json`. Downloaded sources are in `sources/` (see `sources/README.md`).\n" % out["built"])
w("**Status.** *Documented*: in an official record (reports, sworn testimony, FBI/USSS statements; a single "
  "member's or senator's statement is flagged as such). *Reported*: news only. *Measured*: measured by me from "
  "an official scaled photo. *Estimated*: my inference, with the reasoning. **Time** is Eastern (EDT). "
  "\"exact\" = to the second in a timestamped record; \"derived\" = first-shot time T0 plus an offset.\n")
w("## Clock notes\n")
for n in det.CLOCK_NOTES:
    w("- " + n)
w("")

w("## A. Timeline\n")
phases = [("before", "Before 13 July"), ("morning", "13 July: morning"), ("afternoon", "13 July: afternoon"),
          ("search", "13 July: the search (from the first radio call)"), ("speech", "13 July: the speech and "
          "Crooks on the roof"), ("shooting", "The shooting (T0 = first shot, about 18:11:32)"),
          ("aftermath", "Aftermath to about 18:35")]
for ph, title in phases:
    rows = [e for e in EVENTS if e.get("phase") == ph]
    if not rows:
        continue
    w("### " + title + "\n")
    w("| Time | Prec. | t (s) | What happened | Who | Where | Status | Sources |")
    w("|---|---|---|---|---|---|---|---|")
    for e in rows:
        t = e.get("time") or ""
        if e.get("time_end"):
            t += "-" + e["time_end"]
        if ph == "before":
            t = e["date"][5:] + (" " + t if t else "")
        tr = "" if e.get("t_rel_s") is None else "%+.2f" % e["t_rel_s"]
        txt = e["text"]
        if e.get("alt"):
            txt += " *Other times: " + "; ".join(
                "%s (%s)" % (a.get("time", "t=%s s" % a.get("t_rel_s")), a["src"]) for a in e["alt"]) + ".*"
        if e.get("note"):
            txt += " *Note: " + e["note"] + "*"
        w("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            t, PREC.get(e["precision"], e["precision"]), tr, esc(txt), esc(e["who"]), esc(e["where"]),
            e["status"], esc(cite(e["src"]))))
    w("")
w("### Later that night (context)\n")
for t, x, src in LATER:
    w("- **%s** %s (%s)" % (t, x, "; ".join(("%s %s" % s).strip() for s in src)))
w("")

w("## B. The shots\n")
w("**Count.** %s (%s). %s (%s).\n" % (det.SHOT_FACTS["count_crooks"]["value"],
  cite(det.SHOT_FACTS["count_crooks"]["src"]), det.SHOT_FACTS["count_total"]["value"],
  cite(det.SHOT_FACTS["count_total"]["src"])))
w("### Timing (seconds after the first shot)\n")
w("Offsets are Rep. Higgins' audio-video study (HTF-HIGGINS pp. 213-218), the only published per-shot "
  "breakdown in the official record; clock times are T0 + offset (derived).\n")
w("| # | Shooter | t (s) | Gap (s) | Clock (derived) | Result | Note |")
w("|---|---|---|---|---|---|---|")
for s in det.SHOTS:
    w("| %d | %s | %.2f | %s | %s | %s | %s |" % (s["n"], esc(s["shooter"]), s["t_rel_s"],
      "" if s["gap_s"] is None else "%.2f" % s["gap_s"], s["clock_est"], esc(s["result"]), esc(s.get("note", ""))))
w("")
w("### Who measured the timing\n")
for a in det.SHOT_ANALYSES + (getattr(news, "SHOT_ANALYSES", []) if news else []):
    w("- **%s** (%s; method: %s): %s%s [%s]" % (a["by"], a["status"], a["method"], a["says"],
      (" *" + a["note"] + "*") if a.get("note") else "", cite(a["src"])))
w("")
w("### Hits, impacts and the FBI reconstruction\n")
for k in ("trump", "comperatore", "dutch_copenhaver", "officers_injured", "fbi_trajectories", "fbi_no_impacts",
          "unrecovered", "projectiles", "hydraulic_line", "cs_north_barn", "casings", "casings_upslope",
          "crooks_wound", "buttstock", "cs_view", "rowe_reenactment"):
    v = det.SHOT_FACTS[k]
    w("- %s (%s) [%s]%s" % (v["value"], v["status"], cite(v["src"]), (" *" + v["note"] + "*") if v.get("note") else ""))
w("")
w("### Not documented\n")
for x in det.NOT_DOCUMENTED:
    w("- " + x)
w("")

w("## C. Weapon and kit\n")
w("| Item | Value | Status | Sources | Note |")
w("|---|---|---|---|---|")
for k, v in list(det.WEAPONS.items()) + list(det.KIT.items()):
    w("| %s | %s | %s | %s | %s |" % (k, esc(v["value"]), v["status"], esc(cite(v["src"])), esc(v.get("note", ""))))
w("")
w("### Distances (each as given, with how it was obtained)\n")
w("| What | Value | How | Status | Source |")
w("|---|---|---|---|---|")
for d in det.DISTANCES:
    w("| %s | %s %s | %s | %s | %s |" % (esc(d["what"]), d["value"], d["unit"], esc(d["how"]), d["status"],
      esc(cite(d["src"]))))
w("")

w("## D. People and positions (only what the record states)\n")
for p in det.PEOPLE:
    w("- **%s**: %s (%s) [%s]%s" % (p["who"], p["value"], p["status"], cite(p["src"]),
      (" *" + p["note"] + "*") if p.get("note") else ""))
w("")
w("### Figures for placing people (official images saved locally)\n")
for a, b in det.FIGURES:
    w("- `%s`: %s" % (a, b))
w("")

if news:
    w("## News reporting used where the official record is silent (status: reported)\n")
    for k, v in news.FACTS.items():
        w("- **%s**: %s [%s]%s" % (k, v["value"], cite(v["src"]), (" *" + v["note"] + "*") if v.get("note") else ""))
    w("")

w("## Sources\n")
w("| Id | Title | Author | Date | Local copy |")
w("|---|---|---|---|---|")
for sid, s in SOURCES.items():
    w("| %s | %s | %s | %s | `%s` |" % (sid, esc(s["title"]), esc(s["author"]), s["date"], s["local"]))
w("")
w("Page notes: " + "; ".join("%s: %s" % (k, v["pages"]) for k, v in SOURCES.items() if v.get("pages")) + ".")

with open(os.path.join(BUTLER, "TIMELINE.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L) + "\n")

# ---- sources/README.md
R = ["# Butler sources (downloaded %s)\n" % out["built"],
     "Primary/official documents first, news last. Each folder holds the original download (PDF/HTML/JPG); "
     "`*.txt` is a pdftotext/HTML text copy and `*.pages.txt` the same text with `===== PDF p.N =====` page "
     "markers; `pages/*.png` are renders of scanned or figure pages. Citations in `../TIMELINE.md` use the "
     "documents' printed page numbers (offsets in the last column).\n",
     "| Id | Title | Date | URL | Local | Page note |", "|---|---|---|---|---|---|"]
for sid, s in SOURCES.items():
    R.append("| %s | %s | %s | %s | `%s` | %s |" % (sid, esc(s["title"]), s["date"], esc(s["url"]),
             s["local"].replace("sources/", ""), esc(s.get("pages", ""))))
with open(os.path.join(BUTLER, "sources", "README.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(R) + "\n")

print("events", len(EVENTS), "| sources", len(SOURCES), "| wrote timeline.json, TIMELINE.md, sources/README.md")
