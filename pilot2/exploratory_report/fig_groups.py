import sys, glob, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
p = pd.read_csv(glob.glob(sys.argv[1] + "/runs/*_panel_*/outputs/panel.csv")[0])
both = p.groupby("field").group.nunique(); both = both[both == 2].index
q = p[p.field.isin(both)]
g = q.groupby(["group", "period"])[["marker_rate", "vendi"]].mean().reset_index()
C = {"access": "#2a78d6", "restricted": "#eb6834"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#8a8984", "axes.labelcolor": "#52514e", "xtick.color": "#52514e", "ytick.color": "#52514e"})
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8), facecolor="#fcfcfb")
for a, col, t in [(ax[0], "marker_rate", "LLM-style marker words per 1,000 words"), (ax[1], "vendi", "Mean Vendi score (BGE, n = 50 per cell)")]:
    a.set_facecolor("#fcfcfb"); a.grid(axis="y", color="#e6e5e0", lw=0.8); a.set_axisbelow(True)
    a.axvline(2022.9, color="#8a8984", lw=1, ls="--"); a.text(2023.0, a.get_ylim()[1], "", fontsize=8)
    for grp, d in g.groupby("group"):
        d = d.sort_values("period")
        a.plot(d.period, d[col], color=C[grp], lw=2, marker="o", ms=5, label=grp.capitalize(), markeredgecolor="#fcfcfb", markeredgewidth=1.5)
        a.annotate(grp.capitalize(), (d.period.iloc[-1], d[col].iloc[-1]), xytext=(6, 0), textcoords="offset points", color="#0b0b0b", fontsize=9, va="center")
    a.set_title(t, fontsize=10.5, color="#0b0b0b", loc="left"); a.set_xticks(range(2018, 2027, 2)); a.set_xlim(2017.6, 2027.4)
ax[0].legend(frameon=False, loc="upper left")
ax[1].text(2023.0, ax[1].get_ylim()[0], " ChatGPT", fontsize=8, color="#52514e", va="bottom")
fig.tight_layout(); fig.savefig(sys.argv[2], dpi=160, facecolor="#fcfcfb")
print(len(both), list(both))
