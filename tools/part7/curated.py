"""Curated Part 7 inputs (staff, owners, finance) transcribed from cited sources.
Every row names its source URL. Dates: ISO; granularity day/month/year.
Amounts: whole pounds (GBP, nominal). Blank = unknown.
"""
W_MGR='https://en.wikipedia.org/wiki/List_of_Manchester_United_F.C._managers'
MI_MGR='https://www.mufcinfo.com/manupag/managers/'
W_CLUB='https://en.wikipedia.org/wiki/Manchester_United'
W_GLZ='https://en.wikipedia.org/wiki/Glazer_ownership_of_Manchester_United'
CITYAM='https://www.cityam.com/?p=2088952'
PRINT='https://theprint.in/sport/a-short-history-of-manchester-uniteds-ownership/1230897'
W_ACAD='https://wiki.krisyotam.com/content/wikipedia_en_all_nopic_2026-03/Manchester_United_Academy'
W_RES_OLD='https://en.wikipedia-on-ipfs.org/wiki/Manchester_United_F.C._Reserves_and_Academy'
W_WOMEN='https://en.wikipedia.org/wiki/Manchester_United_Women'
W_WFC='https://wiki.krisyotam.com/content/wikipedia_en_all_nopic_2026-03/Manchester_United_WFC'
ITV='https://www.itv.com/news/granada/2026-08-03/marc-skinner-steps-down-as-manchester-united-women-head-coach'
ESPN='https://africa.espn.com/football/story/_/id/49535666/eva-olid-named-man-united-women-head-coach'
FY26='https://www.businesswire.com/news/home/20260923900811/en/Manchester-United-PLC-Reports-Fourth-Quarter-and-Full-Year-Fiscal-2026-Results'
FY25='https://ir.manutd.com/~/media/Files/M/Manutd-IR/Governance%20Document/4q2025-earnings-release.pdf'
FY24='https://ir.manutd.com/~/media/Files/M/Manutd-IR/Governance%20Document/june-2024-mu-plc-earnings-release.pdf'
FY22='https://businesswire.com/news/home/20220919005630/en/Manchester-United-PLC-Reports-Fourth-Quarter-and-Full-Year-Fiscal-2022-Results'
FY21='https://www.businesswire.com/news/home/20210917005070/en'
FY20='https://www.businesswire.com/news/home/20201021005411/en'
FY19='https://www.benzinga.com/node/14478642'
FY18='https://ir.manutd.com/~/media/Files/M/Manutd-IR/Governance%20Document/jun-2018-mu-plc-earnings-release.pdf'
F17='https://www.sec.gov/Archives/edgar/data/1549107/000104746917006366/a2233228z20-f.htm'
FY16='https://ir.manutd.com/~/media/Files/M/Manutd-IR/Governance%20Document/mu-plc-earnings-release-q4-fy-2016.pdf'
FY15='https://ir.manutd.com/~/media/Files/M/Manutd-IR/Governance%20Document/manchester-united-plc-4q14-earnings-release.pdf'

