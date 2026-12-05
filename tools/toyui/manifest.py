"""Ferdi's toy look - the interface's one manifest (plain python3).

    python3 tools/toyui/manifest.py

Puts together assets/toyui/ui.json, the only file the game reads for the toy interface's pictures (js/idle4/toyui.js),
from the groups' parts that tools/toyui/pics.py writes (assets/toyui/icons.json, items.json, dishes.json, faces.json)
and the skin's parts (assets/toyui/skin/, tools/toyui/skin.py):
  swap     today's picture's path -> ours (toy.js's pic() serves ours wherever the interface asks for today's); a later
           step adds its pictures to a group (or a new group listed in GROUPS) and runs this again: no code changes
  preload  the skin's parts and what the first screen shows (the top bar, the bottom bar, the quest bar): decoded
           before the boot screen goes
  made     every picture with its size, bytes, what it replaces and what it is
"""
import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'toyui')
GROUPS = ['icons', 'items', 'dishes', 'faces']
# what is decoded before the boot screen goes: every part of the skin (the windows and their pressed buttons too: a
# frame that came in late would draw its window bare for a moment) and the pictures of the first screen
PRELOAD_SKIN = 'all'
# today's pictures that one of ours stands in for besides the ones its group names: the hammer on a ruin's label over the
# scene ("Fix it up!") is the mini games' (fix/), but that label is the main view's: the general hammer there
EXTRA = {'assets/ui4/fix/hammer.webp': 'assets/toyui/icons/hammer.webp'}
PRELOAD = ['assets/ui4/sun.webp', 'assets/ui4/chef.webp', 'assets/ui4/cash.webp', 'assets/ui4/gems.webp',
           'assets/ui4/coin.webp', 'assets/ui4/trophy.webp', 'assets/ui4/mail.webp', 'assets/ui4/calendar.webp',
           'assets/ui4/lock.webp', 'assets/ui4/map.webp', 'assets/ui4/quest.webp', 'assets/ui4/up.webp',
           'assets/ui4/faces/you.webp', 'assets/ui4/faces/guide.webp', 'assets/ui4/faces/marco.webp']


def main():
    swap, made = {}, {}
    for g in GROUPS:
        p = os.path.join(OUT, f'{g}.json')
        if not os.path.exists(p):
            print('no group', g)
            continue
        for name, e in json.load(open(p)).items():
            f = os.path.join(ROOT, e['file'])
            made[f'{g}/{name}'] = {**e, 'bytes': os.path.getsize(f)}
            for r in e.get('replaces', []):
                if r in swap and swap[r] != e['file']:
                    raise SystemExit(f'{r} replaced twice: {swap[r]} and {e["file"]}')
                swap[r] = e['file']
    for r, f in EXTRA.items():
        if os.path.exists(os.path.join(ROOT, f)):
            swap[r] = f
    skin = sorted(os.listdir(os.path.join(OUT, 'skin')))
    for f in skin:
        made[f'skin/{f[:-5]}'] = {'file': f'assets/toyui/skin/{f}', 'bytes': os.path.getsize(os.path.join(OUT, 'skin', f))}
    pre = [f'assets/toyui/skin/{f}' for f in skin] + [swap[p] for p in PRELOAD if p in swap]
    man = {'about': 'Ferdi\'s toy interface (?look=toy): today\'s picture -> ours (tools/toyui/manifest.py)',
           'swap': dict(sorted(swap.items())), 'preload': pre, 'made': made}
    with open(os.path.join(OUT, 'ui.json'), 'w') as fh:
        json.dump(man, fh, indent=1)
        fh.write('\n')
    tot = sum(e['bytes'] for e in made.values())
    print(f'ui.json: {len(swap)} swaps, {len(pre)} preloaded, {len(made)} pictures, {tot / 1024:.0f} KB')


if __name__ == '__main__':
    main()
