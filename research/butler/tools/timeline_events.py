"""Timeline events for Butler, 13 July 2024 (and the days before). Imported by build_timeline.py.

Field guide
  time       "HH:MM:SS" Eastern (EDT, UTC-4). Minute-precision times are written HH:MM:00.
  precision  second  = stated to the second in a timestamped record (radio log, video, e-mail header)
             minute  = stated to the minute
             approx  = stated as "about/approximately/around"
             range   = a window; see time_end
             relative= placed by its offset from the first shot (t_rel_s); the clock time is derived
             day     = date only
  status     documented = stated in an official record (report, testimony, agency statement)
             reported   = news reporting only
             estimated  = my inference, reasoning given in note
  src        list of (source id, location). Source ids are defined in timeline_sources.py.
  alt        other times/versions given by other sources (conflicts are kept, not resolved silently)
"""

def ev(id, date, time, precision, text, who, where, status, src, alt=None, note=None,
       time_end=None, t_rel_s=None, clock=None, phase=None):
    return {k: v for k, v in dict(
        id=id, date=date, time=time, time_end=time_end, precision=precision, t_rel_s=t_rel_s,
        clock=clock, phase=phase, text=text, who=who, where=where, status=status,
        src=[{"id": s, "loc": l} for s, l in src],
        alt=alt, note=note).items() if v is not None}

D13 = "2024-07-13"