# teams.csv
TEAMS=[  # team_code|team_name|team_type|age_level|valid_from|valid_to
 'first_team|Manchester United (first team)|first_team||1878|',
 'reserves|Reserves|reserve||1878|',
 'u23|Under-23s|academy|U23||',
 'u21|Under-21s|academy|U21||',
 'u18|Under-18s|academy|U18||',
 'women|Manchester United Women|women||2018|',
 'women_u21|Manchester United Women Under-21s|women|U21||',
 'board|Club board and executive|first_team|||',
]
ROLES=[ # role_code|role_name|role_group|description
 'manager|Manager / head coach|head_of_team|Person in charge of the team: covers secretary (pre-1914 selection-committee era), secretary-manager, manager, team manager and head coach.',
 'caretaker_manager|Caretaker / interim manager|head_of_team|Temporary person in charge of the team.',
 'assistant_manager|Assistant manager / assistant head coach|coaching_staff|First-team assistant to the manager.',
 'first_team_coach|First-team coach|coaching_staff|First-team coach below the assistant manager.',
 'goalkeeping_coach|Goalkeeping coach|coaching_staff|First-team goalkeeping coach.',
 'fitness_coach|Fitness / physical performance coach|coaching_staff|First-team physical performance or strength coach (not medical).',
 'chairman|Chairman / co-chairman|football_executive|Chair of the club board.',
 'chief_executive|Chief executive|football_executive|Chief executive or executive vice-chairman.',
 'director_of_football|Director of football|football_executive|Director of football.',
 'sporting_director|Sporting director|football_executive|Sporting director.',
 'technical_director|Technical director|football_executive|Technical director.',
 'performance_director|Director of performance|football_executive|Head of sports science and performance.',
 'academy_director|Academy director|football_executive|Director of the academy.',
 'director_of_womens_football|Director of women\'s football|football_executive|Director of women\'s football.',
]
# Staff tenures. person|role_code|team_code|title_as_used|appointment_type|start|start_gran|end|end_gran|end_reason|source|note
# First-team managers: MUFCInfo managers page is primary; Wikipedia dates recorded in note where they differ.
TENURES='''
Alf Albut|manager|first_team|Secretary|permanent|1892||1900||unknown|MI|Wikipedia gives 1889 to 26 May 1900; MUFCInfo match pages credit Albut from 1886
James West|manager|first_team|Secretary|permanent|1900||1903||resigned|MI|Wikipedia: 27 May 1900 to Sep 1903
Ernest Mangnall|manager|first_team|Secretary|permanent|1903-10-02||1912-08-21||moved_role|MI|Wikipedia: 10 Oct 1903 to 9 Sep 1912
T. J. Wallworth|caretaker_manager|first_team|Acting secretary|caretaker|1912-09-09||1912-10-28||unknown|MI|Wikipedia end 20 Oct 1912; not in official manager lists
John Bentley|manager|first_team|Secretary|permanent|1912-10-28||1914-12-28||unknown|MI|
John Robson|manager|first_team|Manager|permanent|1914-12-28||1921-10-31||unknown|MI|Wikipedia: first full-time manager
John Chapman|manager|first_team|Manager|permanent|1921-10-31||1926-10-08||dismissed|MI|Suspended by the FA 8 Oct 1926 (Wikipedia)
Clarence Hilditch|caretaker_manager|first_team|Player-manager|caretaker|1926-10-08||1927-04-13||unknown|MI|
Herbert Bamlett|manager|first_team|Manager|permanent|1927-04-13||1931-11-09||unknown|MI|
Walter Crickmer|caretaker_manager|first_team|Acting manager (secretary)|caretaker|1931-11-09||1932-08-01||unknown|MI|Wikipedia end 13 Jul 1932
Scott Duncan|manager|first_team|Manager|permanent|1932-08-01||1937-11-09||resigned|MI|Wikipedia: 13 Jul 1932 to 7 Nov 1937
Walter Crickmer|caretaker_manager|first_team|Acting manager (secretary)|caretaker|1937-11-09||1945-02-15||unknown|MI|Second spell
Matt Busby|manager|first_team|Manager|permanent|1945-10-01||1969-08-11||moved_role|MI|Wikipedia end 4 Jun 1969
Jimmy Murphy|caretaker_manager|first_team|Caretaker manager|caretaker|1958-02-07||1958-06-30||moved_role|MI|In charge while Busby recovered from the Munich air disaster; sits inside the Busby tenure
Wilf McGuinness|manager|first_team|Chief coach / manager|permanent|1969-08-11||1970-12-27||dismissed|MI|Wikipedia: 4 Jun 1969 to 29 Dec 1970
Matt Busby|caretaker_manager|first_team|Manager (temporary return)|caretaker|1970-12-29||1971-06-08||moved_role|MI|
Frank O'Farrell|manager|first_team|Manager|permanent|1971-06-08||1972-12-19||dismissed|MI|
Tommy Docherty|manager|first_team|Manager|permanent|1972-12-22||1977-07-04||dismissed|MI|
Dave Sexton|manager|first_team|Manager|permanent|1977-07-14||1981-04-30||dismissed|MI|
Ron Atkinson|manager|first_team|Manager|permanent|1981-06-09||1986-11-04||dismissed|MI|Wikipedia end 6 Nov 1986
Alex Ferguson|manager|first_team|Manager|permanent|1986-11-06||2013-05-19||retired|MI|
David Moyes|manager|first_team|Manager|permanent|2013-07-01||2014-04-22||dismissed|MI|
Ryan Giggs|caretaker_manager|first_team|Player/caretaker manager|caretaker|2014-04-22||2014-05-18||moved_role|MI|Wikipedia end 11 May 2014
Louis van Gaal|manager|first_team|Manager|permanent|2014-05-19||2016-05-23||dismissed|MI|Wikipedia start 16 Jul 2014
José Mourinho|manager|first_team|Manager|permanent|2016-05-26||2018-12-18||dismissed|MI|Wikipedia start 27 May 2016
Ole Gunnar Solskjær|caretaker_manager|first_team|Caretaker manager|caretaker|2018-12-19||2019-03-28||moved_role|MI|Made permanent 28 Mar 2019
Ole Gunnar Solskjær|manager|first_team|Manager|permanent|2019-03-28||2021-11-21||dismissed|MI|
Michael Carrick|caretaker_manager|first_team|Caretaker manager|caretaker|2021-11-21||2021-12-02||resigned|MI|
Ralf Rangnick|caretaker_manager|first_team|Interim manager|interim|2021-12-03||2022-05-29||moved_role|MI|MUFCInfo start 29 Nov 2021 (announcement, overlaps Carrick); Wikipedia 3 Dec 2021 to 22 May 2022; start set to 3 Dec 2021 to avoid overlap
Erik ten Hag|manager|first_team|Manager|permanent|2022-05-23||2024-10-28||dismissed|MI|MUFCInfo start 21 Apr 2022 (announcement, overlaps Rangnick); Wikipedia 23 May 2022; start set to 23 May 2022 to avoid overlap
Ruud van Nistelrooy|caretaker_manager|first_team|Interim manager|interim|2024-10-28||2024-11-11||left_by_mutual_consent|MI|
Ruben Amorim|manager|first_team|Head coach|permanent|2024-11-11||2026-01-05||dismissed|MI|
Darren Fletcher|caretaker_manager|first_team|Interim head coach|interim|2026-01-05||2026-01-13||moved_role|MI|
Michael Carrick|manager|first_team|Head coach|interim|2026-01-13||2026-11-12||dismissed|MI;NST|Reuters (12 Nov 2026) confirms dismissal; Wikipedia (as of 10 Sep 2026): interim until 22 May 2026, then permanent; MUFCInfo: sacked 12 Nov 2026
Mauricio Pochettino|manager|first_team|Head coach|permanent|2026-11-13||||current|MI;CLUB;NST2|Appointed 13 Nov 2026 on a deal to the end of 2028-29 (reported two and a half years); began work 18 Nov 2026
Jimmy Murphy|manager|reserves|Reserves manager|permanent|1946|year|1964|year|unknown|RESOLD|Wikipedia also calls him first-team assistant manager
Wilf McGuinness|manager|reserves|Reserves manager|permanent|1964|year|1969|year|moved_role|RESOLD|
John Aston Sr.|manager|reserves|Reserves manager|permanent|1969|year|1970|year|unknown|RESOLD|
Wilf McGuinness|manager|reserves|Reserves manager|permanent|1970|year|1971|year|unknown|RESOLD|Second spell
Bill Foulkes|manager|reserves|Reserves manager|permanent|1971|year|1974|year|unknown|RESOLD|
Jack Crompton|manager|reserves|Reserves manager|permanent|1974|year|1981|year|unknown|RESOLD|
Brian Whitehouse|manager|reserves|Reserves manager|permanent|1981|year|1991|year|unknown|RESOLD|
Bryan Robson (Pop) and Jimmy Ryan|manager|reserves|Reserves managers (joint)|joint|1991|year|1995|year|unknown|RESOLD|Newer page gives 1991-2000; needs review
Mike Phelan|manager|reserves|Reserves manager|permanent|2000|year|2001|year|unknown|RESOLD|Also 2002
Brian McClair|manager|reserves|Reserves manager|permanent|2001|year|2002|year|unknown|RESOLD|
Ricky Sbragia|manager|reserves|Reserves manager|permanent|2002|year|2005|year|unknown|RESOLD|Second spell 2017-2019 (reserves/U23)
René Meulensteen|manager|reserves|Reserves manager|permanent|2005|year|2006|year|unknown|RESOLD|
Brian McClair|manager|reserves|Reserves manager|permanent|2006|year|2008|year|unknown|RESOLD|Older page also lists 2004-2005
Ole Gunnar Solskjær|manager|reserves|Reserves manager (joint with Warren Joyce)|joint|2008|year|2011|year|unknown|RESOLD|
Warren Joyce|manager|reserves|Reserves manager (joint with Solskjær, then sole)|joint|2008|year|2016|year|unknown|RESOLD|Sole charge from Dec 2010
Nicky Butt|caretaker_manager|reserves|Interim reserves manager|interim|2016|year|2017|year|unknown|RESOLD|
Ricky Sbragia|manager|u23|Under-23 manager|permanent|2017|year|2019|year|unknown|RESOLD|
Neil Wood|manager|u21|Under-23/Under-21 manager|permanent|2019|year|2022|year|unknown|ACAD|
Mark Dempsey|manager|u21|Under-21 manager|permanent|2022|year|2023|year|moved_role|ACAD|
Travis Binnion|manager|u21|Under-21 manager|permanent|2023|year|2026|year|moved_role|ACAD|Now a first-team coach (Wikipedia)
Adam Lawrence|manager|u21|Under-21 head coach|permanent|2026|year|||current|ACAD|
Neil Ryan|manager|u18|Under-18 head coach|permanent|2018-07-21|day|2025|year|unknown|ACAD|Start is the date of the appointment citation
Darren Fletcher|manager|u18|Under-18 lead coach|permanent|2025-07-14|day|||current|ACAD|Start is the date of the appointment citation
Casey Stoney|manager|women|Head coach|permanent|2018-06-08|day|2021-05-16|day|resigned|WOMEN|
Marc Skinner|manager|women|Head coach|permanent|2021-07-29|day|2026-08-03|day|left_by_mutual_consent|WOMEN;ITV|
Eva Olid|manager|women|Head coach|permanent|2026-08-05|day|||current|ESPN;WOMEN|
Charlotte Healy|manager|women_u21|Women's Under-21 manager|permanent|2019|year|2024|year|unknown|WOMEN|
Melissa Hamer-Brown|manager|women_u21|Women's Under-21 manager|permanent|2024|year|||current|WOMEN|
Jimmy Murphy|assistant_manager|first_team|Assistant manager / first-team coach|permanent|1945|year|||unknown|BR|Partnership with Busby from 1945; end not stated
Tommy Cavanagh|assistant_manager|first_team|Assistant to Tommy Docherty|permanent|1972-12|month|||unknown|BR|
Mick Brown|assistant_manager|first_team|Assistant to Ron Atkinson|permanent|||||unknown|BR|Dates not stated
Archie Knox|assistant_manager|first_team|Assistant manager|permanent|1986|year|1991-04|month|moved_role|KNOX;RFFH|Left for Rangers
Brian Kidd|assistant_manager|first_team|Assistant manager|permanent|1991|year|1998-12|month|moved_role|RFFH;BR|Left to manage Blackburn
Jimmy Ryan|assistant_manager|first_team|Assistant manager|permanent|1998|year|1998|year|unknown|RFFH|First spell, after Kidd left
Steve McClaren|assistant_manager|first_team|Assistant manager|permanent|1999|year|2001|year|moved_role|MCC;RFFH|One source gives a 1998 start
Mike Phelan|first_team_coach|first_team|First-team coach|permanent|2001|year|2008-09-03|day|moved_role|PHELAN|
Jimmy Ryan|assistant_manager|first_team|Assistant manager|permanent|2001|year|2002|year|unknown|RFFH|Second spell
Carlos Queiroz|assistant_manager|first_team|Assistant manager|permanent|2002|year|2003|year|moved_role|RFFH;BR|Left for Real Madrid
Walter Smith|assistant_manager|first_team|Assistant manager|permanent|2003|year|2004|year|moved_role|RFFH|Left to manage Scotland
Carlos Queiroz|assistant_manager|first_team|Assistant manager|permanent|2004|year|2008|year|moved_role|RFFH;BR|One source gives 2007 for his departure
René Meulensteen|first_team_coach|first_team|First-team coach|permanent|2007|year|2013|year|moved_role|MEUL|
Mike Phelan|assistant_manager|first_team|Assistant manager|permanent|2008-09-03|day|2013-05|month|moved_role|PHELAN|Left after Ferguson retired
Steve Round|first_team_coach|first_team|First-team coach|permanent|2013|year|2014|year|unknown|BR|Appointed by Moyes; years inferred from Moyes tenure, needs review
Phil Neville|first_team_coach|first_team|First-team coach|permanent|2013|year|2014|year|unknown|BR|Appointed by Moyes; years inferred from Moyes tenure, needs review
Mike Phelan|first_team_coach|first_team|First-team coach|permanent|2018-12-19|day|2019-05-10|day|moved_role|PHELAN|
Mike Phelan|assistant_manager|first_team|Assistant manager|permanent|2019-05-10|day|||unknown|PHELAN|End not stated
Steve McClaren|assistant_manager|first_team|Assistant coach|permanent|2022|year|||unknown|MCC|Second spell; end not stated
Ruud van Nistelrooy|assistant_manager|first_team|Assistant coach|permanent|2024-07|month|2024-10-28|day|moved_role|NST|
Ryan Giggs|first_team_coach|first_team|First-team coach|permanent|2013|year|2014-04-22|day|moved_role|BR|Appointed by Moyes
Ryan Giggs|assistant_manager|first_team|Assistant manager|permanent|2014-05-19|day|2016|year|unknown|CLUB;NST|
Steve Holland|assistant_manager|first_team|Assistant head coach|permanent|2026-01-13|day|2026-11-13|day|dismissed|IRT;MUC26;YARD|Joined with Carrick; departure confirmed with Carrick's (Nov 2026)
Travis Binnion|first_team_coach|first_team|First-team coach|permanent|2026-01-13|day|2026-11-13|day|dismissed|IRT;MUC26;YARD|Retained from Fletcher's interim staff; left with Carrick
Jonny Evans|first_team_coach|first_team|First-team coach|permanent|2026-01-13|day|2026-11-13|day|dismissed|IRT;MUC26;YARD|Also head of loans and pathways; left with Carrick
Jonathan Woodgate|first_team_coach|first_team|First-team coach|permanent|2026-01-13|day|2026-11-13|day|dismissed|IRT;MUC26;YARD|Joined with Carrick; left with Carrick
Craig Mawson|goalkeeping_coach|first_team|Lead first-team goalkeeping coach|permanent|2019|year|2026-11-13|day|dismissed|MUC26;YARD|With the first-team coaching staff since 2019; left with Carrick
Jesús Pérez|assistant_manager|first_team|Assistant manager|permanent|2026-11-18|day|||current|RMU;SI5;YARD|Pochettino's long-time assistant; staff confirmed about 18 Nov 2026
Miguel D'Agostino|assistant_manager|first_team|Assistant coach|permanent|2026-11-18|day|||current|RMU;SI5;YARD|Staff confirmed about 18 Nov 2026
Toni Jiménez|goalkeeping_coach|first_team|Goalkeeping coach|permanent|2026-11-18|day|||current|RMU;SI5;YARD|Staff confirmed about 18 Nov 2026
Sebastiano Pochettino|fitness_coach|first_team|Sports scientist / fitness coach|permanent|2026-11-18|day|||current|RMU;SI5;YARD|Staff confirmed about 18 Nov 2026
Connor King|goalkeeping_coach|first_team|Assistant first-team goalkeeping coach|permanent|||||current|CLUB;OWNER|Stayed on under Pochettino rather than leaving with Carrick (owner, 5 Dec 2026); start not in sources
Charlie Owen|fitness_coach|first_team|First-team lead physical performance coach|permanent|||||current|CLUB;BB1;OWNER|No departure reported when Carrick left; still listed on club staff; role under Pochettino not detailed
Michael Clegg|fitness_coach|first_team|First-team strength and power coach|permanent|||||current|CLUB;OWNER|No departure reported when Carrick left; still listed on club staff (owner); role under Pochettino not detailed
Edward Leng|fitness_coach|first_team|Physical performance coach|permanent|||||current|BB1|Inherited from Carrick's staff (Britbrief, 15 Nov 2026); start not in sources
Sam Wilson|fitness_coach|first_team|First-team fitness coach|permanent|2026-11|month|||current|BB2|Reported (Manchester Evening News via Britbrief, 23 Nov 2026) to have started the week of 16 Nov 2026; ex-Arsenal and Parma; no club statement quoted; needs review
Harold Hardman|chairman|board|Chairman|permanent|1951|year|1965|year|died|GLZ|
Louis Edwards|chairman|board|Chairman|permanent|1965|year|1980|year|died|GLZ|
Martin Edwards|chairman|board|Chairman|permanent|1980|year|||unknown|GLZ|End not in sources read
Joel Glazer|chairman|board|Co-chairman|permanent|||||current|CLUB|Start not in sources read
Avram Glazer|chairman|board|Co-chairman|permanent|||||current|CLUB|Start not in sources read
Ed Woodward|chief_executive|board|Executive vice-chairman|permanent|||||resigned|CLUB|Left in 2021 per source (end year only)
Omar Berrada|chief_executive|board|Chief executive officer|permanent|||||current|CLUB|Start not in sources read
Jason Wilcox|technical_director|board|Technical director|permanent|2024-04-19|day|2025-06-04|day|moved_role|WILCOX|
Jason Wilcox|director_of_football|board|Director of football|permanent|2025-06-04|day|2026-12-01|day|dismissed|WILCOX;AJ;IWF|Club said he left by mutual agreement; widely reported as removed by Ratcliffe
Dan Ashworth|sporting_director|board|Sporting director|permanent|2024|year|2024-12-08|day|dismissed|WILCOX;SITC|Appointed about two months after Wilcox (mid-2024); left after about five months
Sam Erith|performance_director|board|Director of performance|permanent|||2026-12-01|day|dismissed|ERITH|Relieved of duties, reported 1 Dec 2026 (The Athletic via readmanutd); start not in sources
Steve Torpey|academy_director|board|Director of Academy|permanent|2025-08-21|day|||current|ACAD|Start is the date of the appointment citation
Matt Johnson|director_of_womens_football|board|Director of women's football|permanent|||||current|WFC|
'''
SRC={'MI':MI_MGR,'W':W_MGR,'RESOLD':W_RES_OLD,'ACAD':W_ACAD,'WOMEN':W_WOMEN,'WFC':W_WFC,'ITV':ITV,'ESPN':ESPN,'CLUB':W_CLUB,'GLZ':W_GLZ}

