# How fairly do votes become seats in India?

Constituency-level results of the 16 Lok Sabha general elections from 1962 to 2024, and the arithmetic of first-past-the-post: what a party's share of the votes turns into as a share of the seats. Five questions:
- how far the largest party's share of seats is above its share of votes (the seat bonus), and how far seats are from votes overall (the Gallagher index);
- how many parties the voters effectively choose between, against how many the House gets (the effective number of parties, for votes and for seats);
- how large winning margins are, how many races are close (under 5 and under 1 point), and how many winners have less than half of the votes;
- how much of that is vote splitting, and what independents, NOTA and turnout add;
- who stands and who wins: women candidates and winners.

The questions follow GeeksforGeeks' "Indian Election Data Analysis" (constituency results, parties, turnout, winners), with the indices that political scientists use for a plurality system. The page with the results and the charts is the build log:

Build log: https://mrrishit909.github.io/projects/india-elections/

## Data

- **1962 to 2019:** the Trivedi Centre for Political Data (TCPD, Ashoka University), Lok Dhaba, file `All_States_GE` (one row per candidate per constituency, general elections and by-elections, data as on June 2023), from TCPD's public archive https://github.com/tcpd/tcpd-ld-data-archive, no login. Terms (Lok Dhaba's Terms and Conditions, in TCPD's `lokdhaba` source tree): free to download, display or include in other products for non-commercial purposes, with the TCPD citation, no implied endorsement and no warranty. The repository carries no separate licence file, so this project commits only its own aggregates and never the rows. Cite: Trivedi Centre for Political Data, Ashoka University, "Lok Dhaba: TCPD Indian Elections Data, Lok Sabha (GE)".
- **2024:** the Election Commission of India (ECI) statistical report "33 - Constituency Wise Detailed Result" (542 constituencies; Surat, where the winner was elected unopposed, is not in it). ECI's website answers scripted requests with HTTP 406 (a firewall), so the file was not fetched from ECI and nothing was bypassed; it is a third-party copy on GitHub (https://github.com/in-rolls/wasted_votes, no licence file) that cannot be compared byte for byte with ECI's file but passes the internal tests below and reproduces ECI's party seat totals (BJP 239 of 542, INC 99, SP 37, AITC 29). The report's own disclaimer: "prepared only for academic and research purposes". Aggregates only.
- The two files are 4.4 MB, fetched by `download.py` (checksums in `results/pull.json`), not committed.

```
./venv/bin/pip install pandas numpy matplotlib certifi      # in a venv (check.py needs none of them)
./venv/bin/python download.py    # data/*
./venv/bin/python analyze.py     # results/*   (a few seconds)
./venv/bin/python check.py       # a few seconds
./venv/bin/python charts.py
```

## Steps

1. **Download** the TCPD file and the ECI 2024 report, with their checksums.
2. **Audit.** TCPD rows with `Poll_No` above 0 are by-elections and are dropped (2,818 rows; 68 of them show a turnout above 100%, up to 15,301%). The delayed first polls of Assam and Punjab in 1985 and of Punjab in 1992 (261 rows) belong to the 1984 and 1991 Houses and are kept in them. 13 seats were won unopposed (no votes recorded). For TCPD's own derived columns: valid votes, vote share and turnout agree with a recount in every row, the winner's margin in all 7,995 contested seats, and its effective number of candidates differs by more than 0.1 in 549 of 7,995 seats. In the ECI file, general plus postal votes equal the total in every row, and its "Valid Votes" column is the candidates' votes without NOTA (TCPD's includes NOTA), so every total is rebuilt from candidate rows; NOTA was second in one seat (Indore).
3. **Seat arithmetic.** For each election: party vote and seat shares, the Gallagher index (the square root of half the sum of squared gaps between vote and seat shares, in points), the effective number of parties for votes and for seats (one over the sum of squared shares), the seat bonus of the party with the most seats.
4. **Seat by seat.** The winner's margin over the best non-NOTA runner-up as a share of the seat's valid votes, winners under 50%, seats where the winner has fewer votes than the second and third together, the effective number of candidates, women, independents, turnout, NOTA.
5. **Check.** `check.py` recomputes everything in plain Python (csv, gzip, math and loops: no pandas, numpy or scipy): 3,340 numbers, every audit count included, to a relative tolerance of 1e-9.
6. **Charts.**

Rules that matter, all in `analyze.py`'s docstring: a seat is contested when it has votes, and unopposed seats are left out of every index in every year; NOTA is not a party and is left out of party shares, effective numbers, Gallagher and candidate counts, while a winner's share and margin use valid votes including NOTA (the ECI convention); parties are the labels as recorded, with INC(I) counted as INC (the Congress of Indira Gandhi in 1980) and all independents one unit (splitting them lowers the Gallagher index by at most 1.2 points); no coalition is applied.

## Results

