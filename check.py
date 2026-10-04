"""Step 5: the project's check. Recompute every number in results/ with different code, in plain Python straight from the downloaded files (csv, gzip, math and loops:
no pandas, numpy or scipy), and compare:

    ~/tools/venv/bin/python check.py

elections.csv (every column of every election: seats, unopposed seats, candidates, turnout, NOTA, largest party and its seat bonus, Gallagher index with independents lumped and
split, effective numbers of parties for votes and seats, winners under 50%, margin quantiles and close races, vote-splitting seats, women, independents), party_national.csv (every
party row), margin_bins.csv and data_quality.csv (every audit count, including the TCPD columns recounted and the ECI 2024 consistency tests). Floats at a relative tolerance of
1e-9, counts exact. Same rules as analyze.py (see its docstring), written again from scratch: seats are lists of tuples, sorting by plain key functions, no data frames.
"""
import csv
import gzip
import math
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
D, R = HERE / "data", HERE / "results"
n_ok = 0
BIN_EDGES = [(0, 1, "0-1"), (1, 5, "1-5"), (5, 10, "5-10"), (10, 20, "10-20"), (20, 40, "20-40"), (40, 101, "40+")]


def same(label, got, want, rel=1e-9):
    global n_ok
    n_ok += 1
    if isinstance(want, str) and want != "" and not _is_num(want):
        assert got == want, f"{label}: recount {got!r} != results {want!r}"
    elif want == "":
        assert got in ("", None), f"{label}: recount {got!r} but results are blank"
    else:
        want = float(want); assert got not in ("", None), f"{label}: blank recount, results {want}"
        assert abs(float(got) - want) <= rel * abs(want) + 1e-12, f"{label}: recount {got} != results {want}"


def _is_num(s):
    try:
        float(s); return True
    except ValueError:
        return False


def table(name):
    return list(csv.DictReader(open(R / f"{name}.csv", encoding="utf-8")))


def median(v):
    v = sorted(v); n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def sex_code(s):
    c = (s or "").upper()[:1]
    return "" if c == "N" else c


