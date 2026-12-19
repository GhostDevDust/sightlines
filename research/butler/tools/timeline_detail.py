"""Shots, weapons/kit, distances, people and open questions for Butler. Imported by build_timeline.py.
Each fact: value, status (documented / reported / measured / derived / estimated), sources [(id, loc)], note."""

def f(value, status, src, note=None, **extra):
    d = {"value": value, "status": status, "src": [{"id": s, "loc": l} for s, l in src]}
    if note:
        d["note"] = note
    d.update(extra)
    return d

T0 = "18:11:32"   # replay anchor for shot 1 (HTF App. V); see CLOCK_NOTES

CLOCK_NOTES = [
    "All times are Eastern Daylight Time (UTC-4).",
    "No official source publishes a cross-calibration of the clocks involved (Butler County radio logs, "
    "police dash/body cameras, USSS e-mail/phone records, phone location data, campaign video). The radio-log "
    "times (Ops-3/Ops-4 and sheriff's channels) are the backbone of the IRP chronology and of the HTF and "
    "HSGAC second-level times.",
    "First shot: HTF App. V gives 18:11:32. On the radio-log clock the commander's call that starts at "
    "18:11:25 ends with 'shots fired' (OIG transcription) and the first 'shots fired' call is logged at "
    "18:11:33 (IRP), so 18:11:30-18:11:33 is the supported window. HSGAC's 'approximately 6:11:25' appears to "
    "be the start of the 6:11:25-6:11:34 radio window, not the shot. Sen. Kennedy's '6:12' was a question, "
    "not a finding.",
    "The IRP says its Appendix A times are 'estimated and approximate only'; where it gives seconds (radio "
    "messages) they come from the radio logs.",
    "Shot clock times after the first are derived: T0 (18:11:32) + offsets from Rep. Higgins' audio-video study "
    "(or the USSS 15.5 s for the counter-sniper shot). Use t_rel_s for the replay; the absolute clock may be "
    "off by about +/-2 s.",
    "Trump's on-stage reactions are timed by the IRP relative to the first shots from the CNN video, not by "
    "clock time.",
]

# ---------------------------------------------------------------------------------------------- shots
SHOT_ANALYSES = [
    {"id": "USSS-ROWE", "by": "USSS Acting Director Rowe, written + oral testimony, 30 Jul 2024",
     "method": "not stated (agency account)",
     "says": "First volley of three; detail covered Trump within 3 s; shots 4-8 over the next several seconds; "
             "counter-sniper's single round 15.5 s after the first shot.",
     "src": [{"id": "ROWE", "loc": "p. 6"}, {"id": "SHRG", "loc": "p. 53"}], "status": "documented"},
    {"id": "HTF-APPV", "by": "House Task Force, Appendix V",
     "method": "cites the 30 Jul 2024 Senate hearing and witness interviews",
     "says": "18:11:32 three shots (one strikes the ear); 18:11:36 five more shots and the local officer's "
             "round; 18:11:47 the USSS round, about 15.5 s after the first shot.",
     "src": [{"id": "HTF", "loc": "App. V pp. 201-202"}], "status": "documented"},
    {"id": "HIGGINS", "by": "Rep. Clay Higgins, own 'audio-video lab study' (Additional Views)",
     "method": "audio/video review; not adopted by the Task Force; the local officer's recollection 'mirrors' it",
     "says": "Ten shots within a 16 s window; offsets in the table below.",
     "src": [{"id": "HTF-HIGGINS", "loc": "pp. 212-219"}], "status": "documented (one member's analysis)"},
    {"id": "IRP-VIDEO", "by": "Independent Review Panel, from the CNN video",
     "method": "timing relative to the initial shots as heard on the video",
     "says": "An initial series of shots; a second series right after the first agents reach Trump; one more "
             "shot, the Hercules round, about 15-16 s after the initial shots.",
     "src": [{"id": "IRP", "loc": "App. A p. xii"}], "status": "documented"},
    {"id": "HSGAC-RADIO", "by": "HSGAC interim report",
     "method": "radio logs of local channels",
     "says": "Approximately 6:11:25 first volley of three; five more over the next several seconds; USSS shot "
             "approximately 6:11:40.",
     "src": [{"id": "HSGAC24", "loc": "pp. 84-86"}], "status": "documented",
     "note": "Probably early by several seconds; see clock notes."},
]

