"""Regenerate the Fig. 2 (judgment chains, S24 vs S1) and Fig. 3 (carrying an RCMS record).
usage: python3 plot_fig2_fig3.py [outdir]
"""
import os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
plt.rcParams.update({'font.family': 'Liberation Serif', 'font.size': 7.2, 'pdf.fonttype': 42})
INK = '#1f2328'; EDGE = '#4a5560'; FILL = '#f2f4f6'; FILL2 = '#e3e9ef'
GOOD = '#dcebdc'; BAD = '#f3dede'; MID = '#ece6d6'


def box(ax, x, y, w, h, text, fill=FILL, bold_first=False, fs=7.2, edge=EDGE, lw=0.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.006,rounding_size=0.012',
                                fc=fill, ec=edge, lw=lw))
    lines = text.split('\n')
    if bold_first:
        n = len(lines); step = h / (n + 0.6)
        for i, ln in enumerate(lines):
            ax.text(x + w / 2, y + h - step * (i + 0.8), ln, ha='center', va='center', fontsize=fs,
                    color=INK, fontweight='bold' if i == 0 else 'normal')
    else:
        ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=INK, linespacing=1.25)


def arrow(ax, x1, y1, x2, y2):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='-|>', lw=0.8, color=EDGE, shrinkA=0, shrinkB=0, mutation_scale=7))


# ---------------------------------------------------------------- Fig. 2
fig = plt.figure(figsize=(3.4, 2.75), dpi=600)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
# record
ax.add_patch(FancyBboxPatch((0.03, 0.70), 0.94, 0.27, boxstyle='round,pad=0.006,rounding_size=0.012', fc='white', ec=EDGE, lw=0.8))
ax.text(0.5, 0.935, 'RCMS record (108 fields) + published rules', ha='center', va='center', fontweight='bold', color=INK)
box(ax, 0.06, 0.725, 0.43, 0.165, 'Analyst profile\nL1–L3 observations\n+ evidence fields', fill=FILL2, bold_first=True)
box(ax, 0.51, 0.725, 0.43, 0.165, 'Consumer profile\nL4 judgment, method, prerequisites\n+ cryptographic determinants', fill=FILL2, bold_first=True, fs=6.8)
# carriers
box(ax, 0.03, 0.385, 0.455, 0.215, 'STIX 2.1 bundle\nmalware-analysis SDO\n+ RCMS extension-definition\n(all 108 fields)', bold_first=True)
box(ax, 0.515, 0.385, 0.455, 0.215, 'MISP object\nrcms-recoverability template\n(18 attributes)\n+ ransomware galaxy cluster', bold_first=True)
arrow(ax, 0.275, 0.725, 0.24, 0.60); arrow(ax, 0.725, 0.725, 0.31, 0.60); arrow(ax, 0.725, 0.725, 0.74, 0.60)
ax.text(0.77, 0.655, 'consumer profile', ha='left', va='center', fontsize=6.3, style='italic', color=EDGE)
# consumer
box(ax, 0.03, 0.03, 0.94, 0.27, 'Consumer side\n(1) validate: stix2-validator + extension JSON Schema (24/24)\n(2) reconstruct the record from the bundle (2,592/2,592 cells)\n(3) re-run the published rules → same method and judgment (24/24)', fill='white', bold_first=True)
arrow(ax, 0.2575, 0.385, 0.2575, 0.30); arrow(ax, 0.7425, 0.385, 0.7425, 0.30)
fig.savefig(os.path.join(OUT, 'Fig3_carrying_rcms.png'), dpi=600); fig.savefig(os.path.join(OUT, 'Fig3_carrying_rcms.pdf')); plt.close(fig)

# ---------------------------------------------------------------- Fig. 3
fig = plt.figure(figsize=(3.4, 3.05), dpi=600)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
L, R, W = 0.185, 0.595, 0.395
ax.text(L + W / 2, 0.965, 'Babuk (S24)', ha='center', va='center', fontweight='bold', color=INK)
ax.text(R + W / 2, 0.965, 'Weaxor (S1)', ha='center', va='center', fontweight='bold', color=INK)
rows = [  # label, y, h, left, right, fills
    ('Cipher', 0.855, 0.075, 'ChaCha20', 'ChaCha20', (FILL, FILL)),
    ('Observations', 0.625, 0.175, 'key.scope = Per-Victim\n(once per execution)\nkey.reuse = Yes\niv.method = Reused', 'key.scope = Per-File\nkey.reuse = No\niv.method = Random\n(CSPRNG, per file)', (FILL2, FILL2)),
    ('Weakness', 0.475, 0.095, 'key_reuse = True', 'no indicator', (FILL, FILL)),
    ('Method,\nprerequisites', 0.235, 0.185, 'Key-Reuse\nkeystream reuse: Confirmed\ncandidate verifiable:\nConfirmed', 'None\nexhaustive search:\nNo (256-bit key)', (FILL, FILL)),
    ('Judgment', 0.06, 0.12, 'Full\n(conditional: theoretical,\nnot demonstrated)', 'Infeasible', (GOOD, BAD)),
]
prev = None
for lab, y, h, a, b, (fa, fb) in rows:
    ax.text(0.015, y + h / 2, lab, ha='left', va='center', fontsize=6.8, color=EDGE, style='italic')
    box(ax, L, y, W, h, a, fill=fa); box(ax, R, y, W, h, b, fill=fb)
    if prev is not None:
        arrow(ax, L + W / 2, prev, L + W / 2, y + h); arrow(ax, R + W / 2, prev, R + W / 2, y + h)
    prev = y
fig.savefig(os.path.join(OUT, 'Fig2_judgment_chains.png'), dpi=600); fig.savefig(os.path.join(OUT, 'Fig2_judgment_chains.pdf')); plt.close(fig)
print('ok')