EVENTS = [
    # ------------------------------------------------------------------ before the day
    ev("pre-0703", "2024-07-03", None, "day",
       "The Trump campaign publicly announces the Butler rally.",
       "Trump campaign", "-", "documented",
       [("IRP", "App. A p. i"), ("FBI-0729", "Rojek remarks"), ("FBI-ABBATE", "")], phase="before"),
    ev("pre-0704", "2024-07-04", None, "day",
       "Crooks searches online for details of the former president's Butler campaign event.",
       "Crooks", "online", "documented",
       [("FBI-0828", "Rojek remarks"), ("HTF", "App. V p. 187")], phase="before"),
    ev("pre-0705", "2024-07-05", None, "day",
       "Crooks searches 'when is the DNC convention' and 'when is the RNC in 2024', plus information about "
       "the Butler Farm Show and a nearby hospital.",
       "Crooks", "online", "documented",
       [("FBI-0828", "Rojek remarks"), ("HTF", "p. 17; App. V p. 188")], phase="before"),
    ev("pre-0706", "2024-07-06", None, "day",
       "Crooks registers to attend the rally and searches how far Oswald was from Kennedy, where Trump will "
       "speak from at the Butler Farm Show, 'Butler Farm Show podium' and 'Butler Farm Show photos'.",
       "Crooks", "online", "documented",
       [("FBI-0828", "Rojek remarks"), ("FBI-ABBATE", ""), ("HTF", "p. 17; App. V p. 188")],
       note="Wording of the Oswald search differs slightly between FBI statements ('how far was Oswald "
            "from Kennedy' / 'how far away was Oswald from Kennedy').", phase="before"),
    ev("pre-0707", "2024-07-07", "09:48:00", "range",
       "Reconnaissance visit: Crooks drives to the Butler Farm Show, parks, walks part of the exterior fence "
       "line, then drives past the Farm Show and the AGR property before heading home.",
       "Crooks", "Butler Farm Show exterior fence; AGR complex", "documented",
       [("HTF", "p. 17; App. V p. 188 (09:48-10:45)"), ("FBI-0729", "Rojek: about 20 minutes in the area, "
        "including around the AGR buildings"), ("FBI-ABBATE", "about 20 minutes")],
       time_end="10:45:00", phase="before"),
    ev("pre-0708", "2024-07-08", None, "day",
       "Crooks searches 'AGR International'.", "Crooks", "online", "documented",
       [("FBI-0828", "Rojek remarks"), ("HTF", "p. 17")], phase="before"),
    ev("pre-0709", "2024-07-09", None, "day",
       "Crooks searches 'ballistic calculator' (also 'butler farm show photos' and 'agr international' per "
       "the Task Force). The same day the Secret Service approves counter-sniper teams for the rally because "
       "of threat intelligence (not specific to Butler).",
       "Crooks; USSS", "online", "documented",
       [("FBI-0828", "Rojek remarks"), ("HTF", "p. 17; App. V p. 189"), ("USSS-MAR", "Nov 2024 summary"),
        ("IRP", "p. 7 fn. 19")], phase="before"),
    ev("pre-0710", "2024-07-10", "09:25:00", "range",
       "Crooks buys a SwissGear backpack at a store in Bethel Park; he also searches 'weather in Butler'. "
       "The Secret Service counter-sniper advance officer arrives at the site the same day.",
       "Crooks; USSS counter-sniper team leader", "Bethel Park, PA", "documented",
       [("HTF", "p. 17; App. V p. 190 (09:25-09:48)"), ("FBI-0828", ""), ("IRP", "App. A p. ii")],
       time_end="09:48:00", phase="before"),
    ev("pre-0712", "2024-07-12", "14:43:00", "range",
       "Crooks practises at the Clairton Sportsmen's Club rifle range, with what the FBI believes was the "
       "same rifle.",
       "Crooks", "Clairton Sportsmen's Club, Clairton, PA", "documented",
       [("HTF", "p. 17; App. V p. 192 (14:43-16:04)"), ("HSGAC24", "p. 72: range log sign-in 2:45 pm"),
        ("FBI-0729", "Rojek remarks")], time_end="16:04:00", phase="before"),

    # ------------------------------------------------------------------ 13 July, morning
    ev("am-briefings", D13, "09:00:00", "approx",
       "Butler County ESU briefs local tactical units (Butler ESU, Beaver ESU, Washington SWAT); Secret Service "
       "not present. The Secret Service holds its own post-stander briefing at 10:00.",
       "Butler ESU; USSS", "Butler Farm Show", "documented",
       [("IRP", "App. A p. iii"), ("HTF", "p. 18; App. V p. 192 (09:15)")],
       alt=[{"time": "09:15:00", "src": "HTF App. V p. 192"}, {"time": "09:30:00", "src": "HTF p. 18 fn. 108"}],
       phase="morning"),
    ev("am-ladder", D13, "09:26:00", "minute",
       "Crooks buys a 5.5-foot (5 ft 5 in) ladder at a hardware store in Bethel Park. The FBI says the ladder "
       "was never taken to Butler; it was left near his home, about 50 miles away.",
       "Crooks", "Bethel Park, PA", "documented",
       [("HTF", "App. V p. 192; p. 25 ('around 9:30')"), ("FBI-0729", "Rojek remarks: ladder not used")],
       phase="morning"),
    ev("am-snipers-in", D13, "10:30:00", "approx",
       "The last of the three local counter-snipers (one Butler ESU, two Beaver ESU) is inside the AGR "
       "building, behind second-floor windows overlooking the risers, stage and crowd field.",
       "local snipers", "AGR building, 2nd floor", "documented",
       [("IRP", "p. 7 and fn. 23; App. A p. iii"), ("USSS-MAR", "Sept 2024 summary")], phase="morning"),
    ev("am-visit2", D13, "10:58:00", "range",
       "Crooks is back near the Butler Farm Show for about an hour (second scouting trip), then drives home.",
       "Crooks", "Butler Farm Show vicinity", "documented",
       [("HSGAC24", "p. 72: PSP phone data 10:58-11:50"), ("HTF", "p. 25: around 11:00, about 70 minutes; "
        "App. V p. 193: 10:59-11:05 drove near the Farm Show"), ("FBI-0729", "Rojek: ~11:00, over an hour")],
       alt=[{"time": "10:00:00", "src": "FBI-ABBATE (written statement: 'approximately 10 a.m.', ~70 min)"}],
       time_end="11:50:00", phase="morning"),
    ev("am-cuas-down", D13, "11:30:00", "approx",
       "The Secret Service counter-drone (C-UAS) detection system is found to be inoperable; the operator "
       "troubleshoots with the vendor for hours.",
       "USSS C-UAS operator", "USSS Security Room", "documented",
       [("HTF", "p. 22"), ("IRP", "App. A p. iii"), ("OIG26", "pp. 14-16")], phase="morning"),
    ev("am-gates", D13, "12:30:00", "minute",
       "Site opens to staff and vendors (12:30); magnetometers open to the public at 13:00. About 15,000 "
       "attend; temperatures near 95 F.",
       "USSS", "Butler Farm Show", "documented",
       [("HTF", "pp. 19, 23"), ("ROWE", "p. 5"), ("IRP", "App. A p. iii")], phase="morning"),

    # ------------------------------------------------------------------ 13 July, afternoon
    ev("pm-rifle", D13, "13:30:00", "approx",
       "At home, Crooks' father gives him the rifle (legally transferred to him the year before); Crooks says "
       "he is going to the local range. He leaves about 13:45.",
       "Crooks; his father", "Crooks home, Bethel Park", "documented",
       [("HTF", "p. 25; App. V p. 194 and fn. 55"), ("FBI-ABBATE", ""), ("FBI-0729", "Rojek remarks")],
       note="The Task Force notes it was misreported that Crooks 'took' his father's gun.", phase="afternoon"),
    ev("pm-ammo", D13, "13:47:00", "range",
       "Crooks buys 50 rounds of Hornady .223 Remington full-metal-jacket ammunition at a store in Bethel "
       "Park, on his way to Butler.",
       "Crooks", "Bethel Park, PA (store not named in the official record)", "documented",
       [("HTF", "p. 25 (between 1:47 and 1:55 pm); p. 144; App. V p. 194 (13:54)"),
        ("FBI-ABBATE", "about 25 minutes after 1:30 pm")], time_end="13:55:00", phase="afternoon"),
    ev("pm-staging", D13, "15:37:00", "minute",
       "Crooks' phone location data puts him in the vicinity of the 'staging location'.",
       "Crooks", "near the rally site", "documented", [("HTF", "App. V p. 194 (PSP)")], phase="afternoon"),
    ev("pm-arrive", D13, "15:48:00", "minute",
       "Crooks arrives back near the Butler Farm Show grounds and parks.",
       "Crooks", "near the AGR complex (car later found on Whitestown Road)", "documented",
       [("HTF", "p. 25 (3:48)"), ("IRP", "App. A p. iii (3:49)"), ("FBI-0729", "Rojek: approximately 3:45")],
       alt=[{"time": "15:45:00", "src": "FBI-0729"}, {"time": "15:49:00", "src": "IRP"}], phase="afternoon"),
    ev("pm-drone", D13, "15:51:00", "minute",
       "Crooks flies a DJI drone (logged as flight #17) for 11 min 52 s, about 200 yards from the grounds, "
       "live-streaming to his controller; its camera could view the stage and the AGR roof. The Secret "
       "Service counter-drone system is down and never detects it.",
       "Crooks", "near the Butler Farm Show", "documented",
       [("HTF", "p. 149 (flight #17, 3:51 pm, 11 min 52 s); p. 23"), ("FBI-0828", "Rojek: 3:51-4:02 pm"),
        ("FBI-ABBATE", "3:51, ~200 yards, live streaming"), ("OIG26", "p. 12: 3:51-4:00, 471 yards from the "
        "stage; p. 15: 102 ft altitude")],
       time_end="16:02:52", note="DHS OIG gives 3:51-4:00 ('almost 9-minute flight'); the FBI lab data "
       "(via the Task Force) gives 11 min 52 s. End time 16:02:52 = 15:51:00 + 11:52 (estimated).",
       phase="afternoon"),
    ev("pm-drive", D13, "16:02:00", "approx",
       "After the drone flight Crooks leaves in his car and drives around the area for a while.",
       "Crooks", "vicinity", "documented", [("FBI-0729", "Rojek remarks")], phase="afternoon"),
    ev("pm-cs3-off", D13, "16:19:00", "minute",
       "One of the three local snipers in the AGR building (Beaver ESU team leader) goes off shift and leaves.",
       "Beaver ESU sniper team leader", "AGR building", "documented",
       [("IRP", "App. A p. iii"), ("HTF", "p. 28 ('1619')")], phase="afternoon"),
    ev("pm-tfr", D13, "16:20:00", "minute",
       "FAA temporary flight restriction over the Farm Show begins (planned 16:20-18:15).",
       "FAA / USSS", "Butler Farm Show", "documented",
       [("OIG26", "p. 12 fn. 17; App. E p. 52"), ("HTF", "App. V p. 194")], phase="afternoon"),
    ev("pm-trump-lands", D13, "16:25:00", "minute",
       "Trump lands in Pittsburgh; the motorcade leaves the airport at 16:27.",
       "Trump; USSS detail", "Pittsburgh airport", "documented",
       [("IRP", "App. A p. iv"), ("HTF", "p. 24 (left airport 4:27)")], phase="afternoon"),
    ev("pm-1626-text", D13, "16:26:00", "minute",
       "The departing Beaver ESU sniper texts the two snipers still in the AGR building that someone had "
       "'snuck in and parked by our cars' and was sitting on a picnic table about 50 yards to the right of "
       "the exit, having seen him carry his rifle to his car.",
       "Beaver ESU sniper team leader", "AGR parking lot", "documented",
       [("HSGAC24", "p. 74"), ("IRP", "App. A p. iv; p. 8 fn. 27-28"), ("GAO25", "p. 12")],
       note="FBI later found digital evidence that Crooks was near the airstrip, about half a mile away, "
            "at 4:26 pm (FBI-0828); whether the person in this text was Crooks is unresolved (the IRP says "
            "'potentially').", phase="afternoon"),
    ev("pm-1626-crooks", D13, "16:26:00", "approx",
       "FBI digital-evidence review places Crooks near the Farm Show airstrip, walking past a row of vendors "
       "outside the secure perimeter, about half a mile from the AGR grounds (the IRP cites CNN video of him in "
       "the vendor area).",
       "Crooks", "vendor row by the airstrip", "documented",
       [("FBI-0828", "Rojek remarks"), ("HTF", "p. 25"), ("IRP", "App. A p. v")], phase="afternoon"),
    ev("pm-cuas-up", D13, "16:29:00", "minute",
       "Counter-drone system working again after an ethernet cable is replaced (operator notifies the detail "
       "at 16:33). It records no alerts before the shots.",
       "USSS C-UAS operator", "USSS Security Room", "documented",
       [("OIG26", "p. 16 (4:20 fix, 4:29 on)"), ("IRP", "App. A p. v (4:33)"), ("HTF", "p. 23")],
       phase="afternoon"),
    ev("pm-cs-up", D13, "16:30:00", "approx",
       "The two two-man Secret Service counter-sniper teams take position on the two barn roofs behind the "
       "stage: Hercules 1 on the south barn, Hercules 2 on the north barn.",
       "USSS counter-snipers", "barn roofs behind the stage", "documented",
       [("IRP", "p. 7; App. A p. v"), ("HSGAC24", "p. 51")],
       alt=[{"time": "17:00:00", "src": "HTF p. 20 (team leader recalled about 5:00 pm)"}], phase="afternoon"),
    ev("pm-qrf-sees", D13, "16:30:00", "approx",
       "A Butler ESU operator by the north barn (facing the AGR building) notices Crooks sitting on a short "
       "concrete wall outside the AGR building, away from the crowd and looking at the sniper windows.",
       "Butler ESU operator ('Op. 2' / 'Butler QRF officer')", "AGR complex, seen from near the north barn",
       "documented", [("IRP", "App. A p. v"), ("HTF", "p. 26 (4:30-5:00)")], phase="afternoon"),
    ev("pm-car-trips", D13, "16:44:00", "range",
       "Crooks returns to his car (parked on Whitestown Road near AGR) several times; the car holds two "
       "improvised explosive devices and the drone.",
       "Crooks", "Whitestown Road", "documented", [("HTF", "p. 40 (FBI timeline)")], time_end="17:47:00",
       phase="afternoon"),
    ev("pm-1650", D13, "16:50:00", "approx",
       "The Butler ESU sniper inside the AGR building sees Crooks walking around, looking up at his window, "
       "then stepping in under it against the wall out of sight.",
       "Butler ESU sniper (AGR)", "AGR building exterior", "documented",
       [("IRP", "App. A p. v"), ("HTF", "p. 27 ('slightly prior to 5:00')")], phase="afternoon"),
    ev("pm-1700", D13, "17:00:00", "approx",
       "Three local officers have independently noticed Crooks by about this time. Separately, a PSP trooper "
       "reports several people loitering near the northern fence line (two men in red and yellow shirts).",
       "local officers; PSP", "AGR side of the site", "documented",
       [("HTF", "p. 25; App. V p. 195")], phase="afternoon"),
    ev("pm-1710", D13, "17:10:00", "approx",
       "Crooks walks past an AGR building looking up at the second-floor sniper windows; the Beaver ESU "
       "sniper calls out that he is back and has a rangefinder. HSGAC counts this as the first confirmed "
       "law-enforcement sighting, 1 h 1 min before the shooting.",
       "Beaver ESU sniper (asst. team lead) and Butler ESU sniper", "AGR building", "documented",
       [("HSGAC24", "p. 75"), ("HTF", "p. 29; App. V p. 195"), ("FBI-ABBATE", "~5:10")],
       note="The Beaver sniper later recalled first seeing the rangefinder after 5:30; the Task Force notes "
            "the 5:15 texts already mention it.", phase="afternoon"),
    ev("pm-1714-photos", D13, "17:14:00", "minute",
       "The Beaver ESU sniper photographs Crooks twice (from behind, then side-on) as he sits on a 2.5-3 ft "
       "concrete wall at the south-west corner of the AGR building, scrolling his phone, directly below the "
       "sniper.",
       "Beaver ESU sniper (asst. team lead)", "low wall, SW corner of the 2nd AGR building", "documented",
       [("HTF", "pp. 28-29; App. V p. 195"), ("HSGAC24", "p. 75"), ("FBI-ABBATE", "~5:14")],
       phase="afternoon"),
    ev("pm-1715-texts", D13, "17:15:00", "minute",
       "The Butler ESU sniper texts a Butler ESU operator by the north barn: long hair, gray T-shirt, "
       "white/khaki shorts, by the AGR building - 'He has a range finder.' The operator does not see the "
       "texts until about 17:40.",
       "Butler ESU sniper -> Butler ESU operator", "AGR building -> north barn", "documented",
       [("HTF", "pp. 29-30, 33; App. V p. 195")], phase="afternoon"),
    ev("pm-bike", D13, "17:25:00", "approx",
       "The Beaver sniper photographs a bicycle and backpack under a tree by a picnic table; the FBI later "
       "establishes they were not Crooks'.",
       "Beaver ESU sniper", "AGR grounds", "documented",
       [("HTF", "p. 31 (~5:25); App. V p. 195 (17:28)"), ("FBI-0729", "items not Crooks'")],
       alt=[{"time": "17:28:00", "src": "HTF App. V"}], phase="afternoon"),
    ev("pm-rangefinder", D13, "17:25:00", "range",
       "Crooks is watched through binoculars: browsing news on his phone, then putting it away and looking "
       "through a rangefinder toward the stage.",
       "Crooks; Beaver ESU sniper", "next to the AGR building", "documented",
       [("IRP", "App. A p. v (5:25-5:30)"), ("HSGAC24", "p. 75 (5:32)"), ("FBI-ABBATE", "~5:32"),
        ("HTF", "pp. 30-31")], time_end="17:32:00", phase="afternoon"),
    ev("pm-motorcade", D13, "17:33:00", "minute",
       "Trump's motorcade arrives; he goes to the hold tent and meets supporters backstage.",
       "Trump; USSS detail", "Butler Farm Show, backstage", "documented",
       [("HTF", "p. 24; App. V p. 196"), ("IRP", "App. A p. vi"), ("ROWE", "p. 5 (~5:30)")],
       note="DHS OIG: about an hour late (OIG26 p. 52).", phase="afternoon"),
    ev("pm-1738-text", D13, "17:38:00", "minute",
       "The Beaver sniper sends the two photos to the local sniper group text: 'Kid learning [lurking] around "
       "building we are in. AGR I believe it is. I did see him with a rangefinder looking towards stage... If "
       "you wanna notify SS snipers... I lost sight of him...' A Butler Township patrolman gets it and tells "
       "the Secret Service post-stander at the Brady Paul Lane gate.",
       "Beaver ESU sniper; local snipers; BTPD patrolman", "AGR building; motorcade gate", "documented",
       [("HTF", "pp. 33-35; App. V p. 196"), ("HSGAC24", "pp. 75-76 (scan of the texts)"),
        ("IRP", "App. A p. vi"), ("FBI-ABBATE", "~5:38")],
       alt=[{"time": "17:34:00", "src": "HTF App. V p. 196 (photos sent to Butler ESU CAT members)"}],
       phase="afternoon"),
    ev("pm-1740", D13, "17:40:00", "minute",
       "Local sniper team leader replies 'Call it in to command and have a uniform check it out.' The Butler "
       "ESU operator phones the AGR sniper (call log 17:39) and says he saw Crooks heading toward the Sheetz.",
       "Butler ESU sniper team leader; Butler ESU operator", "-", "documented",
       [("HSGAC24", "p. 76 (scan)"), ("HTF", "p. 33; App. V p. 196"), ("IRP", "App. A p. vi")],
       phase="afternoon"),
    ev("pm-1742-radio", D13, "17:42:58", "second", clock="radio log (Ops-4)",
       text="First radio call: the Beaver sniper reports on the local ESU channel a young white male with long "
            "hair lurking around the AGR building, seen with a rangefinder sighting the stage, now out of sight, "
            "plus the unattended bike and backpack. The ESU commander acknowledges and says someone will be sent.",
       who="Beaver ESU sniper; Butler ESU commander", where="AGR building / local command trailer",
       status="documented",
       src=[("IRP", "App. A p. vi"), ("HSGAC24", "pp. 76-77"), ("OIG26", "p. 26 fig. 15"),
            ("HTF", "App. V p. 196")], phase="search"),
    ev("pm-1744", D13, "17:44:00", "minute",
       "The ESU commander phones the PSP sergeant in the Secret Service Security Room, who passes it on aloud "
       "to the Security Room SAIC (told: outside the perimeter). HSGAC calls this the first confirmed "
       "communication to the Secret Service, about 27 minutes before the shooting.",
       "Butler ESU commander; PSP sergeant; USSS Security Room SAIC", "local trailer -> USSS Security Room",
       "documented", [("HSGAC24", "p. 77"), ("IRP", "App. A p. vii"), ("HTF", "p. 35")], phase="search"),
    ev("pm-1745", D13, "17:45:00", "minute",
       "The Butler ESU sniper team leader texts the description and photos to the Secret Service counter-sniper "
       "team leader on the south barn (Hercules 1). The commander radios 'PSP and Sheriffs should be en route'; "
       "a sheriff's deputy broadcasts a look-out on the sheriff's channel.",
       "local sniper TL -> USSS CS TL; ESU commander; sheriff's deputy", "-", "documented",
       [("HSGAC24", "pp. 77-78"), ("IRP", "App. A p. vii"), ("ROWE", "p. 5"), ("HTF", "p. 36; App. V p. 197")],
       phase="search"),
    ev("pm-1746", D13, "17:46:00", "minute",
       "The USSS counter-sniper team leader replies 'Roger. I'll notify teams on AGR side.' A sheriff's deputy "
       "and PSP troopers start searching.",
       "USSS CS team leader; PSP; sheriff's deputy", "-", "documented",
       [("HTF", "App. V p. 197; p. 39"), ("HSGAC24", "p. 78"), ("IRP", "App. A p. vii")], phase="search"),
    ev("pm-1748", D13, "17:48:00", "minute",
       "The local sniper team leader confirms on the radio that the Secret Service counter-snipers have been "
       "told; a PSP trooper and the Secret Service protective-intelligence agent set out to find Crooks.",
       "local sniper TL; PSP; USSS PI agent", "-", "documented",
       [("IRP", "App. A p. vii"), ("HTF", "App. V p. 197")], phase="search"),
    ev("pm-1749", D13, "17:49:00", "minute",
       "Photos reach the Security Room (PSP sergeant -> C-UAS agent). Radio traffic adds that he 'had a "
       "rangefinder in a backpack, suspicious in nature'.",
       "PSP sergeant; USSS C-UAS agent", "USSS Security Room", "documented",
       [("IRP", "App. A p. vii"), ("OIG26", "p. 26 fig. 15"), ("HTF", "App. V p. 198; p. 36 (5:51)")],
       phase="search"),
    ev("pm-1752", D13, "17:52:58", "second", clock="USSS e-mail header",
       text="The USSS counter-sniper team leader e-mails 'Local CS BOLO' with the two photos to the other three "
            "Secret Service counter-snipers. The counter-sniper response agent is also told and starts looking.",
       who="USSS CS team leader; C-UAS agent; CS response agent", where="south barn roof; Security Room",
       status="documented",
       src=[("HSGAC24", "p. 53 (e-mail image, sent 5:52:58 PM)"), ("HTF", "p. 36; App. V p. 198"),
            ("IRP", "App. A pp. vii-viii")],
       alt=[{"time": "17:53:00", "src": "ROWE p. 5; HSGAC25 p. 18 (shooter-to-be first read it at 5:53)"}],
       phase="search"),
    ev("pm-1754", D13, "17:54:00", "minute",
       "The ESU commander broadcasts Crooks' description to Butler Township units on traffic posts; an "
       "officer answers that a PSP unit is at the water tower and another officer looked but did not see him.",
       "Butler ESU commander; BTPD", "local radio", "documented",
       [("HSGAC24", "p. 79"), ("IRP", "App. A p. viii")], phase="search"),
    ev("pm-1755", D13, "17:55:00", "minute",
       "Two plainclothes PSP officers at the Sheetz station (about 500 yards north-east of AGR) are sent on "
       "foot to the AGR building.",
       "PSP", "Sheetz -> AGR", "documented", [("IRP", "App. A p. viii; p. 8 fn. 29"), ("HSGAC24", "p. 78 (5:47)")],
       phase="search"),
    ev("pm-1756", D13, "17:56:00", "approx",
       "Crooks is seen walking near the AGR buildings carrying a backpack.", "Crooks", "AGR buildings",
       "documented", [("FBI-0729", "Rojek remarks"), ("GAO25", "p. 12")], phase="search"),
    ev("pm-1800", D13, "18:00:00", "approx",
       "Local law enforcement sees Crooks going into an alcove between the AGR buildings (GAO). PSP troopers "
       "arrive at the AGR complex to search (OIG).",
       "Crooks; PSP", "alcove between AGR buildings", "documented",
       [("GAO25", "p. 12"), ("OIG26", "p. 20 fig. 11")], phase="search"),
    ev("pm-1802-radio", D13, "18:02:00", "minute",
       "The Beaver sniper radios that the subject is between the AGR buildings with a backpack and 'just went "
       "toward Sheetz'; the OIG calls this an erroneous report that he was moving away. Officers lose sight "
       "of him from about 18:02 to 18:08.",
       "Beaver ESU sniper", "AGR complex", "documented",
       [("IRP", "App. A p. ix"), ("HSGAC24", "pp. 79-80"), ("OIG26", "p. 20 fig. 11"),
        ("FBI-ABBATE", "lost sight ~6:02-6:08")], phase="search"),
    ev("pm-trump-stage", D13, "18:02:00", "minute",
       "Trump walks out to the podium.",
       "Trump", "stage", "documented",
       [("HTF", "App. V p. 199 (PSP)"), ("SHRG", "p. 37 (Sen. Lee: 6:02)")],
       alt=[{"time": "18:00:00", "src": "ROWE p. 5; HSGAC24 p. 79 (approx.)"},
            {"time": "18:03:00", "src": "IRP p. 9 and App. A p. ix (approx.)"}], phase="search"),
    ev("pm-1803", D13, "18:03:00", "minute",
       "The commander phones the 18:02 report to the PSP sergeant, who tells a trooper 'that guy's back... "
       "headed towards the Sheetz'.", "Butler ESU commander; PSP", "-", "documented",
       [("IRP", "App. A p. ix"), ("HSGAC24", "p. 80")], phase="search"),
    ev("pm-1804", D13, "18:04:00", "minute",
       "The PI agent receives Crooks' photo by text; the sheriff's channel repeats that he is headed toward "
       "the Sheetz.", "USSS PI agent; sheriff's deputy", "-", "documented",
       [("IRP", "App. A p. ix"), ("HSGAC24", "p. 80"), ("HTF", "App. V p. 199")], phase="search"),
    ev("pm-speech", D13, "18:05:00", "approx",
       "Trump begins speaking.", "Trump", "podium", "documented",
       [("HTF", "App. V p. 199 (FBI)"), ("IRP", "p. 9 ('by approximately 6:05')")], phase="speech"),
    ev("pm-climb", D13, "18:05:00", "approx",
       "Crooks pulls himself up onto the AGR roof using air-conditioning (HVAC) units and a pipe in an alcove / "
       "interior courtyard on the north part of the complex, captured on a local business's security camera.",
       "Crooks", "A/C units in an alcove, north end of the AGR complex", "documented",
       [("FBI-0828", "Rojek: ~6:05, local business video"), ("FBI-0729", "HVAC equipment and a pipe"),
        ("HTF", "p. 40 and fig. 5"), ("IRP", "App. A p. ix (6:06)"), ("HSGAC24", "pp. 23, 80"),
        ("FBI-PHOTOS", "A/C unit photo: the tan machine at far right")],
       alt=[{"time": "18:06:00", "src": "FBI-ABBATE; IRP"}],
       note="Rep. Higgins re-enacted the climb onto the A/C unit (HTF p. 236). No ladder was used.",
       phase="speech"),
    ev("pm-roofs", D13, "18:05:00", "range",
       "Crooks moves south across several connected AGR roofs (the HSGAC staff counted three roof peaks; he "
       "fired from the one nearest the stage), carrying his backpack. Witnesses describe him running and "
       "walking; 'crawling' is not in the official record.",
       "Crooks", "AGR roofs, north -> south", "documented",
       [("FBI-0828", "6:05-6:08, local business video, dash-cam and body-cam"), ("HSGAC24", "pp. 57, 80"),
        ("HTF", "p. 43 (detective: running north to south)")], time_end="18:08:00", phase="speech"),
    ev("pm-0606-picnic", D13, "18:06:00", "approx",
       "The Beaver sniper recalls seeing Crooks at the picnic table about 18:06-18:07 grab his backpack and run "
       "between the buildings. (Recollection; conflicts with the FBI's 18:05 climb time.)",
       "Beaver ESU sniper", "AGR picnic table", "documented", [("HTF", "p. 38")],
       note="Probably earlier than recalled; treat the time as uncertain.", phase="speech"),
    ev("pm-3oclock", D13, "18:06:00", "range",
       "A Hercules 2 counter-sniper (north barn) sees two white police vehicles pull into the AGR lot and an "
       "officer moving urgently, and radios: 'Security Room from Hercules, locals are working something at "
       "the three o'clock, approximately 200 yards out.' The Security Room repeats it to post standers.",
       "USSS counter-sniper (Hercules 2)", "north barn roof", "documented",
       [("HSGAC25", "p. 18 (between 6:06 and 6:09)"), ("HSGAC24", "pp. 54, 81"),
        ("IRP", "App. A p. x (6:10; first said 9 o'clock, then corrected to 3 o'clock)"),
        ("HTF", "App. V p. 200 (18:10); p. 70 (~6:09)")], time_end="18:10:00", phase="speech"),
    ev("pm-0808-roof", D13, "18:08:20", "second", clock="radio log",
       text="A Butler Township patrolman searching the tree line (100+ yards from the buildings) radios "
            "'someone's on the roof', then 'I have someone on the roof with white shorts'; the ESU commander "
            "confirms it is not police.",
       who="BTPD patrolman", where="power line / tree line, 100+ yd from the AGR buildings", status="documented",
       src=[("IRP", "App. A p. ix (6:08:20)"), ("HSGAC24", "pp. 81-82 (6:08:32)"), ("HTF", "pp. 41-42"),
            ("OIG26", "p. 26 fig. 15")],
       alt=[{"time": "18:08:32", "src": "HSGAC24 pp. 81-82"}], phase="speech"),
    ev("pm-0808-dash", D13, "18:08:34", "second", clock="BTPD dash camera (Unit 5-1)",
       text="Butler Township dash-cam (unit 5-1) appears to show Crooks traversing the AGR roof (18:08:34-18:08:46).",
       who="Crooks", where="AGR roof", status="documented",
       src=[("HSGAC24", "p. 23 fn. 87; p. 57 fn. 271"), ("FBI-0729", "~6:08 dash-cam")],
       time_end="18:08:46", phase="speech"),
    ev("pm-0809", D13, "18:09:00", "minute",
       "The patrolman radios 'We got him... he's right straight in front of me by the pine tree standing "
       "upwards. He has a backpack', then 'Lost sight of him'. The ESU commander phones the PSP sergeant in "
       "the Security Room that the man is on the AGR roof; a PSP car and a Butler Township detective drive "
       "from the water tower toward AGR (PSP dash-cam shows Crooks crossing the roof).",
       "BTPD; Butler ESU commander; PSP", "AGR complex; USSS Security Room", "documented",
       [("HSGAC24", "p. 82"), ("IRP", "App. A pp. ix-x"), ("HTF", "p. 42; App. V p. 200"),
        ("OIG26", "p. 27")], note="The Security Room SAIC says he never heard 'man on a roof' (HTF p. 104).",
       phase="speech"),
    ev("pm-0810-surround", D13, "18:10:00", "minute",
       "Sheriff's channel: 'State Police and [Butler Township] units have AGR surrounded. They are looking for "
       "him.' Officers run toward the building, some with hands on or drawing pistols; spectators near AGR "
       "turn to watch and some run away.",
       "PSP; BTPD; sheriff", "AGR complex", "documented",
       [("HSGAC24", "pp. 55, 82-84"), ("IRP", "App. A p. x"), ("HTF", "p. 45")], phase="speech"),
    ev("pm-0810-cs", D13, "18:10:08", "second", clock="BTPD body camera",
       text="Body-cam shows the Hercules 1 counter-snipers on the south barn turning to face the AGR building "
            "(18:10:08-18:10:17); they set rifles on tripods on the roof peak and search through their scopes.",
       who="USSS Hercules 1 (south barn)", where="south barn roof", status="documented",
       src=[("HSGAC24", "pp. 54, 82"), ("HTF", "p. 49")], time_end="18:10:17", phase="speech"),
    ev("pm-0810-detail", D13, "18:10:00", "minute",
       "The Trump detail SAIC sends the site agent to find out what the 3 o'clock issue is; she phones her "
       "counterpart in the Security Room (TF: 18:11). The counter-sniper response agent is told by phone that "
       "the man is on the AGR roof.",
       "USSS detail SAIC; site agent; C-UAS agent; CS response agent", "near the stage; Security Room",
       "documented", [("IRP", "App. A p. x"), ("HTF", "p. 45; App. V p. 201"), ("ROWE", "p. 6")],
       phase="speech"),
    ev("pm-boost", D13, "18:10:30", "approx",
       "A Butler Township patrolman boosts a Butler Township detective (who had come to the south-east "
       "corner of AGR) up to the roof edge. The detective sees Crooks lying prone facing the stage, 5-6 ft away; Crooks "
       "turns and points the rifle at him; with only his fingertips on the edge, the detective drops back to "
       "the ground. He saw a backpack and spare magazines.",
       "BTPD detective; BTPD patrolman; Crooks", "edge of the AGR roof (exact spot not documented)", "documented",
       [("HTF", "pp. 43-44; App. V p. 201"), ("HSGAC24", "p. 83 (5-6 ft)"), ("IRP", "App. A p. x"),
        ("FBI-0729", "boosted by another officer")],
       note="Time placed between the 18:10 events and the detective's 18:11:03 radio call (estimated). "
            "FBI SAC Rojek put this attempt at about 6:09 (FBI-0828); FBI said shots came 25-30 s after "
            "the encounter. No ladder was involved in the boost.", phase="speech"),
    ev("pm-110303", D13, "18:11:03", "second", clock="radio log (Ops-3)",
       text="The detective radios: 'He's armed; I saw him, he's laying down.'",
       who="BTPD detective", where="ground below the AGR roof", status="documented",
       src=[("IRP", "App. A p. x"), ("HSGAC24", "p. 83"), ("SHRG", "pp. 38, 50 (Abbate: 6:11:03)"),
            ("OIG26", "p. 26 fig. 15")], phase="speech"),
    ev("pm-110309", D13, "18:11:09", "second", clock="radio log (Ops-3)",
       text="'He's got a long gun.' None of the three local 'long gun' transmissions reaches the Secret Service.",
       who="BTPD detective", where="below the AGR roof", status="documented",
       src=[("IRP", "App. A p. x"), ("OIG26", "p. 25"), ("SHRG", "p. 50 (Abbate: about 6:11:11)")],
       alt=[{"time": "18:11:11", "src": "SHRG p. 50"}], phase="speech"),
    ev("pm-110325", D13, "18:11:25", "second", clock="radio log (Ops-4)",
       text="ESU commander: 'QRF from command, you need to deploy to the AGR building; [Butler Township] has a "
            "male on the roof with a long gun...' The OIG's transcription of this traffic ends '...they have "
            "made contact with him. Shots fired!'",
       who="Butler ESU commander", where="local command trailer", status="documented",
       src=[("IRP", "App. A p. x"), ("OIG26", "p. 26 fig. 15")],
       note="HSGAC24 (p. 84) puts the first volley at 'approximately 6:11:25', apparently from the first "
            "radio time in the window 6:11:25-6:11:34; the IRP log shows 6:11:25 was this pre-shot call.",
       phase="speech"),

    # ------------------------------------------------------------------ the shooting (T0 = first shot)
    ev("shot-1", D13, "18:11:32", "approx", t_rel_s=0.0, clock="radio-log basis (see clock_notes)",
       text="Crooks fires his first shot from a prone position on the AGR roof. The opening volley is three "
            "shots; one of them grazes Trump's right ear (which one is not established by the FBI).",
       who="Crooks", where="AGR Building 6 roof, peak nearest the stage", status="documented",
       src=[("HTF", "App. V p. 201 (18:11:32)"), ("ROWE", "p. 6"), ("IRP", "App. A p. xii"),
            ("FBI-0729", "25-30 s after the officer encounter")],
       alt=[{"time": "18:11:25", "src": "HSGAC24 p. 84 ('approximately'; see note on pm-110325)"},
            {"time": "18:12:00", "src": "SHRG p. 52 (Sen. Kennedy said 6:12; not a finding)"}],
       note="Uncertainty about +/-2 s on the radio-log clock: the commander's 18:11:25 call ends with 'shots "
            "fired', and the first 'shots fired' call is logged at 18:11:33.", phase="shooting"),
    ev("shot-2", D13, "18:11:32", "relative", t_rel_s=0.85,
       text="Second shot, 0.85 s after the first.", who="Crooks", where="AGR roof", status="documented",
       src=[("HTF-HIGGINS", "p. 213 (audio-video lab study)")], phase="shooting"),
    ev("shot-3", D13, "18:11:33", "relative", t_rel_s=1.55,
       text="Third shot, 1.55 s after the first (0.69-0.70 s after the second).", who="Crooks", where="AGR roof",
       status="documented", src=[("HTF-HIGGINS", "p. 213")], phase="shooting"),
    ev("radio-shotsfired", D13, "18:11:33", "second", clock="radio log (Ops-3)",
       text="First local radio call of shots fired: 'Shots fired; shots fired roof of AGR.'",
       who="local officer", where="AGR area", status="documented",
       src=[("IRP", "App. A p. xi"), ("HSGAC24", "p. 84")], phase="shooting"),
    ev("trump-down", D13, "18:11:33", "relative", t_rel_s=1.5,
       text="Within a second or two of the first shots Trump puts his hand to his right ear and goes down behind "
            "the podium. Within about 2-3 seconds detail agents rush the stage and cover him with their bodies.",
       who="Trump; USSS detail agents (incl. SAIC and ASAIC of the Trump detail)", where="podium",
       status="documented", src=[("IRP", "App. A p. xii"), ("ROWE", "p. 6 (within three seconds)"),
                                 ("HTF", "p. 50; App. V p. 201")],
       note="t_rel_s 1.5 = midpoint of 'a second or two' (estimated).", phase="shooting"),
    ev("shots-4-8", D13, "18:11:36", "relative", t_rel_s=4.34,
       text="Second volley of five shots at +4.34, +4.60, +4.78, +4.96 and +5.12 s (gaps 0.27, 0.18, 0.18, "
            "0.16 s), fired after the agents had covered Trump; Higgins says Crooks lowered his aim.",
       who="Crooks", where="AGR roof", status="documented",
       src=[("HTF-HIGGINS", "pp. 213-215"), ("HTF", "App. V p. 201 (18:11:36: five more shots)"),
            ("ROWE", "p. 6 (shots 4-8 'over the next several seconds')"), ("IRP", "App. A p. xii")],
       time_end="18:11:37", phase="shooting"),
    ev("shot-9", D13, "18:11:38", "relative", t_rel_s=5.89,
       text="A Butler ESU counter-assault team leader, standing in the open field about 50 ft in front of the "
            "northernmost barn, fires one round at Crooks through the red-dot sight of his M4-type rifle "
            "(about 0.77 s after Crooks' eighth shot). Crooks stops firing and drops below the ridge. Whether "
            "this round hit Crooks or his rifle is disputed.",
       who="Butler ESU CAT team leader (local officer)", where="field in front of Building 16 (north barn), "
       "about 115 yd from Crooks", status="documented",
       src=[("HTF-HIGGINS", "pp. 212-217"), ("HTF", "pp. 47, 143; App. V pp. 201-202"),
            ("HSGAC24", "pp. 84-85"), ("IRP", "p. 9 fn. 31; App. A p. xii fn. 7"), ("FBI-0828", "Q&A")],
       note="HTF body text says he fired after hearing the first volley of three; his own account (HSGAC24, "
            "Higgins) is that he fired right after seeing Crooks' eighth shot.", phase="shooting"),
    ev("shot-10", D13, "18:11:47", "approx", t_rel_s=15.5,
       text="The Secret Service counter-sniper on the south barn (Hercules 1) fires one round from his "
            "tripod-mounted bolt-action rifle and kills Crooks with a single shot to the head. He had Crooks in "
            "his scope for 'mere seconds'; his team leader had just given a wind call.",
       who="USSS counter-sniper (Hercules 1 sergeant-technician)", where="south barn roof behind the stage",
       status="documented",
       src=[("ROWE", "p. 6 (15.5 s after the first shot)"), ("HTF", "pp. 48-49, 137-138; App. V p. 202 (18:11:47)"),
            ("SHRG", "p. 53 (Rowe: within 15.5 s)"), ("HSGAC24", "p. 59"), ("IRP", "p. 9; App. A p. xii (15-16 s)"),
            ("FBI-0828", "autopsy: single gunshot wound to the head")],
       alt=[{"t_rel_s": 15.94, "src": "HTF-HIGGINS p. 218"}, {"time": "18:11:40", "src": "HSGAC24 p. 86 (approx.)"}],
       phase="shooting"),
    ev("cat-stage", D13, "18:12:02", "relative", t_rel_s=30,
       text="Secret Service counter-assault team ('Hawkeye') members are on the stage; at about +33 s agents "
            "call 'Hawkeye's here'.", who="USSS CAT", where="stage", status="documented",
       src=[("IRP", "App. A p. xii")], phase="aftermath"),
    ev("radio-down", D13, "18:12:11", "second", clock="radio log (Ops-4)",
       text="'Shooter is down, 10 Sierra 3, shooter is down' (the Beaver sniper in the AGR building); command "
            "copies at 18:12:18. ATF critical response starts at 18:12.",
       who="Beaver ESU sniper; Butler ESU commander", where="AGR building", status="documented",
       src=[("IRP", "App. A p. xi"), ("HSGAC24", "p. 86 (6:12)"), ("HTF", "App. V p. 202")], phase="aftermath"),
    ev("stage-clear", D13, "18:12:17", "relative", t_rel_s=45,
       text="On stage, agents call 'shooter's down' / 'we're good' (+45 s), 'are we good to move' (+47 s), and "
            "'we're clear' repeatedly from about +52 s.", who="USSS detail", where="stage", status="documented",
       src=[("IRP", "App. A p. xii")], phase="aftermath"),
    ev("trump-rises", D13, "18:12:32", "relative", t_rel_s=60,
       text="About a minute after the first shot Trump starts to rise inside the agents' body bunker and is on "
            "his feet about 3 s later, asks about his shoes, then raises his fist and shouts 'Fight! Fight!' "
            "(on his feet about 20 s).", who="Trump; detail agents", where="podium", status="documented",
       src=[("IRP", "App. A p. xii"), ("HTF", "pp. 50-51")], phase="aftermath"),
    ev("walk-off", D13, "18:12:56", "relative", t_rel_s=84,
       text="About 1 min 24 s after the first shot the agents start walking Trump off the stage to his "
            "armoured SUV (about 34 s); at the SUV he turns to the crowd and raises his fist again. He is inside "
            "the SUV about 2 min 7 s after the first shot.", who="Trump; detail agents", where="stage -> SUV",
       status="documented", src=[("IRP", "App. A pp. xii-xiii"), ("GAO25", "p. 69 (exposed during extraction)")],
       time_end="18:13:39", phase="aftermath"),
    ev("roof-team", D13, "18:12:30", "approx",
       "Almost immediately after the fatal shot a local tactical element reaches the AGR roof ('The shooter is "
       "down, he's down hard'). A Washington County SWAT operator moves Crooks' rifle about 10 ft from the body "
       "and helps flex-cuff him; the detective returns with his patrol rifle and climbs up; on his body-cam a "
       "Secret Service agent says the Secret Service counter-snipers fired the fatal shot.",
       "Butler ESU, Washington SWAT, BTPD detective, USSS agent", "AGR roof", "documented",
       [("HTF", "pp. 49-50, 132")], note="Clock time estimated; record says 'almost immediately'.",
       phase="aftermath"),
    ev("evac", D13, "18:14:00", "minute",
       "The motorcade leaves for Butler Memorial Hospital.", "Trump; USSS", "Butler Farm Show -> hospital",
       "documented", [("HTF", "App. V p. 202"), ("IRP", "p. 9"), ("OIG26", "p. 52")], phase="aftermath"),
    ev("ied-scare", D13, "18:15:00", "approx",
       "A Washington SWAT operator finds a radio transmitter like a garage-door opener in Crooks' pocket; a "
       "bomb squad is called, removes its battery; on a report of a possible IED in the AGR building everyone "
       "leaves the roof for about 30 minutes.", "Washington SWAT; Allegheny County bomb squad", "AGR roof",
       "documented", [("HTF", "pp. 132-133")], note="Clock time estimated.", phase="aftermath"),
    ev("pronounced", D13, "18:25:00", "minute",
       "A Beaver ESU medic pronounces Crooks dead on the roof.", "Beaver ESU medic", "AGR roof", "documented",
       [("HTF", "p. 132; App. V p. 202"), ("FBI-0828", "autopsy report"), ("HSGAC24", "p. 86")],
       phase="aftermath"),
    ev("roof-photo", D13, "18:35:00", "minute",
       "A Beaver ESU body-cam frame of the roof shows several of Crooks' casings a few feet upslope of where his "
       "body came to rest.", "Beaver ESU", "AGR roof", "documented",
       [("HTF-HIGGINS", "p. 230 and fn. 59")], phase="aftermath"),
]