# t (s after first shot) and gap per Higgins; cross-checks in 'also'
SHOTS = [
    {"n": 1, "shooter": "Crooks", "t_rel_s": 0.00, "gap_s": None,
     "result": "Volley 1. One of shots 1-3 grazed Trump's right ear (HTF, HSGAC, IRP). Higgins attributes it to "
               "shot 1; the FBI has not said which round.", "status": "documented"},
    {"n": 2, "shooter": "Crooks", "t_rel_s": 0.85, "gap_s": 0.85, "result": "not documented", "status": "documented"},
    {"n": 3, "shooter": "Crooks", "t_rel_s": 1.55, "gap_s": 0.69, "result": "not documented",
     "status": "documented", "note": "Higgins prints 0.69 s; 1.55 - 0.85 = 0.70 (rounding)."},
    {"n": 4, "shooter": "Crooks", "t_rel_s": 4.34, "gap_s": 2.79,
     "result": "Volley 2 begins after agents covered Trump; not documented which rounds hit whom.",
     "status": "documented"},
    {"n": 5, "shooter": "Crooks", "t_rel_s": 4.60, "gap_s": 0.27, "result": "not documented", "status": "documented"},
    {"n": 6, "shooter": "Crooks", "t_rel_s": 4.78, "gap_s": 0.18, "result": "not documented", "status": "documented"},
    {"n": 7, "shooter": "Crooks", "t_rel_s": 4.96, "gap_s": 0.18, "result": "not documented", "status": "documented"},
    {"n": 8, "shooter": "Crooks", "t_rel_s": 5.12, "gap_s": 0.16, "result": "Crooks' last shot.",
     "status": "documented"},
    {"n": 9, "shooter": "Butler ESU counter-assault team leader (local officer)", "t_rel_s": 5.89, "gap_s": 0.77,
     "result": "Disputed. FBI: no forensic evidence it struck Crooks or his rifle; bullet never recovered. The "
               "officer says he hit Crooks low on the right; Higgins argues it shattered the buttstock. Crooks "
               "stopped firing after it.", "status": "documented"},
    {"n": 10, "shooter": "USSS counter-sniper, Hercules 1 (south barn)", "t_rel_s": 15.94, "gap_s": 10.05,
     "result": "Single shot to the head; killed Crooks.", "status": "documented",
     "note": "USSS/HTF: 15.5 s; IRP: about 15-16 s; Higgins: 15.94 s."},
]

