"""Steps 2-4: audit the two files, then compute first-past-the-post arithmetic for every Lok Sabha general election from 1962 to 2024.

    ~/tools/venv/bin/python analyze.py   -> results/elections.csv  party_national.csv  margin_bins.csv  data_quality.csv

Rules (check.py re-implements every one of them in plain Python and compares):
* 1962-2019 from TCPD, rows with Poll_No == 0 only (general elections; Poll_No > 0 rows are by-elections and are dropped). Delayed first polls of a House (Assam and Punjab
  in 1985, Punjab in 1992) carry Poll_No 0 and are folded into that House's election (1984, 1991). 2024 from the ECI report (542 seats; Surat, unopposed, is not in it).
  1951-52 and 1957 are not used: those Houses had two-member seats, which breaks the one-voter-one-seat arithmetic.
* A seat is "contested" when it has votes. Unopposed seats (no votes recorded) are counted and reported but left out of EVERY index, seat shares included, in every year.
* Votes of a candidate = TCPD "Votes" / ECI "Total" (general + postal). Seat valid votes = sum over all rows of the seat, NOTA included (TCPD's Valid_Votes equals it exactly).
* NOTA ("none of the above", 2014 on) is not a party or a candidate: left out of party vote shares, effective numbers, Gallagher, candidate and women counts. Its share of
  valid votes is reported. A winner's share and margin use valid votes including NOTA (the ECI convention); the runner-up is the best non-NOTA loser (in Indore 2024 NOTA was 2nd).
* Party = the label as recorded, with one alias: INC(I) -> INC (the Congress of Indira Gandhi, recorded as INC(I) in 1980; INC(U), INC(O) etc. stay separate). All independents
  are one unit "IND" (the _split columns treat each independent as a unit of its own). Coalitions (UPA, NDA, the 1977 Janata alliance, which TCPD records under BLD) are NOT applied.
* Party vote share = party votes / votes of all candidates (NOTA excluded); party seat share = seats / contested seats. Gallagher index = sqrt(1/2 * sum (v - s)^2) in
  percentage points over all parties. Effective number of parties (Laakso-Taagepera) = 1 / sum of squared shares, for votes and for seats. Seat bonus = seat share minus
  vote share of the party with the most seats (ties: more votes). Seat ENP = the same formula on each seat's non-NOTA candidates, averaged over seats.
* Margin % = (winner - runner-up) / valid votes of the seat * 100. Close = margin < 5 / < 1 points. Winner under 50% = winner's votes / valid votes < 0.5. "Split" = the winner
  has fewer votes than the 2nd and 3rd placed combined (arithmetic only: votes do not transfer one for one between candidates).
* Turnout = valid votes / electors, summed over contested seats (TCPD's own Turnout_Percentage is only used in the audit).
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
D, R = HERE / "data", HERE / "results"
BINS = [(0, 1, "0-1"), (1, 5, "1-5"), (5, 10, "5-10"), (10, 20, "10-20"), (20, 40, "20-40"), (40, 101, "40+")]
ALIAS = {"INC(I)": "INC"}


def load_tcpd():
    raw = pd.read_csv(D / "All_States_GE.csv.gz", low_memory=False)
    quality = {"tcpd_rows": len(raw), "tcpd_bypoll_rows_dropped": int((raw.Poll_No > 0).sum())}
    by = raw[raw.Poll_No > 0]
    quality["tcpd_bypoll_rows_turnout_over_100"] = int((by.Turnout_Percentage > 100).sum())
    quality["tcpd_bypoll_max_turnout_pct"] = float(by.Turnout_Percentage.max())
    g = raw[raw.Poll_No == 0].copy()
    quality["tcpd_delayed_poll_rows_folded_in"] = int(g.month.isna().sum())
    main_year = g[g.month.notna()].groupby("Assembly_No").Year.first()
    sex = g.Sex.str.upper().str[0].where(g.Sex.notna(), "")
    sex = sex.where(sex != "N", "")
    c = pd.DataFrame({"election": g.Assembly_No, "year": g.Assembly_No.map(main_year), "seat": g.State_Name + "|" + g.Constituency_No.astype(str),
                      "seat_name": g.Constituency_Name, "party": g.Party.replace(ALIAS), "is_nota": g.Party == "NOTA", "sex": sex,
                      "votes": g.Votes.astype(float), "electors": g.Electors, "deposit_lost": g.Deposit_Lost, "delim": g.DelimID})
    quality["tcpd_nota_rows"] = int(c.is_nota.sum())
    quality["tcpd_sex_missing_non_nota"] = int(((c.sex == "") & ~c.is_nota).sum())
    # TCPD's own derived columns against a recount
    g = g.assign(valid_own=g.groupby(["Assembly_No", "State_Name", "Constituency_No"]).Votes.transform("sum"))
    quality["tcpd_valid_votes_disagree"] = int((g.valid_own != g.Valid_Votes).sum())
    live = g[g.Valid_Votes > 0]
    quality["tcpd_vote_share_disagree_over_0_011"] = int(((live.Votes / live.Valid_Votes * 100 - live.Vote_Share_Percentage).abs() > 0.011).sum())
    quality["tcpd_turnout_disagree_over_0_011"] = int(((live.Valid_Votes / live.Electors * 100 - live.Turnout_Percentage).abs() > 0.011).sum())
    quality["tcpd_nota_best_rank"] = int(g[g.Party == "NOTA"].Position.min())
    lv = g[g.Valid_Votes > 0].assign(key=lambda t: t.Assembly_No.astype(str) + "|" + t.State_Name + "|" + t.Constituency_No.astype(str))
    own_margin = lv[lv.Party != "NOTA"].groupby("key").Votes.apply(lambda s: s.nlargest(2).iloc[0] - s.nlargest(2).iloc[1])
    quality["tcpd_winner_margin_disagree"] = int((own_margin != lv[lv.Position == 1].set_index("key").Margin.reindex(own_margin.index)).sum()); quality["tcpd_winner_margin_seats"] = len(own_margin)
    late = g[g.Assembly_No >= 16]; quality["tcpd_seats_2014_2019_without_a_nota_row"] = int(late.assign(k=late.Assembly_No.astype(str) + late.State_Name + late.Constituency_No.astype(str)).groupby("k").Party.apply(lambda p: "NOTA" not in set(p)).sum())
    seat_enop = live.assign(sh=live.Votes / live.Valid_Votes, key=live.Assembly_No.astype(str) + live.State_Name + live.Constituency_No.astype(str))
    own = seat_enop.groupby("key").sh.apply(lambda s: 1 / (s ** 2).sum()); theirs = seat_enop.groupby("key").ENOP.first()
    quality["tcpd_enop_seats_off_by_over_0_1"] = int(((own - theirs).abs() > 0.1).sum()); quality["tcpd_enop_seats"] = len(own)
    return c, quality, g


def load_eci():
    raw = pd.read_csv(D / "2024_detailed.csv", encoding="utf-8-sig", header=0)
    cols = list(raw.columns)                                    # one header field has an embedded newline: address columns by position
    r = raw.iloc[:, [0, 1, 3, 6, 9, 10, 11, 12, 16]].copy(); r.columns = ["state", "pc", "gender", "party", "valid_col", "general", "postal", "total", "electors"]
    quality = {"eci_2024_rows_in_file": len(raw)}
    r = r[r.pc.notna()].copy()
    quality["eci_2024_candidate_rows_incl_nota"] = len(r)
    quality["eci_2024_general_plus_postal_ne_total"] = int(((r.general + r.postal) != r.total).sum())
    seat = r.state + "|" + r.pc
    r = r.assign(seat=seat, is_nota=r.party == "NOTA")
    s = r.groupby("seat").agg(sum_total=("total", "sum"), valid=("valid_col", "first")); s["nota"] = r[r.is_nota].groupby("seat").total.sum()
    quality["eci_2024_seats"] = len(s)
    quality["eci_2024_valid_col_ne_sum_of_all_totals_seats"] = int((s.sum_total != s.valid).sum())
    quality["eci_2024_valid_col_eq_candidate_totals_without_nota_seats"] = int((s.sum_total - s.nota == s.valid).sum())
    nota2 = [k for k, g in r.groupby("seat") if g.sort_values("total", ascending=False).is_nota.tolist().index(True) == 1]
    quality["eci_2024_nota_second_place_seats"] = len(nota2); quality["eci_2024_nota_second_place_seat_name"] = nota2[0]
    quality["eci_2024_pc_names_unique"] = int(r.pc.nunique())
    sx = r.gender.map({"MALE": "M", "FEMALE": "F", "THIRD": "O"}).fillna("")
    c = pd.DataFrame({"election": 18, "year": 2024, "seat": seat, "seat_name": r.pc, "party": r.party, "is_nota": r.party == "NOTA", "sex": sx, "votes": r.total.astype(float),
                      "electors": r.electors, "deposit_lost": np.nan, "delim": np.nan})
    return c, quality


def party_table(c, seats_won):
    """Per party: votes, candidates, seats; independents as one unit."""
    cand = c[~c.is_nota]
    t = cand.groupby("party").agg(votes=("votes", "sum"), candidates=("votes", "size"))
    t["seats"] = seats_won.reindex(t.index).fillna(0).astype(int)
    return t


def election_row(e, c):
    n_seats_all = c.seat.nunique()
    contested = c[c.groupby("seat").votes.transform("sum") > 0]
    opp = n_seats_all - contested.seat.nunique()
    cand = contested[~contested.is_nota].copy()
    # seat level: sort by votes (then party, for a stable order)
    vs_of = contested.groupby("seat").votes.sum(); nota_of = contested[contested.is_nota].groupby("seat").votes.sum()
    ws, win_idx = [], []
    for seat, g in cand.groupby("seat", sort=True):
        g = g.sort_values(["votes", "party"], ascending=[False, True])
        v = g.votes.tolist(); vs = float(vs_of[seat]); nota = float(nota_of.get(seat, 0.0))
        assert len(v) >= 2 and v[0] > v[1], (e, seat)           # contested seats have two or more candidates and no tie for the win
        third = v[2] if len(v) > 2 else 0.0
        sh = [x / (vs - nota) for x in v]
        win_idx.append(g.index[0])
        ws.append({"seat": seat, "party": g.party.iloc[0], "sex": g.sex.iloc[0], "w": v[0], "r": v[1], "third": third, "vs": vs, "nota": nota,
                   "mshare": (v[0] - v[1]) / vs * 100, "wshare": v[0] / vs, "wshare_ex": v[0] / (vs - nota), "enp": 1 / sum(x * x for x in sh), "ncand": len(v)})
    W = pd.DataFrame(ws)
    seats = len(W)
    won = W.party.value_counts()
    pt = party_table(contested, won)
    tv = pt.votes.sum()
    pt["vote_share"] = pt.votes / tv * 100; pt["seat_share"] = pt.seats / seats * 100
    gall = math.sqrt(0.5 * ((pt.vote_share - pt.seat_share) ** 2).sum())
    enp_v = 1 / ((pt.vote_share / 100) ** 2).sum(); enp_s = 1 / ((pt.seat_share / 100) ** 2).sum()
    # independents as units of their own (each candidate: own vote share, a seat share of 1/seats if elected)
    ind = cand[cand.party == "IND"]; indw = W[W.party == "IND"]
    ind_v = ind.votes / tv * 100; ind_s = ind.index.isin(win_idx) * (100 / seats)
    others = pt.drop("IND", errors="ignore")
    gall_split = math.sqrt(0.5 * (((others.vote_share - others.seat_share) ** 2).sum() + ((ind_v - ind_s) ** 2).sum()))
    enp_v_split = 1 / (((others.vote_share / 100) ** 2).sum() + ((ind_v / 100) ** 2).sum())
    large = pt.assign(name=pt.index).sort_values(["seats", "votes", "name"], ascending=[False, False, True]).iloc[0]
    topv = pt.assign(name=pt.index).sort_values(["votes", "name"], ascending=[False, True]).iloc[0]
    electors = contested.groupby("seat").electors.first().sum()
    valid = W.vs.sum(); nota_v = W.nota.sum()
    woman_c = int((cand.sex == "F").sum()); known_c = int((cand.sex != "").sum())
    mb = pd.cut(W.mshare, [b[0] for b in BINS] + [101], right=False, labels=[b[2] for b in BINS]).value_counts()
    maxc = W.sort_values(["ncand", "seat"], ascending=[False, True]).iloc[0]
    name_of = contested.drop_duplicates("seat").set_index("seat").seat_name
    delim = contested.delim.dropna()
    dl = int(delim.mode().iloc[0]) if len(delim) else ""
    dep = ind.deposit_lost.dropna()
    return {
        "election": e, "year": int(c.year.iloc[0]), "delim_id": dl, "seats_total": n_seats_all, "unopposed": opp, "seats": seats, "candidates": len(cand), "cands_per_seat": len(cand) / seats,
        "max_cands_in_a_seat": int(maxc.ncand), "max_cands_seat": name_of[maxc.seat].strip().title(), "electors": int(electors), "valid_votes": int(valid), "turnout_pct": valid / electors * 100,
        "nota_votes": int(nota_v), "nota_pct": nota_v / valid * 100 if nota_v else 0.0,
        "largest_party": large["name"], "largest_seats": int(large.seats), "largest_seat_share": large.seat_share, "largest_vote_share": large.vote_share, "seat_bonus_pp": large.seat_share - large.vote_share,
        "top_vote_party": topv["name"], "top_vote_share": topv.vote_share, "top_vote_party_seats": int(topv.seats),
        "gallagher": gall, "gallagher_split": gall_split, "enp_votes": enp_v, "enp_seats": enp_s, "enp_votes_split": enp_v_split, "mean_seat_enp": W.enp.mean(),
        "winner_share_median": W.wshare.median() * 100, "winner_share_mean": W.wshare.mean() * 100, "winners_under50_n": int((W.wshare < 0.5).sum()), "winners_under50_pct": (W.wshare < 0.5).mean() * 100,
        "winners_under50_ex_nota_n": int((W.wshare_ex < 0.5).sum()),
        "margin_median_pct": W.mshare.median(), "close5_n": int((W.mshare < 5).sum()), "close5_pct": (W.mshare < 5).mean() * 100, "close1_n": int((W.mshare < 1).sum()), "close1_pct": (W.mshare < 1).mean() * 100,
        "split_n": int((W.w < W.r + W.third).sum()), "split_pct": (W.w < W.r + W.third).mean() * 100,
        "women_cands": woman_c, "women_cand_share": woman_c / known_c * 100, "women_winners": int((W.sex == "F").sum()), "women_winner_share": (W.sex == "F").mean() * 100,
        "ind_cands": len(ind), "ind_cand_share": len(ind) / len(cand) * 100, "ind_vote_share": pt.vote_share.get("IND", 0.0), "ind_seats": int(len(indw)),
        "ind_deposit_lost_pct": (dep == "yes").mean() * 100 if len(dep) else "",
    }, pt, mb


def main():
    tc, q1, _ = load_tcpd()
    ec, q2 = load_eci()
    quality = {**q1, **q2}
    rows, parts, bins = [], [], []
    for e, c in pd.concat([tc, ec]).groupby("election", sort=True):
        r, pt, mb = election_row(e, c.reset_index(drop=True))
        rows.append(r)
        keep = pt[(pt.seats > 0) | (pt.vote_share >= 1)].reset_index()
        keep.insert(0, "year", r["year"]); keep.insert(0, "election", e); parts.append(keep)
        bins.append({"election": e, "year": r["year"], **{k: int(v) for k, v in mb.items()}})
    E = pd.DataFrame(rows)
    P = pd.concat(parts).sort_values(["election", "seats", "votes", "party"], ascending=[True, False, False, True])
    quality["unopposed_seats_all_elections"] = int(E.unopposed.sum()); quality["elections"] = len(E)
    e24 = E[E.year == 2024].iloc[0]
    pt24 = P[P.election == 18].set_index("party").seats
    assert pt24["BJP"] == 239 and pt24["INC"] == 99 and pt24["SP"] == 37 and pt24["AITC"] == 29, "2024 seats do not match the ECI's reported party totals (BJP 240 with Surat, INC 99, SP 37, AITC 29)"
    quality["eci_2024_bjp_seats_in_542"] = int(pt24["BJP"]); quality["eci_2024_inc_seats"] = int(pt24["INC"]);     E.to_csv(R / "elections.csv", index=False)
    P.to_csv(R / "party_national.csv", index=False)
    pd.DataFrame(bins)[["election", "year"] + [b[2] for b in BINS]].to_csv(R / "margin_bins.csv", index=False)
    pd.DataFrame([{"item": k, "value": v} for k, v in quality.items()]).to_csv(R / "data_quality.csv", index=False)
    print(E[["election", "year", "seats", "unopposed", "largest_party", "largest_vote_share", "largest_seat_share", "seat_bonus_pp", "gallagher", "gallagher_split", "enp_votes", "enp_seats", "turnout_pct"]].round(2).to_string())
    print(json.dumps(quality, indent=1))


if __name__ == "__main__":
    main()