# Owners: name|type|controlled_by|staff_name|source|note
OWNERS='''
Lancashire and Yorkshire Railway|company|||GLZ|Newton Heath LYR was the works team of the railway depot, 1878 to 1892
Newton Heath (limited company shareholders)|other_institution|||PRINT|Club became a limited company in 1892
John Henry Davies|individual|||CLUB|Rescued the club in 1902 with three other local businessmen; principal benefactor until his death in Oct 1927
James W. Gibson|individual|||CLUB|Invested in and took control of the club in Dec 1931; died 1951
Lillian Gibson|individual|||CLUB;GLZ|Widow of James Gibson; inherited the holding in 1951 and died Jan 1971 (the Glazer-ownership article names her Violet)
Alan Gibson|individual|||GLZ|Son of James Gibson; sold shares to Martin Edwards
Louis Edwards|individual|||GLZ|
Martin Edwards|individual|||GLZ|
London Stock Exchange public shareholders|public_shareholders|||GLZ|Free float 1991 to 2005
Cubic Expression|company|||GLZ|Investment vehicle of John Magnier and J. P. McManus
John Magnier and J. P. McManus|family_group|||GLZ|Owners of Cubic Expression
Harry Dobson|individual|||GLZ|
Glazer family|family_group|||GLZ|Malcolm Glazer (died 28 May 2014) and his children
Red Football|company|Glazer family||GLZ|Glazer holding company for the takeover; later Red Football Shareholder Limited
New York Stock Exchange Class A shareholders|public_shareholders|||GLZ|Free float from the Aug 2012 IPO
Baron Capital|company|||GLZ|
Jim Ratcliffe|individual|||GLZ|
Trawlers Ltd|company|Jim Ratcliffe||GLZ|Ratcliffe's vehicle for the Feb 2024 purchase
INEOS|company|Jim Ratcliffe||IRT24|Ratcliffe's company; took over the holding from Trawlers Ltd on 19 Dec 2024 (SEC filing)
'''
# Stakes: owner|holding_entity|start|start_gran|end|end_gran|equity_pct|equity_precision|control_role|source|note
STAKES='''
Lancashire and Yorkshire Railway|Newton Heath LYR (works club)|1878|year|1892|year|||controlling|GLZ|Works team; no share capital
John Henry Davies|Manchester United Football Club Ltd|1902|year|1927-10|month|||controlling|CLUB|Shares held with three other businessmen; percentages not in sources
James W. Gibson|Manchester United Football Club Ltd|1931-12|month|1951|year|||controlling|CLUB|
Lillian Gibson|Manchester United Football Club Ltd|1951|year|1971-01|month|||significant_minority|CLUB;GLZ|Ownership passed to widow, chairmanship to Harold Hardman
Alan Gibson|Manchester United Football Club Ltd|1971-01|month|||||minority|CLUB|Inherited his mother's shares; sold part to Martin Edwards in 1978
Louis Edwards|Manchester United Football Club Ltd|1964-01|month|1980|year|54|exact|controlling|CLUB;PRINT|Accumulated 54% for about £40,000 and took control Jan 1964 (Wikipedia)
Martin Edwards|Manchester United Football Club Ltd|1980|year|||||controlling|GLZ|Majority shareholder from 1980; percentage and end not in sources
London Stock Exchange public shareholders|Manchester United plc|1991|year|2005-06-22|day|||public_float|GLZ|Delisted 22 Jun 2005
Cubic Expression|Manchester United plc|2001|year|2005-05-12|day|28.7|exact|significant_minority|GLZ;PRINT|Percentage is at sale
Red Football|Manchester United plc|2003-03-02|day|2003-09-26|day|2.9|exact|minority|GLZ|
Red Football|Manchester United plc|2003-09-26|day|2003-10-20|day|3.17|exact|minority|GLZ|
Red Football|Manchester United plc|2003-10-20|day|2003-11-29|day|8.93|exact|minority|GLZ|
Red Football|Manchester United plc|2003-11-29|day|2004-02-12|day|15|at_least|significant_minority|GLZ|Reported as around 15%
Red Football|Manchester United plc|2004-02-12|day|2004-06|month|16.31|exact|significant_minority|GLZ|
Red Football|Manchester United plc|2004-06|month|2004-10|month|19|at_least|significant_minority|GLZ|Reported as over 19%
Red Football|Manchester United plc|2004-10|month|2005-05-12|day|||significant_minority|GLZ|Reported as nearing 30%
Red Football|Manchester United plc|2005-05-12|day|2005-05-16|day|74.81|exact|controlling|GLZ|Just under 57% after buying Cubic Expression, 62% with Dobson's stake, 74.81% after a further 12.8%
Red Football|Manchester United plc|2005-05-16|day|2005-05-23|day|75.7|exact|controlling|GLZ|
Red Football|Manchester United plc|2005-05-23|day|2005-06-14|day|76.2|exact|controlling|GLZ|
Red Football|Manchester United plc|2005-06-14|day|2005-06-28|day|97.3|exact|controlling|GLZ|
Red Football|Manchester United Ltd|2005-06-28|day|2012-08-10|day|98|at_least|controlling|GLZ|Squeeze-out of remaining holders followed
Glazer family|Manchester United plc (NYSE)|2012-08-10|day|2024-02-20|day|||controlling|GLZ|Class B shares (10 votes each); percentage over the period not in sources
New York Stock Exchange Class A shareholders|Manchester United plc (NYSE)|2012-08-10|day|||||public_float|GLZ|About 10% sold at IPO
Baron Capital|Manchester United plc (NYSE)|2014-03|month|2014-09|month|5.8|exact|minority|GLZ|
Baron Capital|Manchester United plc (NYSE)|2014-09|month|||9.2|exact|minority|GLZ|End not in sources
Trawlers Ltd|Manchester United plc (NYSE)|2024-02-20|day|2024|year|26.2|exact|significant_minority|GLZ;SKY|25% bought from the Glazers and other holders plus new shares from the first investment tranche; 26.2% from a summary, needs review
Trawlers Ltd|Manchester United plc (NYSE)|2024|year|2024-12-18|day|27.7|exact|significant_minority|GLZ;IRT24|27.70% before the final $100m tranche (Irish Times)
INEOS|Manchester United plc (NYSE)|2024-12-18|day|||28.94|exact|significant_minority|IRT24;CLUB|After the final $100m tranche; shares moved from Trawlers to INEOS 19 Dec 2024. No later change found in 2025-2026 reporting
Glazer family|Manchester United plc (NYSE)|2024-12-18|day|||71.06|exact|controlling|CLUB|Wikipedia infobox figure (current as published); a City AM table gives 44% for the Glazer siblings
'''
# Finance events: date|gran|type|owner|amount_gbp|precision|reported_amount|reported_currency|borrower|source|note
EVENTS='''
1902|year|equity_investment|John Henry Davies|2000|exact|||Manchester United Football Club Ltd|CLUB|Four businessmen each willing to invest £500 (total of four); club debts were £2,670
1931-12|month|equity_investment|James W. Gibson|2000|exact|||Manchester United Football Club Ltd|CLUB|
1964-01|month|share_purchase|Louis Edwards|40000|exact|||Manchester United Football Club Ltd|CLUB|About £40,000 to accumulate a 54% holding
1991|year|share_issue_to_public|London Stock Exchange public shareholders|6700000|exact|||Manchester United plc|CLUB|Figure from a summary of the Wikipedia article; needs review
2003-03-02|day|share_purchase|Red Football|9000000|exact|||Red Football|GLZ|About £9 million for 2.9%
2005-05-12|day|share_purchase|Red Football|||||Red Football|GLZ|Bought Cubic Expression's 28.7%; price not stated
2005-06-28|day|share_purchase|Red Football|790000000|exact|||Red Football|GLZ|Total takeover valuation about £790 million (one passage says almost £800 million)
2005|year|debt_raised|Red Football|660000000|exact|||Red Football and Manchester United|GLZ|Total buyout borrowing of £660m from Citadel, Och-Ziff and Perry Capital; £265m to £275m secured on the club; interest about £62m a year
2005|year|debt_raised|Red Football|||||Red Football Joint Venture|GLZ|PIK loans at 14.25%, held at holding-company level; amount not stated
2010-01|month|debt_raised|Manchester United|250000000|exact|||Manchester United|GLZ|Sterling bond, 8.75%, due 2017
2010-01|month|debt_raised|Manchester United||calculated|425000000|USD|Manchester United|GLZ|Dollar bond, 8.375%; total bond raising £504m
2010-01|month|debt_repaid|Manchester United|509000000|at_least|||Manchester United|GLZ|Almost all of the £509m bank debt repaid from the bond
2010-11|month|debt_repaid|Glazer family|220000000|exact|||Red Football Joint Venture|GLZ|Remaining PIK loans repaid; club says none of its money used
2012-08-10|day|share_issue_to_public|New York Stock Exchange Class A shareholders||calculated|233000000|USD|Manchester United plc|GLZ;CITYAM;PRINT|IPO raised about $233m; part went to the Glazers
2012-11|month|debt_repaid|Manchester United|62600000|exact|||Manchester United|GLZ|IPO proceeds repaid £62.6m of bonds
2013-05|month|debt_refinanced|Manchester United|||||Manchester United|GLZ|New loan; debts about £307m; saves £10m a year interest
2015-06|month|debt_refinanced|Manchester United||calculated|425000000|USD|Manchester United|FY15|New 3.79% senior secured notes due 2027; repaid $269.2m 8.375% notes and $90.7m term loan
2016|year|dividend_paid|Glazer family|20084000|exact|||Manchester United plc|FY16|FY2016 dividends paid
2017|year|dividend_paid|Glazer family|23295000|exact|||Manchester United plc|FY18|FY2017 dividends paid
2018|year|dividend_paid|Glazer family|21982000|exact|||Manchester United plc|FY18|FY2018 dividends paid (to all shareholders)
2022|year|dividend_paid|Glazer family|33600000|exact|||Manchester United plc|FY22|FY2022 dividends paid (to all shareholders)
2024-02-20|day|share_purchase|Trawlers Ltd|1200000000|exact|||Trawlers Ltd|SKY;GLZ|25% at $33 a share, reported as £1.2bn (Sky Sports) to £1.25bn (City AM); with the $300m club investment the total is often given as about £1.3bn to £1.5bn. Announced 24 Dec 2023, completed 20 Feb 2024
2023-12-24|day|equity_investment|Jim Ratcliffe||calculated|300000000|USD|Manchester United plc|SKY;IRT24|Commitment to invest $300m (about £236m to £237m) in club infrastructure, paid in tranches for new shares
2024|year|equity_investment|Jim Ratcliffe|158500000|exact|||Manchester United plc|FY24;GLZ|First $200m of the $300m commitment: new shares issued in FY2024
2024-12-18|day|equity_investment|Jim Ratcliffe|80000000|exact|100000000|USD|Manchester United plc|FY25;IRT24|Final $100m tranche (in FY2025); stake rose from 27.70% to 28.94%. Wikipedia summary gives £79.2m
'''
# Finances: fy|period_end|season|gross|gross_status|cash|net|net_status|fin_costs|source|note
FIN='''
FY2013|2013-06-30|2012-13|||94433000|||70807000|F17|Gross debt not in source
FY2014|2014-06-30|2013-14|341800000|observed|66365000|275400000|observed|27412000|FY15|
FY2015|2015-06-30|2014-15|411000000|observed|155752000|255200000|observed|35215000|FY15|June 2015 refinancing
FY2016|2016-06-30|2015-16|490092000|calculated|229194000|260900000|observed|20017000|FY16|Gross = non-current 484,528k + current 5,564k
FY2017|2017-06-30|2016-17|503354000|calculated|290267000|213100000|observed|24277000|FY18;F17|Gross = 497,630k + 5,724k (FY2018 comparatives)
FY2018|2018-06-30|2017-18|495768000|calculated|242022000|253700000|observed|18038000|FY18|Gross = 486,694k + 9,074k
FY2019|2019-06-30|2018-19|511200000|observed|307600000|203600000|observed|22500000|FY19;FY20|
FY2020|2020-06-30|2019-20|525600000|observed|51500000|474100000|observed|26000000|FY20|
FY2021|2021-06-30|2020-21|530200000|observed|110700000|419500000|observed|-12900000|FY21|Net finance income of £12.9m (negative cost)
FY2022|2022-06-30|2021-22|636100000|observed|121200000|514900000|observed|62200000|FY22|
FY2023|2023-06-30|2022-23|613300000|calculated|76000000|537300000|calculated|21400000|FY24|Gross = 507.3m + 106.0m
FY2024|2024-06-30|2023-24|546600000|calculated|73500000|473100000|calculated|61400000|FY24|Gross = 511.0m + 35.6m
FY2025|2025-06-30|2024-25|637000000|calculated|86100000|550900000|calculated|21200000|FY25|Gross = 471.9m + 165.1m
FY2026|2026-06-30|2025-26|689000000|calculated|67200000|621800000|calculated|69600000|FY26|Gross = 577.6m + 111.4m
'''
SRC.update({'OWNER':'Owner statement in the project thread, 5 Dec 2026','BB1':'https://britbrief.co.uk/sports/coaching/pochettino-to-bring-two-fitness-staff-to-man-utd.html','BB2':'https://britbrief.co.uk/sports/football/man-utd-appoint-sam-wilson-as-fitness-coach.html','NST2':'https://www.nst.com.my/amp/sports/football/2026/11/1577056/updated-man-utd-name-pochettino-new-manager','IRT':'https://www.irishtimes.com/sport/soccer/2026/01/13/michael-carrick-to-add-steve-holland-and-jonathan-woodgate-to-manchester-united-staff/','MUC26':'https://www.manutd.com/en/news/detail/background-on-man-utd-coaching-team-january-2026','YARD':'https://www.yardbarker.com/soccer/articles/manchester_united_officially_confirm_mauricio_pochettinos_coaching_staff/s1_17737_44581217','RMU':'https://readmanutd.com/2026/11/18/mauricio-pochettino-manchester-united-coaching-staff/','SI5':'https://www.si.com/soccer/five-staff-following-mauricio-pochettino-to-man-utd','WILCOX':'https://en.wikipedia.org/wiki/Jason_Wilcox','AJ':'https://www.aljazeera.com/sports/2026/12/1/manchester-uniteds-jason-wilcox-leaves-role-as-technical-director','IWF':'https://www.insideworldfootball.com/2026/12/02/ratcliffe-fires-wilcox-as-man-utd-desperately-clutch-at-straws-to-reverse-form/','SITC':'https://www.si.com/soccer/man-utd-new-transfer-chief-major-management-shakeup','ERITH':'https://readmanutd.com/2026/12/01/manchester-united-ineos-shake-up-sam-erith-leaves/','IRT24':'https://www.irishtimes.com/sport/soccer/2024/12/19/jim-ratcliffe-increases-manchester-united-stake-to-almost-29/','SKY':'https://www.skysports.com/amp/football/news/11667/13037388/manchester-united-takeover-sir-jim-ratcliffe-completes-deal-to-purchase-25-per-cent-of-club','BR':'https://bleacherreport.com/articles/1697966-the-importance-of-manchester-united-coaches-from-murphy-to-phelan','RFFH':'https://redflagflyinghigh.com/2011/02/blogs/sir-alex%E2%80%99s-fergusons-assistants-where-are-they-now/','KNOX':'https://en.wikipedia.org/wiki/Archie_Knox','PHELAN':'https://en.wikipedia.org/wiki/Mike_Phelan','MCC':'https://wikiwand.com/en/Steve_McClaren','MEUL':'https://www.manutd.com/en/news/detail/utd-unscripted-rene-meulensteen-on-coaching-under-sir-alex-ferguson','NST':'https://www.nst.com.my/amp/sports/football/2026/11/1576346/list-manchester-united-managers-ferguson-retired','PRINT':PRINT,'CITYAM':CITYAM,'F17':F17,'FY15':FY15,'FY16':FY16,'FY18':FY18,'FY19':FY19,'FY20':FY20,'FY21':FY21,'FY22':FY22,'FY24':FY24,'FY25':FY25,'FY26':FY26})

