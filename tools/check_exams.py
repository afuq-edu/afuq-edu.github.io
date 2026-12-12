#!/usr/bin/env python3
"""فاحص تطبيق «أفق: امتحانات الفصل الأول» (exams/) — طلب المالك 2026-12-12: «يجب أن تعمل محرك فاحص لكل شيء».

يفحص قبل كل نشر (build.py يشغّله ويوقف البناء عند وجود خطأ):
  • بنك الأسئلة (bank.json) والامتحانات (exams/src/*.json):
      خيارات مدموجة («['…', '…']» أو خيار «0» وحده)، فارغة، مكررة، أقل من خيارين؛ مفتاح خارج الخيارات؛
      رموز مقارنة أو رياضيات ضائعة (مسافتان بين رمزين، «س ٢» بلا علامة)، بقايا HTML؛
      صياغة تعتمد على الكتاب أو الحصة (في الشكل/الصورة، السؤال السابق، تجربة <اسم>، ص٣٩، الاستقصاء ٤-٢ …)؛
      صواب/خطأ يناقض شرحه؛ عمليات حسابية بسيطة «أ + ب =» مفتاحها خطأ؛ السؤال نفسه بمفتاحين مختلفين في الدرس.
  • ملفات الامتحانات: الصور والتسجيلات المذكورة موجودة؛ تسجيلات حمدان (tts) موجودة في مستودع more.
  • المشاهد: لكل مشهد في scenes.json ملفه، وصوته في more، وأزمنة بعدد الجمل، ومتحدثون معروفون.
  • النطق (tools/ar_speech.py): كل تسجيل مولَّد بقواعد الوقف الحالية (سكون آخر الكلمة الموقوف عليها: «يا حمدانْ»)، ولا حركة إعراب
    على كلمة موقوف عليها ولا رموز تُقرأ خطأ في نص المشاهد.
  • الفيديوهات: معرّفات يوتيوب صحيحة وغير مكررة (فحص أن الفيديو حي يتم من المتصفح، الحاوية لا تصل يوتيوب).

الاستعمال:
  python3 tools/check_exams.py [--bank /tmp/work/bank.json] [--src /tmp/work/exams/src] [--more /home/user/more] [-v]
الخروج 1 عند وجود أخطاء (errors)، والتنبيهات (warnings) لا توقف.
"""
import json, re, os, sys, glob, argparse, ast, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ar_speech

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, 'exams')
ap = argparse.ArgumentParser()
ap.add_argument('--bank', default='/tmp/work/bank.json')
ap.add_argument('--src', default='/tmp/work/exams/src')
ap.add_argument('--more', default='/home/user/more')
ap.add_argument('-v', action='store_true')
A = ap.parse_args()

ERR = collections.defaultdict(list); WARN = collections.defaultdict(list)
def err(kind, where, q): ERR[kind].append((where, q))
def warn(kind, where, q): WARN[kind].append((where, q))

AD = '٠١٢٣٤٥٦٧٨٩'
def num(s):
    s = str(s).strip().translate(str.maketrans(AD, '0123456789')).replace('٫', '.').replace('⁻', '-').replace('−', '-').replace(',', '.').replace(' ', '').replace(' ', '')
    try: return float(s)
    except: return None

TFS = {'صواب', 'خطأ', 'صح', 'True', 'False', 'صحيحة', 'خاطئة'}
LOST = re.compile(r'[ء-يa-zA-Z0-9٠-٩²)]\s{2,}[ء-يa-zA-Z0-9٠-٩(⁻−\-]')
VARNUM = re.compile(r'^([سصكمن]) ([⁻−-]?[0-9٠-٩½⅓⅔¼/]+)$')
HTML = re.compile(r'</?[a-zA-Z][^>]*>|&(nbsp|amp|lt|gt|quot);')
BOOK = re.compile(r'(في|من|انظر|لاحظ|تأمل) (الشكل|الصورة)(?=\s*([:؟.،]|$|نفسه|المجاور|الآتي|السابق|يساوي|أعلاه|التالي))|الشكل المجاور|الصورة المجاورة|الشكل الآتي|الصورة الآتية|'
                  r'السؤال السابق|المثال السابق|التمرين السابق|الجدول السابق|المسألة السابقة|'
                  r'(تجربة|استقصاء|نبات|قصة) (سعيد|محمد|راشد|عمر|عبدالله|أحمد|علي|خالد|سالم|مريم|فاطمة)(?=[\s:؟.،]|$)|'
                  r'(الاستقصاء|الجدول|النشاط|نشاط|الشكل|تمرين) [0-9٠-٩]+\s*[-–]\s*[0-9٠-٩]+|'
                  r'صفحة\s*[0-9٠-٩]+|\(\s*ص\s*\.?\s*[0-9٠-٩]+\s*\)|(?<![\u0621-\u064A])ص\.\s*[0-9٠-٩]+|في الكتاب(?![\u0621-\u064A])(?! المعروض)|كتاب الطالب|كتاب النشاط|ورقة العمل')