LATER = [
    ("20:07", "ATF requests a trace of the rifle (result 20:33: sold by a since-closed retailer; 21:15: the "
              "purchase form (father, Feb 2013) found).", [("HTF", "App. V p. 202; p. 133")]),
    ("20:54", "Trump leaves the hospital for the airport.", [("HTF", "App. V p. 202")]),
    ("22:00", "FBI announces it leads the investigation.", [("FBI-0714", "statement update 10 pm")]),
    ("22:30", "Secret Service hands the site to the FBI.", [("HTF", "App. V p. 203")]),
    ("22:56", "Crooks' father calls 911 saying his son left with his rifle and has not returned.",
     [("HTF", "p. 134")]),
    ("23:40", "ATF and PSP reach the house; by 23:45 suspected IED parts are found in Crooks' bedroom.",
     [("HTF", "pp. 134-135; App. V p. 203 (23:30)")]),
    ("00:30 (14 Jul)", "Bomb squad finds Crooks' car on Whitestown Road with two IEDs in the trunk, plus a "
                       "drone and controller.", [("HTF", "p. 135; App. V p. 203")]),
    ("14 Jul", "Autopsy at the Allegheny County ME (HTF p. 137: 09:15; App. V: began 16:05 - conflict).",
     [("HTF", "p. 137; App. V p. 203")]),
    ("20 Jul", "FBI completes the final release of the scene (seven days after).", [("HTF", "p. 137"),
                                                                                    ("FBI-0828", "")]),
    ("22 Jul", "Body released to a funeral home (11:00) and later cremated.", [("HTF", "p. 137; App. V p. 204")]),
]