# Holding-company group accounts filed at Companies House (OCR of scanned filings; figures in £'000 x 1000).
CH = 'https://find-and-update.company-information.service.gov.uk/company/'
SRC.update({
 'RF06': CH + '05370076/filing-history/MTc5NjczNTQwYWRpcXprY3g/document?format=pdf&download=0',
 'RF08': CH + '05370076/filing-history/MjAyOTkwNzE2MmFkaXF6a2N4/document?format=pdf&download=0',
 'RF09': CH + '05370076/filing-history/MzAwNzE2OTQyOWFkaXF6a2N4/document?format=pdf&download=0',
 'RF11': CH + '05370076/filing-history/MzA0OTQwNDg5MWFkaXF6a2N4/document?format=pdf&download=0',
 'RF12': CH + '05370076/filing-history/MzA3NDk2NDYyOGFkaXF6a2N4/document?format=pdf&download=0',
 'JV07': CH + '05321166/filing-history/MjAwNDMyNTA5NmFkaXF6a2N4/document?format=pdf&download=0',
 'JV08': CH + '05321166/filing-history/MjAyOTkwNzE3MWFkaXF6a2N4/document?format=pdf&download=0',
 'JV09': CH + '05321166/filing-history/MzAwNzE2OTUxM2FkaXF6a2N4/document?format=pdf&download=0',
 'JV06': CH + '05321166/filing-history/MTc5NjY5NTY2YWRpcXprY3g/document?format=pdf&download=0',
 'JV11': CH + '05321166/filing-history/MzA0OTQxNjQyM2FkaXF6a2N4/document?format=pdf&download=0',
})
# entity|fy|period_end|season|gross|gross_status|cash|net|net_status|fin_costs|source|note
FIN_CH = '''
Red Football Limited (group; Companies House 05370076)|FY2006|2006-06-30|2005-06|271000000|calculated|6029000|264971000|observed|40259000|RF06|14-month period from incorporation; first year after the takeover. Gross = 9,190k + 261,810k. UK GAAP
Red Football Limited (group; Companies House 05370076)|FY2007|2007-06-30|2006-07|514545000|calculated|62129000|452416000|observed|42977000|RF08|From FY2008 comparatives (FY2007 filing OCR unreadable). UK GAAP
Red Football Limited (group; Companies House 05370076)|FY2008|2008-06-30|2007-08|523695000|calculated|49745000|473950000|observed|45496000|RF08;RF09|UK GAAP
Red Football Limited (group; Companies House 05370076)|FY2009|2009-06-30|2008-09|514492000|calculated|150530000|363962000|observed|41889000|RF09;RF11|UK GAAP
Red Football Limited (group; Companies House 05370076)|FY2010|2010-06-30|2009-10|540741000|calculated|163833000|376908000|observed|78100000|RF11|IFRS restated in FY2011 accounts (UK GAAP FY2010 accounts gave net debt £357.8m); finance costs include bond refinancing costs. FY2012 accounts restate 1 July 2010 net debt as £609.5m (conflict)
Red Football Limited (group; Companies House 05370076)|FY2011|2011-06-30|2010-11|458903000|calculated|150645000|308258000|observed|34700000|RF11;RF12|IFRS
Red Football Limited (group; Companies House 05370076)|FY2012|2012-06-30|2011-12|436875000|calculated|70603000|366272000|observed|49500000|RF12|IFRS; year ends before the Aug 2012 NYSE IPO
Red Football Joint Venture Limited (group incl. PIK loans; Companies House 05321166)|FY2006|2006-06-30|2005-06|603895000|calculated|6029000|597866000|observed|112987000|JV06;JV07|Includes PIK loans and redeemable preferred securities. Gross = 9,190k + 594,705k
Red Football Joint Venture Limited (group incl. PIK loans; Companies House 05321166)|FY2007|2007-06-30|2006-07|666731000|calculated|62129000|604602000|observed|81181000|JV07;JV08|Includes PIK loans. UK GAAP
Red Football Joint Venture Limited (group incl. PIK loans; Companies House 05321166)|FY2008|2008-06-30|2007-08|699174000|calculated|49745000|649429000|observed|68839000|JV08;JV09|Includes PIK loans. UK GAAP
Red Football Joint Venture Limited (group incl. PIK loans; Companies House 05321166)|FY2009|2009-06-30|2008-09|716586000|calculated|150530000|566056000|observed|68504000|JV09;JV11|Includes PIK loans. UK GAAP
Red Football Joint Venture Limited (group incl. PIK loans; Companies House 05321166)|FY2010|2010-06-30|2009-10|773335000|calculated|163833000|609502000|observed|108600000|JV11|Includes PIK loans; IFRS restated (UK GAAP FY2010 accounts gave £590.4m)
Red Football Joint Venture Limited (group incl. PIK loans; Companies House 05321166)|FY2011|2011-06-30|2010-11|458903000|calculated|150645000|308258000|observed|51300000|JV11|PIK loans repaid Nov 2010. IFRS
'''