SHOT_FACTS = {
    "count_crooks": f("8 rounds", "documented",
                      [("FBI-0828", "Rojek: all 8 roof casings matched to his rifle"), ("HTF", "pp. 46, 143"),
                       ("ROWE", "p. 6")]),
    "count_total": f("10 rounds: 8 by Crooks, 1 by a local officer, 1 by the USSS counter-sniper; FBI matched 10 "
                     "cartridge cases to the 3 rifles", "documented",
                     [("FBI-0828", "Q&A"), ("HTF", "p. 143")]),
    "casings": f("8 expended .223 Rem/5.56 mm cases on the roof of AGR Building 6 by Crooks' body; 1 in a field "
                 "by the tents where the local officer fired; 1 by the USSS counter-sniper's perch on the south barn",
                 "documented", [("HTF", "pp. 136, 143")]),
    "casings_upslope": f("Several of Crooks' casings lay a few feet higher on the roof than where his body ended "
                         "up, suggesting he fired from higher up and then slid or moved back", "documented",
                         [("HTF-HIGGINS", "p. 230 (Beaver ESU body-cam, 6:35 pm)")],
                         note="Higgins' inference; the FBI has published no analysis of casing positions."),
    "trump": f("Right ear grazed by 'a bullet, whether whole or fragmented into smaller pieces, fired from the "
               "subject's weapon'", "documented",
               [("FBI-0729", "Rojek"), ("HTF", "p. 50"), ("ROWE", "p. 6 (bullet or bullet fragment)")],
               note="The Task Force did not review Trump's medical records (HTF App. V fn. 113)."),
    "comperatore": f("Corey Comperatore, attendee, killed by Crooks' gunfire; he was standing in a bleacher area",
                     "documented", [("HTF", "pp. 50, 148"), ("FBI-0729", "")],
                     note="Which round hit him is not documented; PSP leads that death investigation (FBI-0828 Q&A)."),
    "dutch_copenhaver": f("David Dutch and James Copenhaver, attendees, gravely wounded", "documented",
                          [("HTF", "pp. 1, 50"), ("FBI-0729", "")],
                          note="Which rounds hit them is not documented; Task Force fig. 8 (p. 54) places two unnamed "
                               "surviving victims in the bleachers on the far (south) side of the stage."),
    "officers_injured": f("FBI: seven local officers injured, either as a result of the shooting or during the "
                          "response", "documented", [("FBI-0729", "Rojek")],
                          note="Nature of the injuries not stated."),
    "fbi_trajectories": f("FBI shooting reconstruction (lab report 2024-01571-35): 6 of the 10 trajectories "
                          "identified, 35 places of impact; all six come from north of the stage, from the AGR "
                          "direction. Two (T5, T6) passed over the stage: one hit the vinyl cover of a jumbo TV "
                          "screen trailer behind the right bleacher, the other the barn door of a green warehouse "
                          "south of the stage and bleachers. Every hole or impact found came from the north except "
                          "a bullet hole in a hat.", "documented", [("HTF", "pp. 144-145, 148")],
                          note="'Right bleacher' is not defined further (viewpoint not stated)."),
    "fbi_no_impacts": f("No impacts or fragmentation at the podium, in the bleacher area where Comperatore stood, or "
                        "on the AGR roof. No trajectories were made for bullets that stopped in bodies.", "documented",
                        [("HTF", "p. 148")]),
    "unrecovered": f("One of Crooks' bullets was never recovered; the local officer's bullet was never recovered "
                     "or matched to any fragment", "documented", [("HTF", "pp. 47, 148")]),
    "projectiles": f("FBI matched two .223 copper jackets to Crooks' rifle; one roof fragment (with Crooks' DNA) "
                     "is consistent with the USSS rifle's rifling and excluded from the local rifle; one fragment "
                     "is consistent with Crooks' or the local rifle but not the USSS rifle; two lead .223 cores",
                     "documented", [("HTF", "pp. 144, 147"), ("HTF-HIGGINS", "p. 221")]),
    "hydraulic_line": f("One of Crooks' shots hit a pressurised hydraulic line on a staged rental tractor/heavy "
                        "equipment", "documented", [("HTF-HIGGINS", "p. 238 (Higgins' preliminary report)")],
                        note="Stated by Rep. Higgins only; not in the FBI findings summarised by the Task Force."),
    "cs_north_barn": f("A Hercules 2 counter-sniper on the north barn heard 'whip-like cracks' so close he thought "
                       "his partner was hit; his partner heard them on his right (about 6 ft apart)", "documented",
                       [("HSGAC24", "pp. 59-60")], note="HSGAC could not confirm any round passed them."),
    "crooks_wound": f("Single gunshot wound: entry upper left lip, exit right side of the neck; track downward, "
                      "backward and rightward. Patterned abrasion beside the exit consistent with the rifle "
                      "buttstock; fragments re-entered the upper right back (one re-entry, two exits); a copper "
                      "jacket fragment recovered there. Wounds consistent with a high-velocity bullet from a "
                      "distance; all reviewable evidence consistent with the USSS round.", "documented",
                      [("HTF", "pp. 137-138"), ("FBI-0828", "Rojek")]),
    "buttstock": f("Rear of Crooks' Magpul stock broken along the cheek piece; lead traces on the break. PSP's "
                   "shooting report attributes it to the USSS bullet after it passed through Crooks' head; Higgins "
                   "argues the local officer's round; the FBI planned to rebuild the stock (not done by Dec 2024).",
                   "documented", [("HTF", "pp. 143, 147"), ("HTF-HIGGINS", "pp. 221-225")]),
    "cs_view": f("Through his scope the counter-sniper saw only the tops of Crooks' shoulders and head low on the "
                 "peak and the rifle on Crooks' right shoulder, still aimed out; after the shot Crooks disappeared "
                 "and did not come back", "documented", [("HTF", "pp. 48-49")]),
    "rowe_reenactment": f("A USSS reenactment found a five-inch rise in the middle of the roof that Crooks had to "
                          "fire over; from the counter-snipers' side only the crown of his head was visible",
                          "documented", [("SHRG", "p. 15 (Rowe exhibits)")]),
}

NOT_DOCUMENTED = [
    "Which of Crooks' rounds hit Trump (beyond 'one of the first three'), Comperatore, Dutch or Copenhaver.",
    "Paths of the rounds that struck people (the FBI does not build trajectories for bullets stopped in bodies).",
    "Exactly where Comperatore, Dutch and Copenhaver were (the Task Force figure gives approximate bleacher "
    "positions; the two surviving-victim markers are not named).",
    "The fate of Crooks' one unrecovered bullet and of the local officer's bullet.",
    "Whether the local officer's round hit Crooks or his rifle (FBI: no forensic evidence that it did).",
    "The absolute clock time of the first shot to better than about +/-2 s, and a common time base across "
    "radio, video and phone records.",
    "Magazine count/capacity and which sight Crooks used (the rifle carried an enclosed red-dot type optic "
    "and flip-up iron sights).",
    "Rifle barrel length (not published).",
    "Rangefinder make/model, and whether it was recovered.",
    "The exact position and order of Trump's head turn at the moment of the first shot (not in official reports).",
]

