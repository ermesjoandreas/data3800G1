# src/7_beskrivende.py
# Beskrivende statistikk: fordelingen av hovedvariablene i ESS runde 7 og 11.
# Kjøres fra prosjektmappa med: python src/7_beskrivende.py
# Krever at src/4_rensing.py er kjørt først.
#
# Rundene har ulikt antall personer, så vi viser ANDELER (ikke antall),
# ellers ville runde 7 se "større" ut bare fordi den har flere svar.

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

df = pd.read_csv("data/processed/ess_renset.csv")
RUNDER = [7, 11]
FARGE = {7: "#257de0", 11: "#f47230"}          # blå = 2014, oransje = 2023
NAVN = {7: "Runde 7 (2014–15)", 11: "Runde 11 (2023–24)"}
TEKST, GRAA = "#191919", "#666666"

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": "#cccccc", "axes.labelcolor": GRAA,
    "xtick.color": GRAA, "ytick.color": GRAA, "axes.titlecolor": TEKST,
    "axes.spines.top": False, "axes.spines.right": False,
})


def andel_per_verdi(kol, verdier, data=df):
    """Andel av hver runde som har hver verdi (hver runde summerer til 1)."""
    tab = pd.crosstab(data[kol], data["essround"], normalize="columns")
    return tab.reindex(verdier).fillna(0)


def grupperte_soyler(ax, tabell, etiketter):
    """To søyler side om side for hver kategori, én per runde."""
    x = np.arange(len(tabell))
    b = 0.4
    for i, r in enumerate(RUNDER):
        ax.bar(x + (i - 0.5) * b, tabell[r], width=b - 0.03,
               color=FARGE[r], label=NAVN[r])
    ax.set_xticks(x, etiketter)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.grid(axis="y", color="#eeeeee")
    ax.set_axisbelow(True)


fig, akser = plt.subplots(2, 3, figsize=(14, 8))

# 1. Alder: histogram med 5-årsintervaller
ax = akser[0, 0]
kanter = np.arange(15, 95, 5)
for i, r in enumerate(RUNDER):
    alder = df.loc[df["essround"] == r, "agea"].clip(upper=89)
    vekt = np.ones(len(alder)) / len(alder)
    ax.hist(alder, bins=kanter, weights=vekt, histtype="step",
            linewidth=2, color=FARGE[r], label=NAVN[r])
ax.set_title("Alder")
ax.set_xlabel("Alder i år (90+ samlet i siste søyle)")
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
ax.grid(axis="y", color="#eeeeee")

# 2. Hvor ofte man drikker (alcfreq)
grupperte_soyler(akser[0, 1], andel_per_verdi("alcfreq", range(1, 8)),
                 ["Hver\ndag", "Flere\n/uke", "1/uke", "2–3\n/mnd",
                  "1/mnd", "Sjeld-\nnere", "Aldri"])
akser[0, 1].set_title("Hvor ofte man drikker alkohol")

# 3. Fyll (alcbnge): 6+ enheter på én gang
grupperte_soyler(akser[0, 2],
                 andel_per_verdi("alcbnge", range(1, 6),
                                 df.dropna(subset=["alcbnge"])),
                 ["Daglig", "Ukentlig", "Månedlig", "Sjeldnere", "Aldri"])
akser[0, 2].set_title("Hvor ofte man drikker mye på én gang (fyll)")

# 4 og 5. Gram alkohol siste ukedag / helgedag, bare de som drikker.
# Fordelingen har lang hale, så vi kutter ved 200 g (samler resten i siste søyle).
for ax, kol, tittel in [(akser[1, 0], "alcwkdy", "siste ukedag"),
                        (akser[1, 1], "alcwknd", "siste helgedag")]:
    kanter = np.arange(0, 210, 10)
    for r in RUNDER:
        g = df.loc[(df["essround"] == r) & (df["alcfreq"] < 7), kol].dropna()
        g = g.clip(upper=199)
        ax.hist(g, bins=kanter, weights=np.ones(len(g)) / len(g),
                histtype="step", linewidth=2, color=FARGE[r], label=NAVN[r])
    ax.set_title(f"Gram alkohol {tittel} (bare de som drikker)")
    ax.set_xlabel("Gram (200+ samlet i siste søyle; 0 = drakk ikke den dagen)")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.grid(axis="y", color="#eeeeee")

# 6. Kjønn og helsetjenester (0/1-variabler: snittet er andelen)
ax = akser[1, 2]
df["kvinne"] = (df["kjonn"] == "kvinne").astype(int)
andeler = df.groupby("essround")[["kvinne", "fastlege", "dshltms",
                                  "lege_noen"]].mean().T
grupperte_soyler(ax, andeler, ["Kvinner", "Fastlege", "Spesialist",
                               "Fastlege eller\nspesialist"])
ax.set_ylim(0, 1)
ax.set_title("Kjønn og legebesøk siste 12 mnd")
for i, r in enumerate(RUNDER):
    for j, v in enumerate(andeler[r]):
        ax.text(j + (i - 0.5) * 0.4, v + 0.01, f"{v:.0%}", ha="center",
                va="bottom", fontsize=8, color=TEKST)

# Felles forklaring og tittel
n = df["essround"].value_counts()
fig.legend(handles=akser[0, 1].get_legend_handles_labels()[0],
           loc="upper right", ncol=2, frameon=False,
           labels=[f"{NAVN[r]}, n = {n[r]:,}".replace(",", " ") for r in RUNDER])
fig.suptitle("Beskrivende statistikk, ESS runde 7 og 11 (19 land med i begge rundene)",
             x=0.01, ha="left", fontsize=13, color=TEKST)
for ax in akser.flat:
    ax.set_ylabel("Andel")
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig("figures/beskrivende_statistikk.png", dpi=150)
print("Lagret figures/beskrivende_statistikk.png")

# Samme tall som tabell, til rapporten
tabell = df.groupby("essround").agg(
    personer=("agea", "size"), median_alder=("agea", "median"),
    andel_kvinner=("kvinne", "mean"), andel_aldri_drikker=("alcfreq", lambda s: (s == 7).mean()),
    andel_fastlege=("fastlege", "mean"), andel_spesialist=("dshltms", "mean"),
).round(3)
print(tabell.T)
tabell.T.to_csv("figures/beskrivende_statistikk.csv")