# ---- the two files, as lists of candidate tuples per election and seat ------------------------------------------------------------------------------------------------
def read_tcpd():
    q = Counter(); maxto = 0.0
    rows = list(csv.DictReader(gzip.open(D / "All_States_GE.csv.gz", "rt", encoding="utf-8")))
    q["tcpd_rows"] = len(rows)
    elect = defaultdict(lambda: defaultdict(list)); year_of = {}
    poll0 = []
    for r in rows:
        if float(r["Poll_No"]) > 0:
            q["tcpd_bypoll_rows_dropped"] += 1
            if r["Turnout_Percentage"] != "":
                t = float(r["Turnout_Percentage"]); maxto = max(maxto, t); q["tcpd_bypoll_rows_turnout_over_100"] += t > 100
        else:
            poll0.append(r)
    q["tcpd_bypoll_max_turnout_pct"] = maxto
    seat_sum = defaultdict(float); enop_rows = defaultdict(list); nota_seats = defaultdict(set); all_seats = defaultdict(set); best_nota = 99
    for r in poll0:
        a = int(r["Assembly_No"]); seat = r["State_Name"] + "|" + str(int(float(r["Constituency_No"]))); party = r["Party"]
        if r["month"] == "":
            q["tcpd_delayed_poll_rows_folded_in"] += 1
        elif a not in year_of:
            year_of[a] = int(float(r["Year"]))
        if party == "INC(I)":
            party = "INC"
        nota = r["Party"] == "NOTA"; sx = sex_code(r["Sex"])
        elect[a][seat].append({"party": party, "nota": nota, "sex": sx, "votes": float(r["Votes"]), "el": r["Electors"], "dep": r["Deposit_Lost"], "delim": r["DelimID"], "name": r["Constituency_Name"]})
        q["tcpd_nota_rows"] += nota; q["tcpd_sex_missing_non_nota"] += (sx == "" and not nota)
        key = (a, seat); seat_sum[key] += float(r["Votes"]); all_seats[a].add(seat)
        if nota:
            nota_seats[a].add(seat); best_nota = min(best_nota, float(r["Position"]))
        enop_rows[key].append(r)
    q["tcpd_nota_best_rank"] = best_nota
    for r in poll0:
        key = (int(r["Assembly_No"]), r["State_Name"] + "|" + str(int(float(r["Constituency_No"]))))
        if seat_sum[key] != float(r["Valid_Votes"]):
            q["tcpd_valid_votes_disagree"] += 1
        vv = float(r["Valid_Votes"])
        if vv > 0:
            if r["Vote_Share_Percentage"] != "" and abs(float(r["Votes"]) / vv * 100 - float(r["Vote_Share_Percentage"])) > 0.011:
                q["tcpd_vote_share_disagree_over_0_011"] += 1
            if r["Turnout_Percentage"] != "" and abs(vv / float(r["Electors"]) * 100 - float(r["Turnout_Percentage"])) > 0.011:
                q["tcpd_turnout_disagree_over_0_011"] += 1
    q["tcpd_seats_2014_2019_without_a_nota_row"] = sum(len(all_seats[a] - nota_seats[a]) for a in all_seats if a >= 16)
    for key, rs in enop_rows.items():
        vv = float(rs[0]["Valid_Votes"])
        if vv > 0:
            q["tcpd_enop_seats"] += 1; q["tcpd_winner_margin_seats"] += 1
            top = sorted((float(r["Votes"]) for r in rs if r["Party"] != "NOTA"), reverse=True)
            q["tcpd_winner_margin_disagree"] += top[0] - top[1] != float([r["Margin"] for r in rs if float(r["Position"]) == 1][0])
            their = [r["ENOP"] for r in rs if r["ENOP"] != ""]
            if their and abs(1 / sum((float(r["Votes"]) / vv) ** 2 for r in rs) - float(their[0])) > 0.1:
                q["tcpd_enop_seats_off_by_over_0_1"] += 1
    for k in ("tcpd_bypoll_rows_dropped", "tcpd_bypoll_rows_turnout_over_100", "tcpd_delayed_poll_rows_folded_in", "tcpd_nota_rows", "tcpd_sex_missing_non_nota", "tcpd_valid_votes_disagree",
              "tcpd_vote_share_disagree_over_0_011", "tcpd_turnout_disagree_over_0_011", "tcpd_seats_2014_2019_without_a_nota_row", "tcpd_enop_seats_off_by_over_0_1", "tcpd_enop_seats", "tcpd_winner_margin_disagree", "tcpd_winner_margin_seats"):
        q.setdefault(k, 0)
    return elect, year_of, q


def read_eci():
    q = Counter(); seats = defaultdict(list); n_rows = 0
    with open(D / "2024_detailed.csv", encoding="utf-8-sig", newline="") as f:
        rd = csv.reader(f); next(rd)
        for r in rd:
            if not r:
                continue
            n_rows += 1
            if r[1] == "":
                continue
            q["eci_2024_candidate_rows_incl_nota"] += 1
            gen, post, tot = float(r[10]), float(r[11]), float(r[12]); q["eci_2024_general_plus_postal_ne_total"] += (gen + post != tot)
            seats[r[0] + "|" + r[1]].append({"party": r[6], "nota": r[6] == "NOTA", "sex": {"MALE": "M", "FEMALE": "F", "THIRD": "O"}.get(r[3], ""), "votes": tot, "valid_col": float(r[9]), "el": r[16],
                                              "dep": "", "delim": "", "name": r[1], "pc": r[1]})
    q["eci_2024_rows_in_file"] = n_rows; q["eci_2024_seats"] = len(seats); q["eci_2024_pc_names_unique"] = len({c[0]["pc"] for c in seats.values()})
    for k, cs in seats.items():
        allv = sum(c["votes"] for c in cs); nota = sum(c["votes"] for c in cs if c["nota"])
        q["eci_2024_valid_col_ne_sum_of_all_totals_seats"] += (allv != cs[0]["valid_col"]); q["eci_2024_valid_col_eq_candidate_totals_without_nota_seats"] += (allv - nota == cs[0]["valid_col"])
        order = sorted(cs, key=lambda c: -c["votes"]); q["eci_2024_nota_second_place_seats"] += order[1]["nota"]
        if order[1]["nota"]:
            q["eci_2024_nota_second_place_seat_name"] = k
    for k in ("eci_2024_general_plus_postal_ne_total", "eci_2024_valid_col_ne_sum_of_all_totals_seats", "eci_2024_nota_second_place_seats"):
        q.setdefault(k, 0)
    return seats, q


