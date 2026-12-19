"""Source registry for the Butler (13 July 2024) record. Imported by build_timeline.py.

Page numbers given in citations are the documents' own printed page numbers unless a citation says "PDF p.".
"""

SOURCES = {
    "HTF": {
        "title": "Final Report of Findings and Recommendations of the Task Force on the Attempted "
                 "Assassination of Donald J. Trump (H. Rept. 118-873)",
        "author": "U.S. House of Representatives, Task Force on the Attempted Assassination of Donald J. Trump",
        "date": "2024-12-05 (adopted; released 2024-12-10)",
        "url": "https://www.govinfo.gov/content/pkg/CRPT-118hrpt873/pdf/CRPT-118hrpt873.pdf",
        "local": "sources/house-tf-final/CRPT-118hrpt873.pdf",
        "kind": "official",
        "pages": "printed page = PDF page - 8. Appendix V (timeline) = pp. 187-204.",
    },
    "HTF-HIGGINS": {
        "title": "Additional Views of Rep. Clay Higgins, incl. his 12 Aug 2024 preliminary report (in H. Rept. 118-873)",
        "author": "Rep. Clay Higgins (Task Force member)",
        "date": "2024-12-05",
        "url": "https://www.govinfo.gov/content/pkg/CRPT-118hrpt873/pdf/CRPT-118hrpt873.pdf",
        "local": "sources/house-tf-final/CRPT-118hrpt873.pdf",
        "kind": "official document, one member's own analysis (not a Task Force finding)",
        "pages": "pp. 211-240",
    },
    "HTF-INT": {
        "title": "Interim Staff Report: Investigating the Stunning Security Failures on July 13, 2024 in Butler, "
                 "Pennsylvania",
        "author": "U.S. House Task Force on the Attempted Assassination of Donald J. Trump (staff)",
        "date": "2024-10-21",
        "url": "https://taskforce.house.gov/sites/evo-subsites/july13taskforce.house.gov/files/evo-media-document/task-force-interim-staff-report-10.21.2024.pdf",
        "local": "sources/house-tf-interim/task-force-interim-staff-report-10.21.2024.pdf",
        "kind": "official (staff report; superseded by the final report)",
        "pages": "printed page = PDF page",
    },
    "HSGAC24": {
        "title": "Examination of U.S. Secret Service Planning and Security Failures Related to the July 13, "
                 "2024 Assassination Attempt - Interim Joint Report (HSGAC & PSI bipartisan staff report)",
        "author": "U.S. Senate Committee on Homeland Security and Governmental Affairs",
        "date": "2024-09 (PDF dated 2024-09-24; released 2024-09-25)",
        "url": "https://www.capito.senate.gov/download/usss-hsgac-interim-report?download=1",
        "local": "sources/hsgac-2024-interim/capito-usss-hsgac-interim-report.pdf",
        "kind": "official",
        "pages": "printed page = PDF page - 3. Some pages are scans (no text layer); see pages/*.png",
    },
    "HSGAC24-ES": {
        "title": "HSGAC interim report - executive summary",
        "author": "U.S. Senate HSGAC",
        "date": "2024-09",
        "url": "https://www.hsgac.senate.gov/wp-content/uploads/USSS-HSGAC-Interim-Report-Executive-Summary.pdf",
        "local": "sources/hsgac-2024-interim/USSS-HSGAC-Interim-Report-Executive-Summary.pdf",
        "kind": "official",
        "pages": "",
    },
    "HSGAC25": {
        "title": "One Year Later: The U.S. Secret Service's Failures Surrounding the July 13, 2024 "
                 "Assassination Attempt - Final Report (HSGAC Chairman Paul report)",
        "author": "U.S. Senate HSGAC, Chairman Rand Paul",
        "date": "2025-07 (released 2025-07-13)",
        "url": "https://www.hsgac.senate.gov/wp-content/uploads/USSS-Chairman-Report-Final-July-20254.pdf",
        "local": "sources/hsgac-2025-paul/USSS-Chairman-Report-Final-July-2025.pdf",
        "kind": "official",
        "pages": "printed page = PDF page - 1",
    },
    "IRP": {
        "title": "Report of the Independent Review Panel on the July 13, 2024 Assassination Attempt in "
                 "Butler, Pennsylvania (with Appendix A chronology and Appendix B site map)",
        "author": "Independent Review Panel (M. Filip, J. Napolitano, F. Townsend, D. Mitchell) for DHS",
        "date": "2024-10-15 (letter); released by DHS 2024-10-17",
        "url": "https://www.dhs.gov/sites/default/files/2024-10/24_1017_opa-Independent-Review-Panel-Final-Report-and-Accompanying-Materials.pdf",
        "local": "sources/dhs-irp/24_1017_opa-Independent-Review-Panel-Final-Report.pdf",
        "kind": "official",
        "pages": "main text: printed page = PDF page - 3; Appendix A pp. i-xiii (PDF 39-51); Appendix A "
                 "times are stated by the Panel to be 'estimated and approximate only'",
    },
    "OIG26": {
        "title": "The Secret Service Missed Opportunities to Prevent and Disrupt the Attempted Assassination "
                 "of President Trump on July 13, 2024 (OIG-26-13, redacted)",
        "author": "DHS Office of Inspector General",
        "date": "2026-06-30",
        "url": "https://www.oig.dhs.gov/sites/default/files/assets/2026-07/OIG-26-13-Jul26-Redacted.pdf",
        "local": "sources/dhs-oig-26-13/OIG-26-13-Jul26-Redacted.pdf",
        "kind": "official (built its own 3D model of the site)",
        "pages": "printed page = PDF page - 4",
    },
    "GAO25": {
        "title": "Secret Service: Gaps in Policy and Threat Information Sharing Hindered Efforts to Secure "
                 "2024 Trump Campaign Rally (GAO-25-108568SU, released by Sen. Grassley)",
        "author": "U.S. Government Accountability Office",
        "date": "2025-07",
        "url": "https://grassley.senate.gov/imo/media/doc/gao_usss_report_released_by_chairman_grassley.pdf",
        "local": "sources/gao-25-108568/gao_usss_report_released_by_chairman_grassley.pdf",
        "kind": "official",
        "pages": "printed page = PDF page - 4",
    },
    "USSS-MAR": {
        "title": "U.S. Secret Service July 13 Mission Assurance Report Summary (Sept 2024) and Mission "
                 "Assurance Inquiry Summary (Nov 2024)",
        "author": "U.S. Secret Service",
        "date": "2024-09-20 / 2024-11",
        "url": "https://www.secretservice.gov/sites/default/files/reports/2024-09/FOR-RELEASE-U.S-Secret-Service-July-13-Mission-Assurance-Report-Summary.pdf ; "
               "https://www.secretservice.gov/sites/default/files/reports/2024-11/Mission-Assurance-Inquiry-Summary.pdf",
        "local": "sources/usss-mar/",
        "kind": "official (summaries; the full report is classified)",
        "pages": "",
    },
    "SHRG": {
        "title": "Examination of the Security Failures Leading to the Assassination Attempt on Former "
                 "President Trump - joint hearing, Senate HSGAC and Judiciary, 30 July 2024 (S. Hrg. 118-379 transcript)",
        "author": "U.S. Senate",
        "date": "2024-07-30",
        "url": "https://www.govinfo.gov/content/pkg/CHRG-118shrg56406/pdf/CHRG-118shrg56406.pdf",
        "local": "sources/senate-hearing-2024-07-30/CHRG-118shrg56406.pdf",
        "kind": "official (sworn testimony; senators' remarks are not findings)",
        "pages": "printed page = PDF page - 4",
    },
    "ROWE": {
        "title": "Written testimony of USSS Acting Director Ronald L. Rowe Jr., joint Senate hearing",
        "author": "U.S. Secret Service",
        "date": "2024-07-30",
        "url": "https://www.judiciary.senate.gov/download/2024-07-30-testimony-rowe?download=1",
        "local": "sources/senate-hearing-2024-07-30/2024-07-30-testimony-rowe.pdf",
        "kind": "official",
        "pages": "pages 5-6 of the statement",
    },
    "FBI-0714": {
        "title": "FBI Remarks to Media on the Butler, Pennsylvania, Assassination Attempt (14 July call) and "
                 "FBI statements of 13-15 July",
        "author": "FBI",
        "date": "2024-07-14",
        "url": "https://www.fbi.gov/news/speeches-and-testimony/remarks-to-media-on-the-butler-pennsylvania-assassination-attempt",
        "local": "sources/fbi/2024-07-14-remarks-to-media.html (+ 2024-07-14-fbi-statement, 2024-07-14-update-on-investigation)",
        "kind": "official",
        "pages": "",
    },
    "FBI-0729": {
        "title": "FBI: Investigative Updates on the Butler, Pennsylvania, Assassination Attempt (29 July media "
                 "call transcript) and SAC Kevin Rojek's prepared remarks",
        "author": "FBI (Deputy Director Abbate, SAC Rojek)",
        "date": "2024-07-29",
        "url": "https://www.fbi.gov/news/speeches-and-testimony/investigative-updates-on-the-butler-pennsylvania-assassination-attempt",
        "local": "sources/fbi/2024-07-30-abbate-investigative-updates.html ; sources/fbi/2024-07-rojek-press-briefing.html",
        "kind": "official",
        "pages": "",
    },
    "FBI-ABBATE": {
        "title": "Deputy Director Abbate's Opening Statement to the Joint Hearing of the Senate Judiciary and "
                 "HSGAC Committees",
        "author": "FBI",
        "date": "2024-07-30",
        "url": "https://www.fbi.gov/news/speeches-and-testimony/deputy-director-abbates-opening-statement-to-the-joint-hearing-of-the-senate-judiciary-and-homeland-security-and-governmental-affairs-committees",
        "local": "sources/fbi/2024-07-30-abbate-opening-statement.html",
        "kind": "official",
        "pages": "",
    },
    "FBI-0828": {
        "title": "FBI Remarks to Media on the Butler, Pennsylvania, Assassination Attempt (28 Aug call "
                 "transcript) and SAC Rojek's prepared remarks",
        "author": "FBI (SAC Kevin Rojek, EAD Robert Wells)",
        "date": "2024-08-28",
        "url": "https://www.fbi.gov/news/speeches-and-testimony/remarks-to-media-on-the-butler-pennsylvania-assassination-attempt-08282024",
        "local": "sources/fbi/2024-08-28-remarks-to-media.html ; sources/fbi/2024-08-28-rojek-remarks.html",
        "kind": "official",
        "pages": "",
    },
    "FBI-PHOTOS": {
        "title": "FBI: Butler Investigation Evidence Photos (rifle, rifle and backpack, IEDs in trunk, A/C unit)",
        "author": "FBI",
        "date": "2024-08-28",
        "url": "https://www.fbi.gov/news/press-releases/butler-investigation-photos",
        "local": "sources/fbi/2024-08-28-butler-investigation-photos.html ; sources/fbi/photos/",
        "kind": "official",
        "pages": "",
    },
}