# ---------------------------------------------------------------------------------------------- weapons & kit
WEAPONS = {
    "crooks_rifle": f("DPMS Panther Arms A-15 (AR-15 type), 5.56x45 mm / .223 Remington, semi-automatic; Aero "
                      "Precision Atlas R-One rail/handguard, 'AEMS' optic on the rail, Magpul collapsible stock",
                      "documented", [("FBI-PHOTOS", "captions"), ("FBI-0729", "DPMS AR-15 style, 5.56 mm, "
                      "collapsible stock"), ("HTF", "pp. 132, 143")]),
    "crooks_rifle_history": f("Bought legally by Crooks' father in February 2013 from a retailer that has since "
                              "closed; legally transferred to Crooks in 2023 (father told agents he sold it to him "
                              "for $500); father handed it to him about 13:30 on 13 July", "documented",
                              [("HTF", "pp. 25, 133, 135; App. V p. 202"), ("FBI-0729", "")]),
    "crooks_sights": f("Optic: an enclosed reflex sight marked 'AEMS' (serial on the housing) - FBI lists 'AEMS "
                       "optics attached to rail'. Flip-up rear sight on the receiver and flip-up front sight near "
                       "the end of the handguard are both visible, standing up, in the FBI lab photo. No "
                       "magnifying scope.", "documented",
                       [("FBI-PHOTOS", "caption + photo extended-rifle-pic.jpg")],
                       note="That 'AEMS' is the Holosun AEMS red-dot sight is my identification from the marking "
                            "(estimated). Which sight Crooks used, and whether the flip-ups were raised on the "
                            "roof, is not documented."),
    "crooks_rifle_length": f("About 36.5 in overall as photographed (stock position as in the photo)", "measured",
                             [("FBI-PHOTOS", "extended-rifle-pic.jpg: 3222 px at 88.3 px/in on the FBI scale "
                               "(28 inch ticks, 1.7 px rms)")],
                             note="Barrel length is not documented. Muzzle device: bird-cage style flash hider "
                                  "(photo). Angled fore-grip on the handguard (photo)."),
    "crooks_rifle_function": f("Test-fired by the FBI lab: fully operational", "documented",
                               [("FBI-0828", "Rojek"), ("HTF", "p. 143")]),
    "crooks_magazines": f("The detective saw spare magazines with Crooks; the FBI examined magazines collected at "
                          "the scene", "documented", [("HTF", "pp. 44, 144")],
                          note="Number and capacity not documented."),
    "crooks_ammo": f("50 rounds of Hornady .223 Remington FMJ bought on 13 July in Bethel Park; ammunition "
                     "examined by the FBI included Federal .223, AAC 5.56 NATO and Hornady .223 headstamps",
                     "documented", [("HTF", "pp. 25, 144; App. V p. 194")],
                     note="Which headstamps were Crooks' (beyond the Hornady purchase) is not stated."),
    "local_officer_rifle": f("M4-type AR-15 patrol/SWAT rifle, EOTech non-magnified red-dot sight; Hornady 5.56 "
                             "62 gr TAP Barrier load (28 rounds alternating bonded/hollow-point in a 30-round "
                             "magazine); fired standing, unsupported", "documented",
                             [("HTF-HIGGINS", "pp. 217-218, 228")], note="Per Higgins' interviews."),
    "usss_rifle": f("Bolt-action .300 Win Mag sniper rifle on a tripod, high-magnification scope; 210 gr Berger "
                    "VLD or Sierra HPBT bullet (Black Hills load, Hornady case)", "documented",
                    [("HTF-HIGGINS", "pp. 218, 228-230"), ("HSGAC24", "p. 54 (tripods, rifle scopes)")],
                    note="Calibre and bullet per Higgins; USSS has not published its rifle."),
}

