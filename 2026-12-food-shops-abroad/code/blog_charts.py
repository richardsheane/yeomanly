"""Charts for the Yeomanly post on food shops abroad, in the style of the Brackley post's grid (Inter, dark green ink).
England is always amber, France always green, everything else grey. Usage: python3 -I blog_charts.py <results dir> <out dir>"""
import sys, os, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
RES, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
for f in fm.findSystemFonts():
    if 'Inter' in os.path.basename(f) and 'Display' not in f: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Inter', 'font.size': 14, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.spines.left': False, 'axes.spines.bottom': False})
INK, MUTED, GRID, GREY = '#23402F', '#4F6355', '#E6EAE7', '#B7C2BA'
ENG, FRA = '#C98A12', '#1F7A55'
W, DPI = 7.6, 240

def frame(fig, title, sub, foot, top=0.86):
    fig.text(0.04, 0.975, title, fontsize=19, fontweight='bold', color=INK, va='top')
    fig.text(0.04, 0.975 - 0.065 * (8.0 / fig.get_figheight()) * 0.9, sub, fontsize=13, color=MUTED, va='top', linespacing=1.35)
    fig.text(0.04, 0.018, foot, fontsize=10.5, color=MUTED, va='bottom', linespacing=1.35)

def save(fig, name):
    fig.savefig(f'{OUT}/{name}.png', dpi=DPI, facecolor='white')
    plt.close(fig)

# A. Europe: specialist food shop businesses per 100,000 people
E = pd.read_csv(f'{RES}/eu_food_firms_per100k.csv')
NAMES = {'ES': 'Spain', 'PT': 'Portugal', 'IT': 'Italy', 'FR': 'France', 'BE': 'Belgium', 'NL': 'Netherlands', 'IE (2021)': 'Ireland',
         'AT': 'Austria', 'DE': 'Germany', 'SE': 'Sweden', 'DK': 'Denmark', 'England (ONS 2026)': 'England'}
E['label'] = E.geo.map(NAMES)
E = E.sort_values('food_firms')
fig = plt.figure(figsize=(W, 7.4))
ax = fig.add_axes([0.2, 0.13, 0.74, 0.67])
col = [ENG if l == 'England' else FRA if l == 'France' else GREY for l in E.label]
ax.barh(E.label, E.food_firms, color=col, height=0.68)
for y, (v, l) in enumerate(zip(E.food_firms, E.label)):
    ax.text(v + 2.5, y, f'{v:.0f}', va='center', fontsize=13, color=INK, fontweight='bold' if l in ('England', 'France') else 'normal')
ax.set_xticks([]); ax.tick_params(axis='y', length=0, labelsize=13.5, colors=INK)
for t in ax.get_yticklabels():
    if t.get_text() in ('England', 'France'): t.set_fontweight('bold')
ax.set_xlim(0, 215)
frame(fig, 'Food shop businesses per 100,000 people',
      'Bakers, butchers, fishmongers, greengrocers, cheese and other\nspecialist food shops, plus craft bakers. A chain counts once.',
      'Eurostat business statistics, 2023 (Ireland 2021, the latest year without gaps).\nEngland: ONS UK Business Counts 2026. Same activity codes everywhere.')
save(fig, 'europe-food-shops')

# B. Supermarkets level, specialists not
B = pd.DataFrame({'what': ['Supermarkets and\nconvenience stores', 'Specialist food shops', 'Food market traders'],
                  'England': [50, 31, 2.3], 'France': [49, 103, 33]})
fig = plt.figure(figsize=(W, 6.6))
ax = fig.add_axes([0.04, 0.14, 0.92, 0.64])
h = 0.3
for i, r in B.iterrows():
    y = (2 - i) * 1.45
    for dy, c, v, nm in [(h / 2 + 0.02, ENG, r.England, 'England'), (-h / 2 - 0.02, FRA, r.France, 'France')]:
        ax.barh(y + dy, v, height=h, color=c)
        ax.text(v + 1.5, y + dy, f'{nm} {v:g}', va='center', fontsize=12.5, color=INK)
    ax.text(0, y + h + 0.12, r.what.replace('\n', ' '), fontsize=13.5, fontweight='bold', color=INK, va='bottom')
ax.set_xlim(0, 125); ax.set_ylim(-0.5, 3.75); ax.set_xticks([]); ax.set_yticks([])
frame(fig, 'Food businesses per 100,000 people',
      'England and France have the same number of supermarket\nbusinesses per person. The gap is in shops and markets.',
      'Eurostat business statistics 2023 (France), ONS UK Business Counts 2026 (England).\nSupermarkets and convenience stores: activity code 47.11.')
save(fig, 'supermarkets-level')