# ---- one election -----------------------------------------------------------------------------------------------------------------------------------------------------
def analyse(seats):
    total_seats = len(seats); unopposed = 0; W = []; pv = defaultdict(float); pc = defaultdict(int); pw = defaultdict(int); ind_units = []
    electors = 0; nota_sum = 0.0; valid = 0.0; fem = known = 0; ind_n = 0; dep = []; delims = Counter()
    for sk in sorted(seats):
        cs = seats[sk]; vs = sum(c["votes"] for c in cs)
        if vs == 0:
            unopposed += 1; continue
        nota = sum(c["votes"] for c in cs if c["nota"])
        cands = sorted((c for c in cs if not c["nota"]), key=lambda c: (-c["votes"], c["party"]))
        v = [c["votes"] for c in cands]
        assert len(v) >= 2 and v[0] > v[1]
        electors += float(cs[0]["el"]); valid += vs; nota_sum += nota
        if cs[0]["delim"] != "":
            delims[int(float(cs[0]["delim"]))] += 1
        non_nota = vs - nota
        W.append({"seat": sk, "party": cands[0]["party"], "sex": cands[0]["sex"], "w": v[0], "r": v[1], "t": v[2] if len(v) > 2 else 0.0, "vs": vs, "n": len(v), "name": cs[0]["name"],
                  "enp": 1 / sum((x / non_nota) ** 2 for x in v)})
        for i, c in enumerate(cands):
            pv[c["party"]] += c["votes"]; pc[c["party"]] += 1; known += c["sex"] != ""; fem += c["sex"] == "F"
            if c["party"] == "IND":
                ind_n += 1; ind_units.append((c["votes"], i == 0))
                if c["dep"] != "":
                    dep.append(c["dep"] == "yes")
        pw[cands[0]["party"]] += 1
    n = len(W); tv = sum(pv.values())
    vsh = {p: 100 * pv[p] / tv for p in pv}; ssh = {p: 100 * pw[p] / n for p in pv}
    gall = math.sqrt(0.5 * sum((vsh[p] - ssh[p]) ** 2 for p in pv))
    enp_v = 1 / sum((vsh[p] / 100) ** 2 for p in pv); enp_s = 1 / sum((ssh[p] / 100) ** 2 for p in pv)
    rest = [p for p in pv if p != "IND"]
    gall_split = math.sqrt(0.5 * (sum((vsh[p] - ssh[p]) ** 2 for p in rest) + sum((100 * x / tv - (100 / n if won else 0)) ** 2 for x, won in ind_units)))
    enp_split = 1 / (sum((vsh[p] / 100) ** 2 for p in rest) + sum((x / tv) ** 2 for x, _ in ind_units))
    large = min(pv, key=lambda p: (-pw[p], -pv[p], p)); topv = min(pv, key=lambda p: (-pv[p], p))
    far = min(W, key=lambda w: (-w["n"], w["seat"]))
    msh = [(w["w"] - w["r"]) / w["vs"] * 100 for w in W]; wsh = [w["w"] / w["vs"] for w in W]
    out = {
        "seats_total": total_seats, "unopposed": unopposed, "seats": n, "candidates": sum(pc.values()), "cands_per_seat": sum(pc.values()) / n, "max_cands_in_a_seat": far["n"],
        "max_cands_seat": far["name"].strip().title(), "electors": electors, "valid_votes": valid, "turnout_pct": valid / electors * 100, "nota_votes": nota_sum, "nota_pct": nota_sum / valid * 100 if nota_sum else 0.0,
        "largest_party": large, "largest_seats": pw[large], "largest_seat_share": ssh[large], "largest_vote_share": vsh[large], "seat_bonus_pp": ssh[large] - vsh[large],
        "top_vote_party": topv, "top_vote_share": vsh[topv], "top_vote_party_seats": pw[topv], "gallagher": gall, "gallagher_split": gall_split, "enp_votes": enp_v, "enp_seats": enp_s,
        "enp_votes_split": enp_split, "mean_seat_enp": sum(w["enp"] for w in W) / n,
        "winner_share_median": median(wsh) * 100, "winner_share_mean": sum(wsh) / n * 100, "winners_under50_n": sum(x < 0.5 for x in wsh), "winners_under50_pct": sum(x < 0.5 for x in wsh) / n * 100,
        "margin_median_pct": median(msh), "close5_n": sum(m < 5 for m in msh), "close5_pct": sum(m < 5 for m in msh) / n * 100, "close1_n": sum(m < 1 for m in msh), "close1_pct": sum(m < 1 for m in msh) / n * 100,
        "split_n": sum(w["w"] < w["r"] + w["t"] for w in W), "split_pct": sum(w["w"] < w["r"] + w["t"] for w in W) / n * 100,
        "women_cands": fem, "women_cand_share": fem / known * 100, "women_winners": sum(w["sex"] == "F" for w in W), "women_winner_share": sum(w["sex"] == "F" for w in W) / n * 100,
        "ind_cands": ind_n, "ind_cand_share": ind_n / sum(pc.values()) * 100, "ind_vote_share": vsh.get("IND", 0.0), "ind_seats": pw.get("IND", 0), "ind_deposit_lost_pct": sum(dep) / len(dep) * 100 if dep else "",
        "delim_id": min(delims, key=lambda k: (-delims[k], k)) if delims else "",
    }
    # winners under 50% without NOTA in the denominator
    ex = 0
    for sk in sorted(seats):
        cs = seats[sk]; vs = sum(c["votes"] for c in cs)
        if vs == 0:
            continue
        top = max(c["votes"] for c in cs if not c["nota"]); ex += top / (vs - sum(c["votes"] for c in cs if c["nota"])) < 0.5
    out["winners_under50_ex_nota_n"] = ex
    bins = {b[2]: sum(b[0] <= m < b[1] for m in msh) for b in BIN_EDGES}
    parties = {p: (pv[p], pc[p], pw.get(p, 0), vsh[p], ssh[p]) for p in pv if pw.get(p, 0) > 0 or vsh[p] >= 1}
    return out, bins, parties, pw


