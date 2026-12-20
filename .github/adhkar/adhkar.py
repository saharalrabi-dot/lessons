"""بوت الأذكار: يرسل ذكرًا على تلقرام كل 20 دقيقة بالتناوب، ومع رأس كل ساعة صورة أذكار.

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
TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID") or "561305444"
HERE = os.path.dirname(os.path.abspath(__file__))

EVERY_MIN = 20  # كل كم دقيقة

# الأذكار بالتناوب
ADHKAR = [
    "اللهم صلِّ وسلِّم على نبينا محمد ﷺ",
    "ربنا آتنا في الدنيا حسنة، وفي الآخرة حسنة، وقنا عذاب النار",
]

# الصور (تُرسل بالتناوب مع رأس كل ساعة، والذكر مكتوب تحتها)
IMAGES = ["img/1.jpg", "img/2.jpg", "img/3.jpg"]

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


def remind(when):
    slot = (when.hour * 60 + when.minute) // EVERY_MIN
    text = "📿 " + ADHKAR[slot % len(ADHKAR)]
    if when.minute == 0:  # رأس الساعة: صورة + الذكر
        img = IMAGES[(slot // 3) % len(IMAGES)]
        post("sendPhoto", {"chat_id": CHAT_ID, "caption": text}, {"photo": os.path.join(HERE, img)})
    else:
        post("sendMessage", {"chat_id": CHAT_ID, "text": text})


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "run"
    now = dt.datetime.now(RIYADH)
    if mode == "test":
        post("sendMessage", {"chat_id": CHAT_ID, "text": "✅ بوت الأذكار يعمل! سيذكّرك كل 20 دقيقة من 5 الفجر إلى 11 الليل."})
        remind(now.replace(minute=0))
        remind(now.replace(minute=20))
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