KIT = {
    "rangefinder": f("Seen by several officers using a rangefinder toward the stage (about 17:25-17:32); a 17:49 "
                     "radio call says he had it in a backpack", "documented",
                     [("HTF", "pp. 29-31"), ("IRP", "App. A p. v"), ("OIG26", "p. 26")],
                     note="Model and recovery not documented."),
    "drone": f("Commercial DJI drone with paired controller, camera tilts, 8x zoom; 13 flights logged on the "
               "controller; the 13 July flight (#17) began 15:51 and lasted 11 min 52 s; no images from 13 July; "
               "no memory card; live-streamed to the controller; found in his car", "documented",
               [("HTF", "pp. 23, 149"), ("FBI-0729", "no memory card"), ("FBI-ABBATE", "live streaming")],
               note="Model not documented. OIG 3D model: about 102 ft altitude, 471 yd from the stage (OIG26 pp. 12, 15)."),
    "ieds": f("Two complete IEDs in the car trunk (ammunition cans with AlphaFire wireless receivers, electric "
              "matches, ammonium nitrate + nitromethane + smokeless powder main charge) and a partly built third in "
              "his bedroom; all three receivers paired to a transmitter found in his pocket; receivers and "
              "transmitter switched off. FBI: anyone within about 10 ft would have been killed", "documented",
              [("HTF", "pp. 135, 145-148"), ("FBI-PHOTOS", "trunk photo"), ("FBI-0729", "")]),
    "transmitter": f("Hand-held remote transmitter (like a garage-door opener) with a 9 V battery, set to off, in "
                     "Crooks' pocket", "documented", [("HTF", "pp. 132, 146")]),
    "backpack": f("SwissGear backpack (bought 10 July); carried to the roof; recovered on site with the rifle, "
                  "which the FBI shows broken into upper and lower halves 'as was likely done for transport'",
                  "documented", [("HTF", "p. 17"), ("FBI-PHOTOS", "rifle-backpack.jpg"), ("FBI-0729", "")]),
    "clothing": f("Long hair; gray T-shirt; light shorts (described as white or khaki)", "documented",
                  [("HTF", "pp. 28, 33, 41-43"), ("OIG26", "p. 26 (white shorts)")],
                  note="T-shirt print visible in the sniper's photos (HSGAC24 p. 53)."),
    "ladder": f("5.5-ft (5 ft 5 in) ladder bought 09:26 on 13 July; not brought to Butler; not used", "documented",
                [("HTF", "p. 25; App. V p. 192"), ("FBI-0729", "")]),
    "car": f("Parked on Whitestown Road near the front of the AGR complex; he went back to it several times "
             "16:44-17:47; held the two IEDs, drone, controller, a bottle of clear liquid", "documented",
             [("HTF", "pp. 40, 135")]),
    "roof_position": f("Prone on the roof of AGR Building 6, on the peak closest to the stage (the southernmost "
                       "part of the complex), a few feet back from the ridge so that little of him showed; rifle "
                       "on his right shoulder; casings and backpack with him", "documented",
                       [("HTF", "pp. 44, 48, 143"), ("HSGAC24", "p. 57"), ("IRP", "App. B note"),
                        ("HTF-HIGGINS", "pp. 213, 236-237")]),
}