def main():
    elect, year_of, q = read_tcpd()
    seats24, q24 = read_eci()
    q = {**q, **q24}
    results = [(a, year_of[a], elect[a]) for a in sorted(elect)] + [(18, 2024, seats24)]
    E = {int(r["election"]): r for r in table("elections")}; P = table("party_national"); B = {int(r["election"]): r for r in table("margin_bins")}
    assert sorted(E) == [a for a, _, _ in results], "elections differ"
    unopp = 0; got_parties = {}
    for a, yr, seats in results:
        out, bins, parties, pw = analyse(seats)
        same(f"{a} year", yr, E[a]["year"]); unopp += out["unopposed"]
        for k, v in out.items():
            same(f"{yr} {k}", v, E[a][k])
        for k, v in bins.items():
            same(f"{yr} margin bin {k}", v, B[a][k])
        same(f"{yr} margin bin year", yr, B[a]["year"])
        for p, vals in parties.items():
            got_parties[(a, p)] = vals
        if a == 18:
            q["eci_2024_bjp_seats_in_542"] = pw["BJP"]; q["eci_2024_inc_seats"] = pw["INC"]
    assert len(P) == len(got_parties), f"party rows: results {len(P)} recount {len(got_parties)}"
    for r in P:
        vals = got_parties[(int(r["election"]), r["party"])]
        for name, got in zip(("votes", "candidates", "seats", "vote_share", "seat_share"), vals):
            same(f"{r['year']} {r['party']} {name}", got, r[name])
    q["unopposed_seats_all_elections"] = unopp; q["elections"] = len(results)
    DQ = {r["item"]: r["value"] for r in table("data_quality")}
    assert set(DQ) == set(q), f"audit items differ: {set(DQ) ^ set(q)}"
    for k, v in q.items():
        same(f"audit {k}", v, DQ[k], rel=1e-12)
    print(f"check.py: {n_ok} recomputed numbers agree with results/")


if __name__ == "__main__":
    main()
