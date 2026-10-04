"""Step 6: charts.   ~/tools/venv/bin/python charts.py -> charts/00_cover.png, 01_seats_votes.png, 02_disproportion.png, 03_margins.png, 04_split_votes.png, 05_turnout_women.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
R = HERE / "results"
INK, DIM, GRID, BG, BLUE, ORANGE, GRAY, GREEN = "#f2f2f0", "#8a8a87", "#1d1d1d", "#0b0b0b", "#3987e5", "#d95926", "#9a9a96", "#3aa876"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": INK,
                     "axes.edgecolor": "#3a3a3a", "axes.labelcolor": DIM, "xtick.color": DIM, "ytick.color": DIM,
                     "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 1,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13,
                     "axes.titlelocation": "left", "axes.titlepad": 12})
E = pd.read_csv(R / "elections.csv"); MB = pd.read_csv(R / "margin_bins.csv")
X = np.arange(len(E)); YL = [f"'{str(y)[2:]}" for y in E["year"]]
PARTY_COL = {"INC": BLUE, "BJP": ORANGE, "BLD": GREEN}
BORDERS = [i - 0.5 for i in range(1, len(E)) if E["delim_id"].ffill().iloc[i] != E["delim_id"].ffill().iloc[i - 1]]     # a new set of constituency boundaries starts here


def save(fig, name):
    fig.tight_layout(); fig.savefig(HERE / "charts" / name, dpi=150); plt.close(fig)


def time_axis(ax, ylabel=None, eras=True):
    ax.set_xticks(X); ax.set_xticklabels(YL, fontsize=9); ax.set_xlim(-0.6, len(E) - 0.4)
    if eras:
        for b in BORDERS:
            ax.axvline(b, color="#3a3a3a", linestyle=":", linewidth=1.2, zorder=1)
    if ylabel:
        ax.set_ylabel(ylabel)
    ax.grid(axis="x", visible=False)


def seats_votes_scatter(ax, fs=9):
    ax.plot([0, 100], [0, 100], color=DIM, linewidth=1, linestyle="--", zorder=1)
    ax.text(50, 48, "seats = votes", color=DIM, fontsize=fs, rotation=34, ha="center", va="center")
    OFF = {1984: (0.9, 1.4, "left"), 1962: (-0.9, 1.0, "right"), 1971: (0.9, 0.3, "left"), 1980: (-0.9, -1.2, "right"), 1967: (-0.9, -1.4, "right"), 1977: (0.9, 0.3, "left"),
           1991: (-0.9, 0.6, "right"), 2024: (0.9, -1.8, "left"), 2019: (0.9, 1.2, "left"), 2014: (-0.9, 1.0, "right"), 2009: (0.9, 1.2, "left"), 1989: (0.9, -1.8, "left"),
           1998: (0.9, 0.2, "left"), 1999: (-0.9, 1.2, "right"), 1996: (-0.9, -1.8, "right"), 2004: (0.9, -1.8, "left")}
    for _, r in E.iterrows():
        ax.scatter(r["largest_vote_share"], r["largest_seat_share"], s=60, color=PARTY_COL.get(r["largest_party"], GRAY), zorder=3)
        dx, dy, ha = OFF[int(r["year"])]
        ax.text(r["largest_vote_share"] + dx, r["largest_seat_share"] + dy, str(int(r["year"])), color=INK, fontsize=fs, ha=ha)
    ax.set_xlim(0, 60); ax.set_ylim(0, 85); ax.set_xlabel("vote share of the party with the most seats (%)"); ax.set_ylabel("its share of seats (%)")
    for lab, c in (("Congress (INC)", BLUE), ("BJP", ORANGE), ("Janata alliance, recorded as BLD (1977)", GREEN)):
        ax.scatter([], [], s=40, color=c, label=lab)
    ax.legend(frameon=False, labelcolor=INK, fontsize=fs, loc="lower right")


def gallagher_bars(ax, fs=9):
    ax.bar(X, E["gallagher"], color=[ORANGE if v >= 15 else BLUE for v in E["gallagher"]], width=0.7, zorder=2)
    for x, v in zip(X, E["gallagher"]):
        ax.text(x, v + 0.4, f"{v:.1f}", ha="center", fontsize=fs - 0.5, color=INK)
    time_axis(ax, "Gallagher index (points; 0 = seats match votes)"); ax.set_ylim(0, 25.5)


def seats_votes_bars(axes):
    ax = axes[0]; w = 0.38
    ax.bar(X - w / 2, E["largest_vote_share"], width=w * 0.92, color=GRAY, label="share of votes", zorder=2)
    ax.bar(X + w / 2, E["largest_seat_share"], width=w * 0.92, color=[PARTY_COL.get(p, GRAY) for p in E["largest_party"]], label="share of seats", zorder=2)
    ax.axhline(50, color=DIM, linestyle="--", linewidth=1); ax.text(9.5, 51.5, "majority of seats", color=DIM, fontsize=8.5, ha="center")
    time_axis(ax, "% (party with the most seats)"); ax.set_ylim(0, 85); ax.set_title("Largest party: votes (grey) and seats (colour)", fontsize=12)
    ax = axes[1]
    ax.bar(X, E["seat_bonus_pp"], color=[PARTY_COL.get(p, GRAY) for p in E["largest_party"]], width=0.7, zorder=2)
    for x, v in zip(X, E["seat_bonus_pp"]):
        ax.text(x, v + (0.7 if v >= 0 else -0.7), f"{v:.0f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5, color=INK)
    ax.axhline(0, color=DIM, linewidth=0.9); time_axis(ax, "seat share minus vote share (points)"); ax.set_ylim(-6, 32); ax.set_title("The seat bonus of the largest party", fontsize=12)


def disproportion(axes):
    gallagher_bars(axes[0]); axes[0].set_title("How far seats are from votes", fontsize=12)
    ax = axes[1]
    ax.plot(X, E["enp_votes"], color=BLUE, linewidth=2.4, marker="o", markersize=4, label="votes", zorder=3); ax.plot(X, E["enp_seats"], color=ORANGE, linewidth=2.4, marker="o", markersize=4, label="seats", zorder=3)
    ax.fill_between(X, E["enp_seats"], E["enp_votes"], color=GRAY, alpha=0.14, zorder=1)
    time_axis(ax, "effective number of parties"); ax.set_ylim(0, 8.5); ax.legend(frameon=False, labelcolor=INK, fontsize=9.5, loc="lower right"); ax.set_title("Parties the voters see, parties the House gets", fontsize=12)


def margins(axes):
    ax = axes[0]; labs = ["0-1", "1-5", "5-10", "10-20", "20-40", "40+"]
    eras = [("1962-1989", MB[MB["year"] <= 1989], GRAY), ("1991-2004", MB[(MB["year"] >= 1991) & (MB["year"] <= 2004)], BLUE), ("2009-2024", MB[MB["year"] >= 2009], ORANGE)]
    w = 0.27
    for i, (lab, g, c) in enumerate(eras):
        s = g[labs].sum(); v = 100 * s / s.sum()
        ax.bar(np.arange(6) + (i - 1) * w, v.values, width=w * 0.92, color=c, label=lab, zorder=2)
    ax.set_xticks(range(6)); ax.set_xticklabels([l + "%" if l != "40+" else "40%+" for l in labs], fontsize=9); ax.set_xlabel("winner's margin, % of the seat's valid votes"); ax.set_ylabel("% of seats"); ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, labelcolor=INK, fontsize=9, loc="upper right"); ax.set_title("Winning margins by era", fontsize=12); ax.set_ylim(0, 40)
    ax = axes[1]
    ax.plot(X, E["close5_pct"], color=BLUE, linewidth=2.4, marker="o", markersize=4, label="margin under 5 points", zorder=3); ax.plot(X, E["close1_pct"], color=ORANGE, linewidth=2.4, marker="o", markersize=4, label="margin under 1 point", zorder=3)
    time_axis(ax, "% of contested seats"); ax.set_ylim(0, 42); ax.legend(frameon=False, labelcolor=INK, fontsize=9, loc="upper left"); ax.set_title("Close races", fontsize=12)


def split(axes):
    ax = axes[0]
    ax.plot(X, E["winners_under50_pct"], color=BLUE, linewidth=2.4, marker="o", markersize=4, label="winner under 50% of valid votes", zorder=3)
    ax.plot(X, E["split_pct"], color=ORANGE, linewidth=2.4, marker="o", markersize=4, label="winner < 2nd + 3rd combined", zorder=3)
    time_axis(ax, "% of contested seats"); ax.set_ylim(0, 115); ax.set_yticks(range(0, 101, 20)); ax.legend(frameon=False, labelcolor=INK, fontsize=9, loc="upper left"); ax.set_title("Seats won without a majority of the votes", fontsize=12)
    ax = axes[1]
    ax.plot(X, E["ind_cand_share"], color=GRAY, linewidth=2.2, marker="o", markersize=4, label="% of candidates", zorder=3); ax.plot(X, E["ind_vote_share"], color=BLUE, linewidth=2.4, marker="o", markersize=4, label="% of votes", zorder=3)
    ax.plot(X, 100 * E["ind_seats"] / E["seats"], color=ORANGE, linewidth=2.4, marker="o", markersize=4, label="% of seats won", zorder=3)
    time_axis(ax, "independents, %"); ax.set_ylim(0, 85); ax.legend(frameon=False, labelcolor=INK, fontsize=9, loc="upper left"); ax.set_title("Independents: many candidates, few votes", fontsize=12)


def turnout_women(axes):
    ax = axes[0]
    ax.plot(X, E["turnout_pct"], color=BLUE, linewidth=2.6, marker="o", markersize=4, zorder=3)
    for i in (0, 5, 8, 13, 14, 15):
        ax.text(X[i], E["turnout_pct"].iloc[i] + 1.6, f"{E['turnout_pct'].iloc[i]:.1f}", ha="center", fontsize=8.5, color=INK)
    time_axis(ax, "valid votes as % of electors"); ax.set_ylim(0, 80); ax.set_title("Turnout of registered electors", fontsize=12)
    ax = axes[1]
    ax.plot(X, E["women_cand_share"], color=BLUE, linewidth=2.4, marker="o", markersize=4, label="women among candidates", zorder=3); ax.plot(X, E["women_winner_share"], color=ORANGE, linewidth=2.4, marker="o", markersize=4, label="women among winners", zorder=3)
    time_axis(ax, "%"); ax.set_ylim(0, 18); ax.legend(frameon=False, labelcolor=INK, fontsize=9, loc="upper left"); ax.set_title("Women candidates and winners", fontsize=12)


def main():
    (HERE / "charts").mkdir(exist_ok=True)
    fig = plt.figure(figsize=(14, 8)); g = fig.add_gridspec(1, 2, width_ratios=[1, 1.15]); a = fig.add_subplot(g[0]); b = fig.add_subplot(g[1])
    seats_votes_scatter(a, fs=10); a.set_title("Largest party: share of votes against share of seats", fontsize=14)
    gallagher_bars(b, fs=10); b.set_title("Gallagher index of disproportionality, by election", fontsize=14)
    r84 = E[E["year"] == 1984].iloc[0]; r04 = E[E["year"] == 2004].iloc[0]; r24 = E[E["year"] == 2024].iloc[0]
    fig.suptitle(f"Votes do not become seats one for one: in 1984 Congress won {r84['largest_seat_share']:.0f}% of the seats on {r84['largest_vote_share']:.0f}% of the votes;\nthe disproportionality index fell to {r04['gallagher']:.1f} in 2004 and was {r24['gallagher']:.1f} in 2024", x=0.01, ha="left", fontsize=18, color=INK, y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.92)); fig.savefig(HERE / "charts" / "00_cover.png", dpi=100); plt.close(fig)
    for name, fn, h in (("01_seats_votes.png", seats_votes_bars, 3.9), ("02_disproportion.png", disproportion, 3.9), ("03_margins.png", margins, 3.9), ("04_split_votes.png", split, 4.0), ("05_turnout_women.png", turnout_women, 3.8)):
        fig, axes = plt.subplots(1, 2, figsize=(10, h)); fn(axes); save(fig, name)


if __name__ == "__main__":
    main()