# ---------------------------------------------------------------------------------------------- distances
DISTANCES = [
    {"what": "Crooks' firing position to Trump at the podium", "value": 155, "unit": "yd",
     "how": "DHS OIG 3D model of the site (measured with 3D modelling software)", "status": "documented",
     "src": [{"id": "OIG26", "loc": "p. 33 fig. 17"}]},
    {"what": "AGR roof to where Trump was speaking", "value": 150, "unit": "yd", "approx": True,
     "how": "not stated", "status": "documented", "src": [{"id": "HTF", "loc": "p. 76"}]},
    {"what": "Crooks to his target", "value": 150, "unit": "yd", "approx": False,
     "how": "Rep. Higgins' own investigation (method not stated)", "status": "documented",
     "src": [{"id": "HTF-HIGGINS", "loc": "p. 213"}]},
    {"what": "AGR roof to the former president", "value": "less than 200", "unit": "yd",
     "how": "not stated", "status": "documented", "src": [{"id": "HSGAC24", "loc": "p. 1"}]},
    {"what": "gunman on the rooftop to the stage (senator's question)", "value": 136, "unit": "yd",
     "how": "not stated; said by Sen. Mike Lee", "status": "documented (statement, not a finding)",
     "src": [{"id": "SHRG", "loc": "p. 38"}]},
    {"what": "Crooks to Trump (senator's question)", "value": "about 140-150", "unit": "yd",
     "how": "not stated; said by Sen. John Kennedy", "status": "documented (statement, not a finding)",
     "src": [{"id": "SHRG", "loc": "p. 52"}]},
    {"what": "USSS counter-sniper (south barn) to Crooks, the fatal shot", "value": 195, "unit": "yd",
     "how": "Rep. Higgins (method not stated)", "status": "documented", "src": [{"id": "HTF-HIGGINS", "loc": "p. 218"}]},
    {"what": "Hercules 1 counter-snipers to the AGR building", "value": "approximately 200", "unit": "yd",
     "how": "not stated", "status": "documented", "src": [{"id": "HSGAC25", "loc": "p. 21"}]},
    {"what": "counter-sniper team leader's wind call", "value": "~200", "unit": "yd",
     "how": "his own estimate ('at 200 yards it's minimal')", "status": "documented",
     "src": [{"id": "HSGAC24", "loc": "p. 59"}]},
    {"what": "north-barn counter-sniper's radio call on the AGR activity", "value": "approximately 200", "unit": "yd",
     "how": "by eye, in the radio call", "status": "documented", "src": [{"id": "HSGAC24", "loc": "p. 54"}]},
    {"what": "local officer (in front of Building 16) to Crooks", "value": "approximately 115", "unit": "yd",
     "how": "from X marks the officer drew on a map in his Task Force interview", "status": "documented",
     "src": [{"id": "HTF-HIGGINS", "loc": "p. 214"}]},
    {"what": "local officer to the AGR building", "value": "about 100", "unit": "yd",
     "how": "Higgins' preliminary report", "status": "documented", "src": [{"id": "HTF-HIGGINS", "loc": "p. 237"}]},
    {"what": "detective's face to Crooks when boosted up", "value": "5 to 6", "unit": "ft",
     "how": "detective's statement to PSP", "status": "documented", "src": [{"id": "HSGAC24", "loc": "p. 83"}]},
    {"what": "patrolman who first saw Crooks on the roof, to the buildings", "value": "100+", "unit": "yd",
     "how": "his testimony", "status": "documented", "src": [{"id": "HTF", "loc": "pp. 41-42"}]},
    {"what": "drone flight from the Farm Show grounds", "value": "approximately 200", "unit": "yd",
     "how": "FBI, from the drone's flight data", "status": "documented",
     "src": [{"id": "FBI-0729", "loc": ""}, {"id": "FBI-ABBATE", "loc": ""}]},
    {"what": "drone's farthest point from the stage / altitude", "value": "471 yd / 102 ft", "unit": "",
     "how": "DHS OIG 3D model from FBI flight data", "status": "documented", "src": [{"id": "OIG26", "loc": "pp. 12, 15"}]},
    {"what": "USSS Security Room to the local command trailer", "value": "257 (OIG) / ~270 (IRP)", "unit": "yd",
     "how": "OIG 3D model; IRP not stated", "status": "documented",
     "src": [{"id": "OIG26", "loc": "p. 21"}, {"id": "IRP", "loc": "p. 8"}]},
    {"what": "Sheetz station north-east of AGR", "value": "approximately 500", "unit": "yd", "how": "not stated",
     "status": "documented", "src": [{"id": "IRP", "loc": "p. 8 fn. 29"}]},
    {"what": "picnic table seen at 16:26 from the AGR exit", "value": "about 50", "unit": "yd",
     "how": "sniper's text", "status": "documented", "src": [{"id": "HSGAC24", "loc": "p. 74"}]},
    {"what": "rise in the middle of the AGR roof", "value": 5, "unit": "in", "how": "USSS reenactment",
     "status": "documented", "src": [{"id": "SHRG", "loc": "p. 15"}]},
]