OKW = ['الرأي في الكتاب', 'قصة مريم الصّناع', 'جزء ثابت من الشكل']  # عبارات عامة مقبولة
OPS = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '−': lambda a, b: a - b, '×': lambda a, b: a * b, '*': lambda a, b: a * b, '÷': lambda a, b: a / b if b else None, '/': lambda a, b: a / b if b else None}
ARITH = re.compile(r'^\s*(?:احسب|ناتج|قيمة)?\s*:?\s*([0-9٠-٩][0-9٠-٩٫.,]*)\s*([+\-−×÷*/])\s*([0-9٠-٩][0-9٠-٩٫.,]*)\s*=\s*(?:\?|؟|_+|…)?\s*$')

def check_q(q, where, subj, kind):
    o = q.get('o'); a = q.get('a'); t = str(q.get('q', ''))
    if not isinstance(o, list) or len(o) < 2: return err('أقل من خيارين', where, t)
    so = [str(x) for x in o]
    if any(x.startswith("['") or x.startswith('["') for x in so) or (len(so) == 2 and so[1].strip() == '0' and len(so[0]) > 20):
        err('خيارات مدموجة في خيار واحد', where, t)
    if any(not x.strip() for x in so): err('خيار فارغ', where, t)
    if len({x.strip() for x in so}) < len(so): err('خيارات مكررة', where, t)
    if not isinstance(a, int) or not 0 <= a < len(o): err('المفتاح خارج الخيارات', where, t)
    full = t + ' | ' + ' | '.join(so)
    if LOST.search(full) or any(VARNUM.match(x) for x in so): err('رمز مقارنة أو رياضيات ناقص', where, full[:160])
    if HTML.search(full): err('بقايا HTML', where, full[:160])
    if kind == 'bank' and BOOK.search(t) and not any(w in t for w in OKW): err('صياغة تعتمد على الكتاب أو الحصة', where, t)
    elif kind == 'exam' and not q.get('img') and BOOK.search(t) and not re.search(r'(ص|صفحة)\s*[0-9٠-٩]', t) and 'السابق' in t: warn('امتحان: إحالة', where, t)
    ex = str(q.get('ex') or '')
    if isinstance(a, int) and 0 <= a < len(o) and set(so) <= TFS and ex:
        if re.match(r'^\s*(العبارة )?(خطأ|خاطئة)', ex) and so[a] in ('صواب', 'صح', 'صحيحة'): err('صواب/خطأ يناقض الشرح', where, t)
        if re.match(r'^\s*(العبارة )?(صواب|صحيحة)', ex) and so[a] in ('خطأ', 'خاطئة'): err('صواب/خطأ يناقض الشرح', where, t)
    m = ARITH.match(t)
    if m and isinstance(a, int) and 0 <= a < len(o):
        x, op, y = num(m.group(1)), m.group(2), num(m.group(3))
        if x is not None and y is not None:
            r = OPS[op](x, y); k = num(so[a])
            if r is not None and k is not None and abs(r - k) > 1e-6 * max(1, abs(r)):
                err('عملية حسابية مفتاحها خطأ', where, f'{t} ⟸ المفتاح {so[a]} والصحيح {r:g}')

# ---------- البنك ----------
nq = 0
if os.path.exists(A.bank):
    bank = json.load(open(A.bank))
    for k, L in bank.items():
        s = k.split('/')[1]
        if s in ('it', 'arts'): continue
        for l in L:
            seen = {}
            for i, q in enumerate(l['q']):
                nq += 1; w = f"بنك {k} «{l['title']}» س{i+1}"
                check_q(q, w, s, 'bank')
                try:
                    key = (q['q'].strip(), tuple(sorted(map(str, q['o']))))
                    ans = str(q['o'][q['a']])
                    if key in seen and seen[key] != ans: err('السؤال نفسه بمفتاحين مختلفين', w, q['q'])
                    seen[key] = ans
                except Exception: pass
