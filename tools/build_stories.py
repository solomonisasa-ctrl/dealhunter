# Builds stories.json (the My Story questions) from tools/stories.txt.
#   py tools/build_stories.py            build, and list the most alike pairs so repeats get caught before he sees them
# Each question gets a permanent id, written back into stories.txt. The app remembers which ids he has been asked, so
# never change or reuse an id; to add questions, just add lines without one.
#   # key | Theme name
#   [id] depth question | story opening / story opening        depth: 1 easy, 2 a real story, 3 tender
#   @ word, word | question | story opening / story opening    asked once, only after he has used one of the words
import json, math, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(HERE, 'stories.txt'), os.path.join(HERE, '..', 'stories.json')
LIMIT = 0.55   # pairs at least this alike stop the build (below that they only share a word)

lines = open(SRC, encoding='utf-8').read().split('\n')
used = set(re.findall(r'^\[([a-z0-9]+-\d+)\]', '\n'.join(lines), re.M))

def new_id(key):
    n = 1
    while f'{key}-{n}' in used: n += 1
    used.add(f'{key}-{n}')
    return f'{key}-{n}'

themes, follow, out, theme, problems = [], [], [], None, []
seen_ids = set()
for ln, line in enumerate(lines, 1):
    s = line.strip()
    m = re.match(r'^\[([a-z0-9]+-\d+)\]\s*(.*)$', s)
    qid, body = (m.group(1), m.group(2)) if m else (None, s)
    if not s or s == '# @followups':
        out.append(line); continue
    if s.startswith('#'):
        key, name = [x.strip() for x in s[1:].split('|')]
        theme = {'key': key, 'name': name, 'q': []}; themes.append(theme)
        out.append(line); continue
    parts = [x.strip() for x in body.split('|')]
    starts = [x.strip() for x in parts[-1].split(' / ')]
    if body.startswith('@'):
        words = [w.strip() for w in parts[0][1:].split(',')]
        qid = qid or new_id('follow')
        follow.append([qid, words, parts[1], starts])
    else:
        dm = re.match(r'^([123]) (.+)$', parts[0])
        if not dm or len(parts) != 2: problems.append(f'line {ln}: {s}'); continue
        qid = qid or new_id(theme['key'])
        theme['q'].append([qid, int(dm.group(1)), dm.group(2), starts])
    if qid in seen_ids: problems.append(f'line {ln}: id {qid} used twice')
    seen_ids.add(qid)
    if not 1 <= len(starts) <= 3 or any(len(x.split()) > 9 for x in starts): problems.append(f'line {ln}: story openings {starts}')
    out.append(f'[{qid}] {body}')

STOP = set('a an the of to in on at and or but for with from by you your yours i me my we us our he she him her his hers they them their it its is are was were be been do did does done have has had what which who whom whose when where why how that this than then so if as not no never ever any anyone all one two there here would could should can will about into out up down off over just too very more most much only even still tell time wrote'.split())
def toks(q):
    r = []
    for w in re.findall(r"[a-z']+", q.lower()):
        if w in STOP: continue
        w = re.sub(r"('s|ing|ed|es|s)$", '', w) if len(w) > 4 else w
        r.append(w)
    return r
allq = [(q[0], q[2]) for t in themes for q in t['q']] + [(f[0], f[2].split('. ', 1)[1]) for f in follow]
bags = [Counter(toks(q)) for _, q in allq]
df = Counter(w for b in bags for w in b)
N = len(allq)
vecs = []
for b in bags:
    v = {w: c * math.log(N / df[w]) for w, c in b.items()}
    n = math.sqrt(sum(x * x for x in v.values())) or 1
    vecs.append({w: x / n for w, x in v.items()})
pairs = []
for i in range(N):
    for j in range(i + 1, N):
        a, b = (vecs[i], vecs[j]) if len(vecs[i]) < len(vecs[j]) else (vecs[j], vecs[i])
        s = sum(x * b.get(w, 0) for w, x in a.items())
        if s > 0.3: pairs.append((s, i, j))
pairs.sort(reverse=True)
for s, i, j in pairs[:int(sys.argv[1]) if len(sys.argv) > 1 else 30]:
    print(f'{s:.2f}  {allq[i][0]}: {allq[i][1]}\n      {allq[j][0]}: {allq[j][1]}')
same = [p for p in pairs if p[0] >= LIMIT]
if same: problems.append(f'{len(same)} pairs are too alike (at or above {LIMIT})')

depth = Counter(q[1] for t in themes for q in t['q'])
print(f'\n{sum(depth.values())} questions in {len(themes)} themes (easy {depth[1]}, stories {depth[2]}, tender {depth[3]}), {len(follow)} follow-ups')
if problems:
    print('NOT BUILT:'); [print(' ', p) for p in problems]; sys.exit(1)
open(SRC, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
# How people talk about the past, so word suggestions fit a story (tools/story_corpus.txt, one sentence per line)
talk = [l.strip() for l in open(os.path.join(HERE, 'story_corpus.txt'), encoding='utf-8') if l.strip()]
json.dump({'themes': themes, 'follow': follow, 'talk': talk}, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print('Built', os.path.getsize(OUT), 'bytes')