# ---------------------------------------------------------------------------------------------- people / positions
PEOPLE = [
    f("Trump at the podium, facing out from the stage toward the crowd. Taking his straight-ahead view from the "
      "podium as 12 o'clock, Crooks was at about 3 o'clock (to his right).", "documented",
      [("IRP", "p. 11 fn. 35")], who="Donald J. Trump"),
    f("Stage set up just north-west of the two barns, with risers and tents between stage and barns; the general "
      "crowd extended north-west. Campaign build-out included stage, podium, bleachers and video screens.",
      "documented", [("IRP", "App. B note"), ("ROWE", "p. 5")], who="stage layout"),
    f("Detail agents (including the Trump detail SAIC and the ASAIC/second supervisor) rushed the stage within "
      "about 2-3 s and formed a body bunker over Trump behind the podium; CAT ('Hawkeye') arrived ~30 s.",
      "documented", [("HTF", "pp. 46, 50; App. I"), ("IRP", "App. A p. xii")], who="USSS Trump detail / CAT"),
    f("Hercules 1 (two men: team leader + the sergeant-technician who fired) on the roof of the south barn behind "
      "the stage; primary sector 6-9-12 o'clock, but turned to the AGR side about 18:10; tripods on the roof peak, "
      "the men standing on the far side of it. HSGAC staff photographed a direct line of sight from the AGR roofs "
      "to this position; the team leader said he 'should have line-of-sight' but also 'could not see the actual "
      "roof itself'.", "documented",
      [("HSGAC24", "pp. 51, 54, 57-58"), ("HSGAC25", "pp. 17-21"), ("HTF", "p. 166 (App. I)")],
      who="USSS counter-snipers, Hercules 1"),
    f("Hercules 2 (two men) on the roof of the north barn ('stage right'); responsible for the AGR side (12-3 "
      "o'clock per the Task Force, 12-3-6 per HSGAC), but a tree just south of the AGR property (the H2 sniper "
      "spoke of several trees at 3-4 o'clock) hid almost all of the easternmost part of the roof where Crooks "
      "crossed and fired.",
      "documented", [("HSGAC24", "p. 51"), ("HTF", "pp. 67-69"), ("SHRG", "p. 59"), ("HSGAC25", "pp. 20-21")],
      who="USSS counter-snipers, Hercules 2"),
    f("Two local snipers inside the AGR building behind 2nd-floor windows (one Butler ESU, one Beaver ESU "
      "assistant team lead; a third, the Beaver team lead, left at 16:19), overwatching the risers, stage and "
      "crowd, sitting several feet back from the windows and looking through scopes, so they could not easily see "
      "most of the AGR rooftops or the ground right below them; local tactical units understood the AGR complex "
      "itself to be outside their area of responsibility.",
      "documented",
      [("IRP", "p. 7 fn. 23; App. A pp. iii, v"), ("HTF", "pp. 19, 27-28, 55, 60"), ("HTF-INT", "p. 17"),
       ("HSGAC24", "p. 23 map (LS)")],
      who="local snipers, AGR building"),
    f("Butler ESU sniper team leader and other local snipers in the grandstand/'horse stadium' area on the "
      "opposite side of the stage from AGR; one had a line of sight to Crooks' roof but stayed on his sector.",
      "documented", [("HTF", "pp. 19, 66"), ("HSGAC25", "p. 21")], who="local snipers, grandstands"),
    f("Butler ESU counter-assault/QRF team behind the barns on the east side; the team leader who fired was in "
      "the field about 50 ft in front of Building 16, the northernmost barn; an ESU operator by the north barn "
      "had watched Crooks since about 16:30.", "documented",
      [("HTF", "p. 16; App. V p. 195"), ("HTF-HIGGINS", "pp. 212-214")], who="Butler ESU CAT/QRF"),
    f("PSP troopers and sheriff's deputies at four posts along the double fence between AGR and the rally "
      "(cars parked between the fences); no officer posted in the AGR lot or road.", "documented",
      [("HTF", "pp. 56-57"), ("OIG26", "p. 31 fig. 16")], who="PSP / Butler County Sheriff"),
    f("Butler Township officers on traffic posts and at the water tower east of AGR; one patrolman with a USSS "
      "post-stander at the Brady Paul Lane motorcade gate.", "documented",
      [("HTF", "pp. 35, 42; App. I"), ("HSGAC24", "p. 79")], who="Butler Township Police"),
    f("USSS Security Room in an office building near the Farm Show entrance (north-west); local command trailer "
      "south of the stage near the pond.", "documented", [("IRP", "pp. 7-8"), ("OIG26", "p. 21")],
      who="command posts"),
    f("Crooks: prone on the AGR roof peak nearest the stage (see kit.roof_position).", "documented",
      [("HTF", "p. 44")], who="Thomas Matthew Crooks (20, Bethel Park, PA)"),
    f("The Task Force's site figure ('Overall Positioning', fig. 8) marks Comperatore 'when struck by Crooks' at "
      "the bleachers on the AGR (north) side of the stage area, between Crooks and the podium, and 'surviving "
      "victim 1' and 'surviving victim 2' at the bleachers on the far (south) side of the stage, beyond Trump on "
      "the line of fire. The two surviving-victim markers are not named (Dutch or Copenhaver). The FBI says "
      "Comperatore was standing in a bleacher area. Copenhaver's own phone video shows the AGR roof.",
      "documented", [("HTF", "p. 54 fig. 8; p. 148"), ("HSGAC24", "p. 81 fn. 429")], who="victims",
      note="Marker positions are approximate (drawn on an aerial photo)."),
    f("Task Force fig. 8 also marks: Crooks where the snipers photographed him (south-west of the AGR building) "
      "and at time of death (east part of the southernmost AGR roof); the two AGR-window snipers; a sheriff's "
      "deputy and a PSP trooper between the fences; the gate officers used to reach AGR; the fence PSP rammed "
      "after the shooting; the PSP car whose camera filmed Crooks (in the AGR east lot, parked once he was known "
      "to be on the roof); the Butler ESU officer 'at time of shooting towards Crooks' (field north of the north "
      "barn) and 'at time of observing Crooks'; and the two USSS counter-sniper positions on the barns.",
      "documented", [("HTF", "p. 54 fig. 8")], who="other positions in the Task Force figure"),
    f("Beaver ESU's figures number the AGR buildings 1-6 from south to north and mark: Crooks first spotted at "
      "the south-west corner of building 2 (where both AGR-window snipers were); his last known position and "
      "the picnic table with backpack on the west side between buildings 2 and 4/5; 'suspect down' on building "
      "1 (the southernmost, nearest the stage); police ladders used after the incident on the east side.",
      "documented", [("HTF", "pp. 27, 47 figs. 1 and 6")], who="AGR complex (Beaver ESU numbering)",
      note="The FBI calls the building where the casings were found 'AGR Building six' (HTF p. 143); the "
           "Beaver ESU numbers that southernmost building '1'. The numbering schemes differ."),
]