else:
    warn('ملف البنك غير موجود', A.bank, '')

# ---------- الامتحانات ----------
ne = 0
for f in sorted(glob.glob(os.path.join(A.src, '*.json'))):
    e = json.load(open(f)); ne += 1; s = e.get('subject', '')
    for si, sec in enumerate(e.get('sections', [])):
        for fld in ('img', 'audio'):
            v = sec.get(fld)
            for p in (v if isinstance(v, list) else [v] if v else []):
                if not re.match(r'^https?:', p) and not os.path.exists(os.path.join(EX, 'media', p)) and not os.path.exists(os.path.join(EX, p)):
                    err('ملف وسائط مفقود', f"امتحان {e['id']} ق{si+1}", p)
        for qi, q in enumerate(sec.get('q', [])):
            w = f"امتحان {e['id']} ق{si+1} س{qi+1}"; nq += 1
            check_q(q, w, s, 'exam')
            for fld in ('img',):
                if q.get(fld) and not re.match(r'^https?:', q[fld]) and not os.path.exists(os.path.join(EX, 'media', q[fld])):
                    err('ملف وسائط مفقود', w, q[fld])
            tts = q.get('tts')
            if tts and os.path.isdir(A.more):
                p = os.path.join(A.more, tts.split('/more/', 1)[-1])
                if not os.path.exists(p): err('تسجيل حمدان مفقود', w, tts)
            elif not tts: warn('سؤال امتحان بلا تسجيل حمدان', w, q.get('q', ''))
            if tts and q.get('ttsv') != ar_speech.VERSION: err('تسجيل امتحان بلا قواعد الوقف الحالية (أعد توليده)', w, q.get('q', ''))

# ---------- المشاهد ----------
ns = 0
sp = os.path.join(EX, 'data', 'scenes.json')
if os.path.exists(sp):
    for gs, L in json.load(open(sp)).items():
        for x in L:
            ns += 1; f = os.path.join(EX, 'data', 'scenes', x['k'] + '.json')
            if not os.path.exists(f): err('ملف مشهد مفقود', gs, x['k']); continue
            d = json.load(open(f))
            if len(d.get('t', [])) != len(d.get('lines', [])): err('أزمنة المشهد لا تطابق جمله', x['k'], '')
            bad = {l[0] for l in d['lines']} - set('THMFN')
            if bad: err('متحدث غير معروف في مشهد', x['k'], str(bad))
            if any(not str(l[1]).strip() for l in d['lines']): err('جملة فارغة في مشهد', x['k'], '')
            if d.get('v') != ar_speech.VERSION: err('صوت مشهد بلا قواعد الوقف الحالية (أعد توليده)', x['k'], '')
            for l in d['lines']:
                for p in ar_speech.check(ar_speech.speakable(l[1])): err('نطق: ' + p.split(':')[0], x['k'], l[1][:80])
            if os.path.isdir(A.more):
                p = os.path.join(A.more, d['audio'].split('/more/', 1)[-1])
                if not os.path.exists(p): err('صوت مشهد مفقود', x['k'], d['audio'])

# ---------- الفيديوهات ----------
nv = 0
vp = os.path.join(EX, 'data', 'videos.json')
if os.path.exists(vp):
    ids = collections.Counter()
    for gs, x in json.load(open(vp)).items():
        for v in x.get('ex', []):
            nv += 1; ids[v[0]] += 1
            if not re.match(r'^[A-Za-z0-9_-]{11}$', v[0]): err('معرّف فيديو غير صحيح', gs, v[0])
            if not str(v[1]).strip(): err('فيديو بلا عنوان', gs, v[0])
    for i, n in ids.items():
        if n > 1: warn('فيديو مكرر', i, str(n))

# ---------- التقرير ----------
ne_ = sum(len(v) for v in ERR.values()); nw = sum(len(v) for v in WARN.values())
print(f'فحص أفق: {nq} سؤالًا، {ne} امتحانًا، {ns} مشهدًا، {nv} فيديو ⟸ أخطاء {ne_}، تنبيهات {nw}')
for title, D in (('✗ أخطاء', ERR), ('! تنبيهات', WARN)):
    for k, v in sorted(D.items(), key=lambda x: -len(x[1])):
        print(f'{title} | {k}: {len(v)}')
        for w, q in v[:(len(v) if A.v else 5)]: print('    ', w, '|', str(q)[:200])
sys.exit(1 if ne_ else 0)