- **The largest party gets a bonus.** In 14 of 16 elections the party with the most seats had a seat share more than half a point above its vote share, by 13.8 points on average. Largest: 1984, Congress 48.1% of the votes and 76.5% of the seats (414 of 541), +28.4; 1962 +28.2; 2014, the BJP 31.3% and 51.9% (+20.6); 2019 37.7% and 55.8% (+18.1). In 2024 the BJP had 36.9% and 44.1% of the 542 contested seats (+7.2). The exceptions: 1989 (Congress 39.5% and 37.3%, -2.2) and 2004 (+0.2).
- **Seats are far from votes, and the distance moves.** The Gallagher index runs from 5.4 (2004) to 22.0 (1984); its mean is 17.3 for 1962 to 1984, 7.7 for 1989 to 2009 and 13.2 for 2014 to 2024 (periods chosen by eye). It was 17.6 in 2014, 15.1 in 2019 and 6.7 in 2024.
- **More votes did not always mean more seats.** In 1996, 1998 and 1999 Congress had the most votes (28.8%, 25.8%, 28.3%) but the BJP the most seats (161 against 140, 182 against 141, 182 against 114), counting party labels, not alliances.
- **Voters see more parties than the House gets.** The effective number of parties for votes goes from 3.4 (1977) to 7.6 (2009); for seats from 1.7 (1984) to 6.5 (2004). In 2014 the votes were split among 6.8 effective parties and the seats among 3.5; in 2024 5.2 and 4.2. A seat has 2.1 to 3.1 effective candidates on average.
- **Half of all winners have under half of the votes.** Across the 8,537 contested seats of the 16 elections, 52.0% were won with less than 50% of the valid votes: from 12.2% in 1977 to 77.9% in 2009; 37.2% in 2019 and 52.8% in 2024 (286 seats; 263 if NOTA is left out of the denominator). In 9% to 60% of seats the winner had fewer votes than the second and third together (33.6% in 2024): arithmetic, not a claim that those votes would have gone one way.
- **Close races.** The median winning margin is 7.0 points of the valid votes (2009) to 24.7 (1977); 22.8% of seats are won by under 5 points (9.1% in 1977 to 36.5% in 2009; 24.2%, 131 seats, in 2024) and 4.5% by under 1 point (388 seats in all; 21 in 2024).
- **Independents: many candidates, few seats.** They are 24% to 76% of candidates (10,636 of 13,952 in 1996, when a seat had 25.7 candidates on average and Nalgonda had 480; 8.7 in 1998; 15.4 in 2024) but at most 13.8% of the votes and 1 to 35 seats; from 1980 to 2019 98.4% or more of them lost their deposit.
- **Turnout and NOTA.** Valid votes were 53.5% of electors in 1971 and 67.3% in 2019 (66.0% in 2024), up from 58.2% in 2009. NOTA took 1.1%, 1.1% and 1.0% of the valid votes in 2014, 2019 and 2024.
- **Women.** 3.7% of candidates in 1962 and 9.6% in 2024 (800 women); 7.3% of winners in 1962, 14.4% in 2019 (78 women) and 13.7% in 2024 (74). A woman candidate was more likely to win than a man in all 16 elections (9.2% against 6.2% in 2024), a comparison that is not adjusted for party or for independents.

## Not done, and caveats

- 1951-52 and 1957 are not used: those Houses had two-member constituencies, which breaks the one-voter, one-seat arithmetic, so the series starts in 1962.
- Constituencies are not comparable over time: TCPD codes four sets of boundaries (1962; 1967 and 1971; 1977 to 2004; 2009 to 2019), the number of seats ranges from 494 to 543, and the 2024 file carries no boundary code (Jammu and Kashmir's boundaries were redrawn in 2022, which this data does not show). So there is no seat-level swing or panel, only national and per-election figures; the dotted lines in the charts mark a change of boundaries.
- Party labels are not parties: the Janata alliance of 1977 is recorded as BLD, Congress splits stay separate (INC(U), INC(O)), BJS is not merged into the BJP, and nothing is aggregated into UPA or NDA, so seat bonuses are for single labels, not alliances. Label coding differs between the TCPD and ECI files, which does not matter inside an election.
- The 13 unopposed seats are left out of every index (and Surat 2024 is not in the ECI file): "BJP 239 of 542 seats" in 2024 is 240 of 543 in ECI's official count.
- Turnout is valid votes over electors; ECI's published turnout counts all votes polled and is a little higher. TCPD's data is as on June 2023, and the 2024 file is a third-party copy, tested but not compared with ECI's own.
- 1 seat of 2014-2019 has no NOTA row in TCPD; NOTA does not appear before 2014.
- Association, not cause: nothing here says what another voting system would have produced (no simulation of proportional representation or a runoff), and the vote-splitting count is arithmetic only.
- No candidate names, criminal records or other personal fields are used or committed; only aggregates are in `results/`.