FIGURES = [
    ("sources/house-tf-final/pages/fig8_overall_positioning_native.png",
     "HTF fig. 8 (p. 54): Task Force overall positioning - Trump, Comperatore and the two surviving victims when "
     "struck, Crooks, snipers, counter-snipers, local officer who fired, PSP car camera, fences and gate."),
    ("sources/house-tf-final/pages/fig6_overall_positioning_beaver_0.png",
     "HTF fig. 6 (p. 47): Beaver ESU map of the AGR complex, buildings 1-6, sniper windows, first sighting, "
     "picnic table, suspect down, ladders."),
    ("sources/house-tf-final/pages/fig1_positions_1710_0.png", "HTF fig. 1 (p. 27): positions at 17:10 (Butler ESU)."),
    ("sources/house-tf-final/pages/fig9_esu_sightlines_0.png",
     "HTF fig. 9 (p. 55): local sniper coverage areas and the picnic table (Beaver ESU sketch)."),
    ("sources/house-tf-final/pages/fig12_usss_cs_los_0.png",
     "HTF fig. 12 (p. 67): view from the north barn to AGR; arrow marks the tree hiding part of the roof."),
    ("sources/house-tf-final/pages/fig5_alcove_ac_0.png", "HTF fig. 5 (p. 40): the alcove and A/C units Crooks climbed."),
    ("sources/fbi/photos/hvac-photo.png", "FBI: the A/C unit used to reach the roof (tan machine, far right)."),
    ("sources/hsgac-2024-interim/pages/p026.png",
     "HSGAC p. 23: satellite map with A/C unit, likely roof route, firing position, stage, Hercules 1/2, local snipers."),
    ("sources/hsgac-2024-interim/pages/p054.png", "HSGAC p. 51: Butler County ESU site map with all teams."),
    ("sources/hsgac-2024-interim/pages/p061.png", "HSGAC p. 58: view from the northernmost AGR roof back past the "
     "firing position to Hercules 1 (red barn)."),
    ("sources/hsgac-2024-interim/pages/p028.png", "HSGAC p. 25: USSS counter-sniper planning grid (north view)."),
    ("sources/hsgac-2024-interim/pages/p079.png", "HSGAC p. 76: 5:38 pm sniper group text with Crooks photos."),
    ("sources/hsgac-2024-interim/pages/p056.png", "HSGAC p. 53: 5:52:58 pm 'Local CS BOLO' e-mail and photos."),
    ("sources/dhs-oig-26-13/pages/p037.png", "OIG fig. 17 (p. 33): 3D model, 155 yd from Crooks to Trump."),
    ("sources/dhs-oig-26-13/pages/p041.png", "OIG fig. 22 (p. 37): 3D model view from Crooks' position to the podium."),
    ("sources/dhs-oig-26-13/pages/p015.png", "OIG fig. 6 (p. 11): 3D model of the site."),
    ("sources/dhs-oig-26-13/pages/p024.png", "OIG fig. 11 (p. 20): local search timeline."),
    ("sources/dhs-oig-26-13/pages/p030.png", "OIG fig. 15 (p. 26): radio transmissions vs. calls/texts reaching USSS."),
    ("sources/fbi/photos/extended-rifle-pic.jpg", "FBI: Crooks' rifle on a scale (used for the length measurement)."),
    ("sources/fbi/photos/rifle-backpack.jpg", "FBI: rifle in two halves and the SwissGear backpack."),
]
