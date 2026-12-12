#!/usr/bin/env python3
"""نطق عربي طبيعي قبل إرسال النص إلى أصوات مايكروسوفت (طلب المالك 2026-12-12).

قاعدة الوقف: الكلمة التي يُوقف عليها (آخر الجملة، وقبل الفاصلة والنقطة وعلامتي الاستفهام والتعجب والنقطتين)
تُنطق ساكنة الآخر لا بحركة إعراب: «يا حمدانْ» لا «يا حمدانُ».
  • تُحذف حركة الآخر وتنوينه ثم يوضع السكون على الحرف الأخير.
  • تنوين الفتح على ألف (كتابًا) يوقف عليه بالألف: «كتابا».
  • التاء المربوطة يوقف عليها بالهاء الساكنة: «مدرسةٌ» ← «مدرسهْ».
  • حروف المد الأخيرة (ا، و، ي، ى) تبقى كما هي.
  • الأرقام والرموز والكلمات اللاتينية لا تُمس.

waqf(text) يعيد النص جاهزًا للنطق، وcheck(text) يعيد قائمة بالمشكلات (حركة إعراب على كلمة موقوف عليها، رموز تُقرأ خطأ).
VERSION يرفع عند تغيير القواعد، والمولّدات تكتبه في الملفات (ttsv / v) والفاحص يتأكد منه.
"""
import re

VERSION = 2
HARAKAT = 'ًٌٍَُِّْ'
AR = re.compile(r'[ء-ي]')
STOP = '.،,؛;:؟?!…\n'
# كلمة عربية (مع تشكيلها) يليها مسافات اختيارية ثم علامة وقف أو نهاية النص
FINAL = re.compile(r'([ء-يـً-ْٰ]+)(?=[\s»"\')\]]*(?:[' + re.escape(STOP) + r']|$))')

def _pause(w):
    if not AR.search(w): return w
    core = w.rstrip(HARAKAT + 'ـ')
    if len(core) < 2: return w  # حرف مفرد (أ، ب في ترقيم الخيارات) يبقى كما هو
    tail = w[len(core):]
    if core.endswith('ا') and 'ً' in w[-3:]:  # كتابًا ← كتابا (تنوين الفتح قبل الألف أو بعدها)
        return core.replace('ً', '')
    core = core.replace('ًا', 'ا')
    last = core[-1]
    if last in 'اوىي' and not (last in 'وي' and 'ّ' in tail):
        return core
    if last == 'ة':
        return core[:-1] + 'هْ'
    shadda = 'ّ' if 'ّ' in tail else ''
    return core + shadda + 'ْ'

def waqf(text):
    return FINAL.sub(lambda m: _pause(m.group(1)), text)

BADSYM = re.compile(r'_{2,}|…{2,}|\.{3,}|[<>]=?|\|')

def check(text):
    """مشكلات النص المرسل للنطق (بعد waqf يجب أن تكون القائمة فارغة إلا الرموز)."""
    out = []
    for m in FINAL.finditer(text):
        w = m.group(1)
        if AR.search(w) and re.search('[ً-ِ]$', w.rstrip('ّ')):
            out.append(f'حركة إعراب على كلمة موقوف عليها: {w}')
    if BADSYM.search(text): out.append('رمز قد يُقرأ خطأ: ' + BADSYM.search(text).group(0))
    return out

def speakable(text):
    """تنظيف الرموز ثم الوقف: الفراغ «___» يُقرأ «فراغ»، والعلامات الرياضية بكلماتها."""
    t = re.sub(r'_{2,}|…{2,}|\.{4,}', ' فراغ ', text)
    t = t.replace('≤', ' أصغر من أو يساوي ').replace('≥', ' أكبر من أو يساوي ').replace('<', ' أصغر من ').replace('>', ' أكبر من ')
    t = t.replace('|', '، ')
    t = re.sub(r'[﴿﴾«»]', ' ', t)
    t = re.sub(r'[ \t]+', ' ', t).strip()
    return waqf(t)

if __name__ == '__main__':
    import sys
    for s in (sys.argv[1:] or ['يا حمدان', 'السلام عليكم يا أبطال. درسنا اليوم عن أعضاء جسم الإنسان.', 'أحسنتِ يا فاطمة.', 'القلب يضخ الدمَ إلى جميعِ أجزاءِ الجسمِ.', 'رأيت كتابًا جميلًا.', 'هذه مدرسةٌ']):
        print(s, '⟸', waqf(s))