# C. Towns: every free-standing town of 10-30k, shops per 10,000 people in town
T = pd.read_csv(f'{RES}/towns_england_france.csv'); F = pd.read_csv(f'{RES}/towns_france_register.csv')
en = T[T.country == 'GB'][['name', 'per10k_town']].rename(columns={'per10k_town': 'v'})
fr = F[['name', 'bpe_per10k_town']].rename(columns={'bpe_per10k_town': 'v'})
fig = plt.figure(figsize=(W, 6.0))
ax = fig.add_axes([0.04, 0.2, 0.92, 0.56])
rng = np.random.default_rng(3)
for lane, d, c, lab in [(1, fr, FRA, 'France, 177 towns'), (0, en, ENG, 'England, 136 towns')]:
    jit = rng.uniform(-0.28, 0.28, len(d))
    hi = d.name.isin(['Beaune', 'Brackley']).values
    ax.scatter(d.v[~hi], lane + jit[~hi], s=26, color=c, alpha=0.45, edgecolors='white', linewidths=0.5, zorder=3)
    m = d.v.median()
    ax.plot([m, m], [lane - 0.36, lane + 0.36], color=INK, lw=2, zorder=4)
    ax.text(m + 0.4, lane + 0.3, f'middle town {m:.0f}', ha='left', va='bottom', fontsize=12, color=INK, zorder=7,
            bbox=dict(boxstyle='round,pad=0.1', fc='white', ec='none', alpha=0.85))
    ax.text(0, lane + 0.5, lab, ha='left', va='bottom', fontsize=13.5, fontweight='bold', color=INK)
    for _, r in d[hi].iterrows():
        ax.scatter([r.v], [lane], s=110, color=c, edgecolors=INK, linewidths=1.6, zorder=6)
        ax.annotate(f'{r["name"]} {r.v:.0f}', (r.v, lane), xytext=(14, -22), textcoords='offset points', ha='left', va='top',
                    fontsize=12.5, fontweight='bold', color=INK, zorder=7,
                    bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.85))
ax.set_ylim(-0.6, 1.85); ax.set_xlim(-0.5, 40); ax.set_yticks([])
ax.set_xticks([0, 10, 20, 30, 40]); ax.tick_params(axis='x', length=0, labelsize=12, colors=MUTED)
ax.grid(axis='x', color=GRID, lw=0.9, zorder=0); ax.set_axisbelow(True)
ax.set_xlabel('Independent food shops per 10,000 people', fontsize=12.5, color=MUTED, labelpad=6)
frame(fig, 'Every market town of 10,000 to 30,000 people',
      'Independent specialist food shops within a mile and a half of the\ncentre, per 10,000 people living there. Each dot is a town.',
      "France: Insee's register of shops (BPE 2025). England: Overture open map data, chains and\nclosed shops taken out. People: Meta's population grid. Free-standing towns only.")
save(fig, 'towns-france-england')

# D. Beaune and Brackley: every independent food shop within five miles
KINDS = ['Bakers', 'Butchers', 'Fishmongers', 'Cheese shops', 'Delis', 'Greengrocers', 'Farm shops']
BEA = [40, 10, 3, 3, 5, 1, None]   # Insee BPE 2025 within 5 miles; the register has no farm shop type
BRA = [1, 2, 0, 0, 1, 1, 5]         # Brackley checked by hand, shop by shop (see data/beaune_brackley_by_kind.csv)
fig = plt.figure(figsize=(W, 7.8))
ax = fig.add_axes([0.04, 0.12, 0.92, 0.68])
per = 20; ds = 0.78; x0b, x0r = 7.6, 24.2
for i, k in enumerate(KINDS):
    y = -i * 1.25
    ax.text(0, y, k, va='center', fontsize=12.5, color=INK)
    for x0, n, c in [(x0b, BEA[i], FRA), (x0r, BRA[i], ENG)]:
        if n is None:
            ax.text(x0, y, 'not listed', va='center', fontsize=11, color=MUTED, style='italic'); continue
        rows = max(1, int(np.ceil(n / per)))
        for j in range(n):
            ax.scatter(x0 + (j % per) * ds, y + (0.27 if rows > 1 else 0) - (j // per) * 0.54, s=40, color=c, zorder=3)
        if n == 0: ax.text(x0, y, 'none', va='center', fontsize=11, color=MUTED, style='italic')
for x0, nm, n, ppl in [(x0b, 'Beaune', sum(b for b in BEA if b), '35,600'), (x0r, 'Brackley', sum(BRA), '23,800')]:
    ax.text(x0 - 0.3, 1.45, f'{nm}: {n} shops', fontsize=14, fontweight='bold', color=INK, va='center')
    ax.text(x0 - 0.3, 0.9, f'{ppl} people', fontsize=12, color=MUTED, va='center')
ax.set_xlim(-0.3, 34); ax.set_ylim(-8.2, 1.9); ax.set_xticks([]); ax.set_yticks([])
frame(fig, 'Beaune and Brackley, shop by shop',
      'Every independent food shop within five miles of each town centre.\nEach dot is a shop.',
      "Beaune: Insee's register of shops (BPE 2025), which doesn't list farm shops.\nBrackley: open data checked by hand, shop by shop (Dec 2026).")
save(fig, 'beaune-brackley-shops')
print(sorted(os.listdir(OUT)))
