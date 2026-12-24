# Mavjud v3 profildan yangi o'lchamli profil yasash (keyin brend detallari qo'lda tuzatiladi).
#   python tools/blender/derive_profile.py <asos_id> <yangi_id> L= W= H= WB= FO= [R=] [TW=] [name=...]
#     L — uzunlik, W — kenglik, H — balandlik, WB — o'qlar orasi, FO — old osilma (m)
# Bo'ylama koordinatalar (f) bo'lak-chiziqli: orqa uch -> orqa o'q -> old o'q -> old uch,
# balandliklar (z) H nisbatida, yon kengliklar (x) W nisbatida o'zgaradi.
# Natija: python dict matni (stdout) — car_profiles.py ga qo'shing.
import sys, os, pprint
sys.path.insert(0, os.path.dirname(__file__))
from car_profiles import PROFILES

base_id, new_id = sys.argv[1], sys.argv[2]
kv = dict(a.split('=', 1) for a in sys.argv[3:])
B = PROFILES[base_id]
L, W, H, WB, FO = (float(kv[k]) for k in ('L', 'W', 'H', 'WB', 'FO'))
F0, FN = L / 2, -L / 2
AF = F0 - FO; AR = AF - WB
oF = [B['FN'], B['AR'], B['AF'], B['F0']]; nF = [FN, AR, AF, F0]
H0 = max(z for z, _ in B['cab_front']) + 0.03          # asosning taxminiy balandligi
kz = H / H0; kx = W / B['W']


def f_(f):
    if f <= oF[0]: return nF[0] + (f - oF[0])
    for i in range(3):
        if f <= oF[i + 1]:
            t = (f - oF[i]) / (oF[i + 1] - oF[i]); return nF[i] + t * (nF[i + 1] - nF[i])
    return nF[3] + (f - oF[3])
z_ = lambda z: z * kz
x_ = lambda x: x * kx
r = lambda v: round(v, 3)
fz = lambda p: (r(f_(p[0])), r(z_(p[1])))
xz = lambda p: (r(x_(p[0])), r(z_(p[1])))
xf = lambda p: (r(x_(p[0])), r(f_(p[1])))


def by_kind(kind, p):
    return fz(p) if kind == 's' else xf(p) if kind == 't' else xz(p)


P = {}
for k, v in B.items():
    if k in ('W', 'F0', 'FN', 'AF', 'AR'): continue
    if k == 'w': P[k] = [(r(f_(f)), r(x_(x))) for f, x in v]
    elif k in ('shoulder', 'crown', 'bottom', 'handles'): P[k] = [fz(p) for p in v]
    elif k in ('windows', 'black'): P[k] = [[fz(p) for p in poly] for poly in v]
    elif k in ('cab_front', 'cab_rear'): P[k] = [(r(z_(z)), r(f_(f))) for z, f in v]
    elif k == 'cab_w': P[k] = [(r(z_(z)), r(x_(x))) for z, x in v]
    elif k in ('ws', 'rw'): P[k] = [xz(p) for p in v]
    elif k in ('nose', 'tail'): P[k] = [(r(z_(z)), d) for z, d in v]
    elif k in ('lines', 'gaps'): P[k] = [tuple([g[0], [by_kind(g[0], p) for p in g[1]]] + list(g[2:])) for g in v]
    elif k in ('hl', 'tl'): P[k] = [(c, r(f_(a)), r(z_(b))) if c == 's' else (c, r(x_(a)), r(z_(b))) for c, a, b in v]
    elif k == 'wraps': P[k] = [([(c, r(f_(a)), r(z_(b))) if c == 's' else (c, r(x_(a)), r(z_(b))) for c, a, b in poly], ang, fr, m) for poly, ang, fr, m in v]
    elif k == 'grilles': P[k] = [dict(g, poly=[xz(p) for p in g['poly']]) for g in v]
    elif k == 'trims': P[k] = [(s, [xz(p) for p in pts], w, m) for s, pts, w, m in v]
    elif k == 'lower': P[k] = [([xz(p) for p in pts], m, s) for pts, m, s in v]
    elif k == 'side_trims': P[k] = [([fz(p) for p in pts], m, o) for pts, m, o in v]
    elif k == 'badges': P[k] = [(s, r(x_(x)), r(z_(z)), sz) for s, x, z, sz in v]
    elif k == 'names': P[k] = [(t, r(x_(x)), r(z_(z)), h) for t, x, z, h in v]
    elif k in ('mirror', 'repeater', 'fuel') and v: P[k] = fz(v)
    elif k == 'exhaust' and v: P[k] = xz(v)
    elif k in ('plate_f', 'plate_r'): P[k] = r(z_(v))
    elif k == 'antenna' and v is not None: P[k] = r(f_(v))
    elif k == 'washers': P[k] = [r(f_(f)) for f in v]
    elif k == 'rails' and v: P[k] = (r(f_(v[0])), v[1], r(f_(v[2])), v[3])
    elif k == 'spoiler' and v: P[k] = (r(f_(v[0])), r(z_(v[1])), r(x_(v[2])), v[3])
    else: P[k] = v
P.update(W=W, F0=r(F0), FN=r(FN), AF=r(AF), AR=r(AR))
for k in ('R', 'TW'):
    if k in kv: P[k] = float(kv[k])
if 'name' in kv: P['name'] = kv['name']
order = ['name', 'emblem', 'W', 'F0', 'FN', 'AF', 'AR', 'R', 'TW']
D = {k: P[k] for k in order if k in P}; D.update({k: v for k, v in P.items() if k not in D})
print("PROFILES['%s'] = %s" % (new_id, pprint.pformat(D, width=200, sort_dicts=False)))
