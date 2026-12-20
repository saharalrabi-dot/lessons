"""بوت الأذكار: يرسل ذكرًا أو دعاءً على تلقرام كل 20 دقيقة بالتناوب.

يعمل من GitHub Actions على فترات (كل فترة تشغيل واحد)، وينتظر حتى موعد كل تذكير ثم يرسله.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid

RIYADH = dt.timezone(dt.timedelta(hours=3))
TOKEN = os.environ.get("ADHKAR_BOT_TOKEN", "")  # توكن بوت الأذكار المستقل (من BotFather)
CHAT_ID = os.environ.get("ADHKAR_CHAT_ID") or "561305444"
HERE = os.path.dirname(os.path.abspath(__file__))

EVERY_MIN = 20  # كل كم دقيقة

# الترتيب يتكرر كل 4 تذكيرات (كل 20 دقيقة):
# الصلاة على النبي ← ذكر قصير ← ربنا آتنا ← دعاء من الأدعية
SALAH = "اللهم صلِّ وسلِّم على نبينا محمد ﷺ"
HASANA = "ربنا آتنا في الدنيا حسنة، وفي الآخرة حسنة، وقنا عذاب النار"

SHORT = ["أستغفر الله", "سبحان الله", "الحمد لله", "لا إله إلا الله", "الله أكبر"]

DUAS = [
    "ربِّ اشرح لي صدري، ويسِّر لي أمري",
    "اللهم إنك عفوٌّ تحب العفو فاعفُ عني",
    "اللهم أعنّي على ذكرك، وشكرك، وحسن عبادتك",
    "لا إله إلا أنت سبحانك إني كنت من الظالمين",
    "لا إله إلا الله وحده لا شريك له، له الملك وله الحمد، وهو على كل شيء قدير",
    "اللهم إني أسألك من فضلك ورحمتك، فإنه لا يملكها إلا أنت",
    "ربِّ لا تذرني فردًا وأنت خير الوارثين",
    "ربِّ أدخلني مُدخل صدق وأخرجني مُخرج صدق، واجعل لي من لدنك سلطانًا نصيرًا",
    "ربِّ اجعلني مقيم الصلاة ومن ذريتي، ربنا وتقبّل دعاء",
    "اللهم يا مقلّب القلوب ثبّت قلوبنا على دينك",
    "اللهم إني ظلمت نفسي ظلمًا كثيرًا، ولا يغفر الذنوب إلا أنت، فاغفر لي مغفرة من عندك وارحمني، إنك أنت الغفور الرحيم",
    "اللهم إني أسألك الهدى، والعفاف، والغنى",
    "ربِّ اغفر لي وتب عليّ، إنك أنت التواب الغفور",
    "اللهم إني أعوذ بك من العجز والكسل، والجبن والهرم والبخل، وأعوذ بك من عذاب القبر، ومن فتنة المحيا والممات",
    "اللهم إني أسألك برحمتك التي وسعت كل شيء أن تغفر لي ذنوبي",
    "اللهم إني أسألك من الخير كله، عاجله وآجله، ما علمت منه وما لم أعلم، وأعوذ بك من الشر كله، عاجله وآجله، ما علمت منه وما لم أعلم",
    "اللهم إني أسألك من خير ما سألك منه عبدك ونبيك محمد ﷺ، وأعوذ بك من شر ما استعاذ بك منه عبدك ونبيك محمد ﷺ",
    "اللهم إني أسألك الجنة وما قرّب إليها من قول أو عمل، وأعوذ بك من النار وما قرّب إليها من قول أو عمل، وأسألك أن تجعل كل قضاء قضيته لي خيرًا",
    "اللهم أسلمت وجهي إليك، وفوّضت أمري إليك، وألجأت ظهري إليك، رغبةً ورهبةً إليك، لا ملجأ ولا منجا منك إلا إليك، آمنت بكتابك الذي أنزلت وبنبيك الذي أرسلت",
    "اللهم إني أسألك موجبات رحمتك، وعزائم مغفرتك، والسلامة من كل إثم، والغنيمة من كل بر، والفوز بالجنة، والنجاة من النار",
    "اللهم إني أعوذ بك من جهد البلاء، ودرك الشقاء، وسوء القضاء، وشماتة الأعداء",
    "اللهم اغفر لي، وارحمني، واهدني، وعافني، وارزقني، واجبرني، وارفعني",
    "اللهم أصلح لي ديني الذي هو عصمة أمري، وأصلح لي دنياي التي فيها معاشي، وأصلح لي آخرتي التي فيها معادي، واجعل الحياة زيادة لي في كل خير، واجعل الموت راحة لي من كل شر",
    "اللهم آتِ نفسي تقواها، وزكّها أنت خير من زكّاها، أنت وليها ومولاها",
    "اللهم إني أعوذ بك من علم لا ينفع، ومن قلب لا يخشع، ومن نفس لا تشبع، ومن دعوة لا يُستجاب لها",
    "اللهم لك أسلمت، وبك آمنت، وعليك توكلت، وإليك أنبت، وبك خاصمت، وإليك حاكمت، فاغفر لي ما قدّمت وما أخّرت، وما أسررت وما أعلنت، أنت المقدّم وأنت المؤخّر، لا إله إلا أنت، ولا حول ولا قوة إلا بالله",
]

# فترات التشغيل اليومية بتوقيت الرياض (من 5 الفجر إلى 11 الليل)
# كل فترة أقل من 6 ساعات (حد GitHub لمدة التشغيل الواحد)
WINDOWS = [("05:00", "10:00"), ("10:00", "15:00"), ("15:00", "20:00"), ("20:00", "23:01")]
LATE_LIMIT = dt.timedelta(minutes=4)  # لا يُرسل تذكير فات وقته بأكثر من 4 دقائق


def at(day, hhmm):
    h, m = map(int, hhmm.split(":"))
    return day.replace(hour=h, minute=m, second=0, microsecond=0)


def post(method, data, files=None):
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    if files:
        boundary = uuid.uuid4().hex
        body = b""
        for k, v in data.items():
            body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, path in files.items():
            with open(path, "rb") as f:
                content = f.read()
            body += (f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; '
                     f'filename="{os.path.basename(path)}"\r\nContent-Type: image/jpeg\r\n\r\n').encode()
            body += content + b"\r\n"
        body += f"--{boundary}--\r\n".encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    else:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode())
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                print("sent:", json.load(r).get("ok"), method)
                return
        except Exception as e:  # noqa: BLE001
            print("send failed, retrying:", e)
            time.sleep(5)


def pick(when):
    slot = (when.hour * 60 + when.minute) // EVERY_MIN
    kind, n = slot % 4, slot // 4
    if kind == 0:
        return SALAH
    if kind == 1:
        return SHORT[n % len(SHORT)]
    if kind == 2:
        return HASANA
    day = when.toordinal() * 18  # حتى لا تبدأ الأدعية من نفس الدعاء كل يوم
    return DUAS[(day + n) % len(DUAS)]


def remind(when):
    post("sendMessage", {"chat_id": CHAT_ID, "text": "📿 " + pick(when)})


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "run"
    if not TOKEN:
        print("لم يُضف توكن بوت الأذكار بعد (ADHKAR_BOT_TOKEN)")
        return
    now = dt.datetime.now(RIYADH)
    if mode == "test":
        post("sendMessage", {"chat_id": CHAT_ID, "text": "✅ بوت الأذكار يعمل! سيذكّرك كل 20 دقيقة من 5 الفجر إلى 11 الليل."})
        for i in range(4):
            remind(now.replace(hour=6, minute=0) + dt.timedelta(minutes=20 * i))
        return
    # الفترة الحالية، أو القادمة إن كانت تبدأ خلال ساعة
    window = next(((lo, hi) for lo, hi in WINDOWS
                   if at(now, lo) - dt.timedelta(hours=1) <= now < at(now, hi)), None)
    if not window:
        print("outside reminder hours")
        return
    lo, hi = at(now, window[0]), at(now, window[1])
    t = lo
    while t < hi:
        wait = (t - dt.datetime.now(RIYADH)).total_seconds()
        if wait > 0:
            print(f"waiting {int(wait)}s for {t:%H:%M}")
            time.sleep(wait)
            remind(t)
        elif -wait <= LATE_LIMIT.total_seconds():
            remind(t)
        t += dt.timedelta(minutes=EVERY_MIN)


if __name__ == "__main__":
    main()
