# Better Indian railway data: what was found (25 Dec 2026)

Status words: **opened** = the file or page was read. **listed** = seen in an index or search result only.

## 1. Best find: Sambalpur division, East Coast Railway (official)
Main candidate line: Titlagarh - Balangir - Sambalpur - Jharsuguda (230.5 km in the 2023 timetable).

| What | Where | Status |
|---|---|---|
| Working timetable from 1 Jan 2026 (also Khurda Road and Waltair divisions) | https://oldeastcoastrail.indianrailways.gov.in/view_section.jsp?lang=0&id=0,2,484,1020 | listed (PDF did not finish loading) |
| Working timetable No. 20, from 1 Oct 2023: km and running time for every block section, spare time per train, speeds, signalling type | https://eastcoastrail.indianrailways.gov.in/uploads/files/1697628048596-Time%20Table.pdf (saved copy; site has moved to "oldeastcoastrail") | opened, in part |
| Station plans ("Mini IP"), 71 of 72 table rows have a link | https://oldeastcoastrail.indianrailways.gov.in/view_section.jsp?lang=0&id=0,6,932,938 | 1 opened (Balangir) |
| Station rule books (SWR): track lengths, which trains may move at the same time | same page | 1 opened from this division (Charmal, 2013) |

Balangir plan shows signal spacing, every track, its usable length, points and neighbouring stations with km.
Other rule books opened: Amagura and Keutguda (Waltair division, 2024). Same kind of content.
Khurda Road division: rule books listed for about 95 stations, but many links are missing and the working ones seen are from 2014.

Running times, Sambalpur to Titlagarh (km, minutes; 2023 book): SBP-HKG 7.0, 9; HKG-GBQ 9.6, 6; GBQ-ATS 7.5, 6; ATS-DOBH 6.2, 4; DOBH-BRGA 12.0, 7; BRGA-BRPL 19.1, 12; BRPL-DJX 14.3, 8; DJX-KHPL 12.7, 8; KHPL-LSX 11.1, 7; LSX-BLGR 18.6, 12; BLGR-DFR 17.3, 12; DFR-SFC 17.5, 10; SFC-BUDM 8.6, 5; BUDM-SFK 9.9, 7; SFK-TIG 10.1, 10.
The book gives one time per section. It does not say if it is for goods or passenger trains. These were read by an automatic reader: recheck against the PDF.

## 2. Delays: September 2024, whole country
https://github.com/KoyenaChowdhury/RSTGCN - downloaded and checked. Paper: https://arxiv.org/html/2510.01262
- 1,282,325 rows, 3,892 passenger trains, 4,735 stations, 30 days. Timetable and actual arrival per stop.
- Limits: no goods trains, stops only (no passing times), causes not given. Departure delay is a copy of arrival delay in 100% of rows. Early arrivals never appear.
- Collected from runningstatus.in, not from Indian Railways. No licence stated; authors say "available for research purposes". Ask them before republishing the data.
- Our cut for the 15 lines is not published here, because the source states no licence.

## 3. Goods trains and spare time (official totals only)
- Goods average speed 23.6 km/h in 2019-20; planned below 30 km/h between DDU, Prayagraj and Kanpur; the 97 timetabled goods trains of Oct 2020 planned at 36 km/h on average (20 to 55). Audit report 22 of 2021: https://d1jmc0u14z2tmp.cloudfront.net/uploads/download_audit_report/2021/22%20of%202021-0624d80426ef498.58288689.pdf
- Spare time: traffic allowance ranged from 7% to 38% by train and zone; 24% total allowance on the 50 least punctual express trains. So our flat 7% is at the low end.
- Causes and counts of failures: https://d1jmc0u14z2tmp.cloudfront.net/uploads/research_paper/RES-220900-Peer-Reviewed-Case-Study-on-Punctuality-20230807-052050-1-068f089ca70b4b7-79400532.pdf (no minutes per failure type found)

## 4. Only by asking
1. IIT Bombay, railway operations research group. They modelled the Prayagraj division with real data (106 stations, 476 loops, 900 blocks): https://www.ee.iitb.ac.in/~belur/pdfs/c17atcssir1.pdf . The tool page says to contact them for access: https://www.ee.iitb.ac.in/~belur/railways/mixed-traffic-section-simulator/ . Covers our DDU-Naini, Prayagraj-Kanpur and Tundla-Panki lines.
2. RTI application to East Coast Railway on rtionline.gov.in for one line and one week: goods train times at each station, and breakdowns with place, start and duration. May be refused.

## 5. Not useful
- Kaggle delay sets: listings give no clear source or licence.
- Scribd copies of working timetables: contents not visible, uploaded by third parties.
- Adra and Chakradharpur 2025 timetables (third-party copies): passenger times and speeds; no goods running times seen.
- Central Railway rule book file naming Asvali and Kasbe Sukene (Igatpuri-Manmad line): listed only, page has moved.
