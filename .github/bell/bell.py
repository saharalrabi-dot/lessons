"""منبّه الحصص: يرسل رسالة تلقرام عند بداية كل حصة (الفصل + وقت النهاية).

يعمل من GitHub Actions مرتين يوميًا (صباحًا ونهارًا)، وينتظر حتى موعد كل تنبيه ثم يرسله.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

RIYADH = dt.timezone(dt.timedelta(hours=3))
TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID") or "561305444"

FREE = "ما عندك حصة (فراغ)"


def cls(name):
    return f"فصلك: {name}"


# python weekday(): Mon=0 ... Sun=6
SUN, MON, TUE, WED, THU = 6, 0, 1, 2, 3

# (الوقت, النص) لكل يوم
SCHEDULE = {
    SUN: [
        ("06:45", "🔔 الطابور الصباحي"),
        ("07:00", f"🔔 بدأت الحصة الأولى | {cls('ثالث ثانوي 2')} | تنتهي 7:40"),
        ("07:40", f"🔔 بدأت الحصة الثانية | {FREE} | تنتهي 8:20"),
        ("08:20", "🔔 بدأت الفسحة | تنتهي 8:45"),
        ("08:45", f"🔔 بدأت الحصة الثالثة | {cls('أول ثانوي 3')} | تنتهي 9:30"),
        ("09:30", f"🔔 بدأت الحصة الرابعة | {cls('ثالث ثانوي 4')} | تنتهي 10:10"),
        ("10:10", f"🔔 بدأت الحصة الخامسة | {cls('أول ثانوي 4')} | تنتهي 10:50"),
        ("10:50", f"🔔 بدأت الحصة السادسة | {FREE} | تنتهي 11:40"),
        ("11:40", f"🔔 بدأت الحصة السابعة | {FREE} | تنتهي 12:20"),
        ("12:20", "🔔 انتهى اليوم الدراسي 👋"),
    ],
    MON: [
        ("06:45", "🔔 الطابور الصباحي"),
        ("07:00", f"🔔 بدأت الحصة الأولى | {cls('أول ثانوي 1')} | تنتهي 7:40"),
        ("07:40", f"🔔 بدأت الحصة الثانية | {cls('أول ثانوي 4')} | تنتهي 8:20"),
        ("08:20", "🔔 بدأت الفسحة | تنتهي 8:45"),
        ("08:45", f"🔔 بدأت الحصة الثالثة | {FREE} | تنتهي 9:30"),
        ("09:30", f"🔔 بدأت الحصة الرابعة | {cls('ثالث ثانوي 3')} | تنتهي 10:10"),
        ("10:10", f"🔔 بدأت الحصة الخامسة | {cls('أول ثانوي 2')} | تنتهي 10:50"),
        ("10:50", f"🔔 بدأت الحصة السادسة | {FREE} | تنتهي 11:40"),
        ("11:40", f"🔔 بدأت الحصة السابعة | {FREE} | تنتهي 12:20"),
        ("12:20", "🔔 انتهى اليوم الدراسي 👋"),
    ],
    TUE: [
        ("07:00", f"🔔 بدأت الحصة الأولى | {cls('أول ثانوي 1')} | تنتهي 7:45"),
        ("07:45", f"🔔 بدأت الحصة الثانية | {cls('أول ثانوي 4')} | تنتهي 8:40"),
        ("08:40", "🔔 بدأت الفسحة | تنتهي 9:10"),
        ("09:10", f"🔔 بدأت الحصة الثالثة | {cls('ثالث ثانوي 3')} | تنتهي 10:00"),
        ("10:00", f"🔔 بدأت الحصة الرابعة | {FREE} | تنتهي 10:50"),
        ("10:50", f"🔔 بدأت الحصة الخامسة | {FREE} | تنتهي 11:40"),
        ("11:40", f"🔔 بدأت الحصة السادسة | {cls('أول ثانوي 2')} | تنتهي 12:25"),
        ("12:25", "🔔 انتهى اليوم الدراسي 👋"),
    ],
    WED: [
        ("07:00", f"🔔 بدأت الحصة الأولى | {FREE} | تنتهي 7:45"),
        ("07:45", f"🔔 بدأت الحصة الثانية | {cls('ثالث ثانوي 4')} | تنتهي 8:40"),
        ("08:40", "🔔 بدأت الفسحة | تنتهي 9:10"),
        ("09:10", f"🔔 بدأت الحصة الثالثة | {cls('ثالث ثانوي 1')} | تنتهي 10:00"),
        ("10:00", f"🔔 بدأت الحصة الرابعة | {cls('أول ثانوي 1')} | تنتهي 10:50"),
        ("10:50", f"🔔 بدأت الحصة الخامسة | {cls('أول ثانوي 3')} | تنتهي 11:40"),
        ("11:40", f"🔔 بدأت الحصة السادسة | {FREE} | تنتهي 12:25"),
        ("12:25", "🔔 انتهى اليوم الدراسي 👋"),
    ],
    THU: [
        ("06:45", "🔔 الطابور الصباحي"),
        ("07:00", f"🔔 بدأت الحصة الأولى | {FREE} | تنتهي 7:40"),
        ("07:40", f"🔔 بدأت الحصة الثانية | {cls('أول ثانوي 3')} | تنتهي 8:20"),
        ("08:20", "🔔 بدأت الفسحة | تنتهي 8:45"),
        ("08:45", f"🔔 بدأت الحصة الثالثة | {FREE} | تنتهي 9:30"),
        ("09:30", f"🔔 بدأت الحصة الرابعة | {cls('أول ثانوي 2')} | تنتهي 10:10"),
        ("10:10", f"🔔 بدأت الحصة الخامسة | {cls('ثالث ثانوي 1')} | تنتهي 10:50"),
        ("10:50", f"🔔 بدأت الحصة السادسة | {cls('ثالث ثانوي 2')} | تنتهي 11:40"),
        ("11:40", f"🔔 بدأت الحصة السابعة | {FREE} | تنتهي 12:20"),
        ("12:20", "🔔 انتهى اليوم الدراسي 👋"),
    ],
}

# نافذتا التشغيل: الصباحية تغطي حتى 10:05، والنهارية من 10:05
WINDOWS = {"morning": ("00:00", "10:05"), "midday": ("10:05", "23:59")}
LATE_LIMIT = dt.timedelta(minutes=4)  # لا يُرسل تنبيه فات وقته بأكثر من 4 دقائق


def with_next(events, i):
    """يضيف للرسالة الحصة القادمة التي فيها فصل (تُتخطّى الفراغ والفسحة)."""
    import re
    text = events[i][1]
    for hhmm, t in events[i + 1:]:
        m = re.search(r"بدأت (الحصة \S+) \| فصلك: ([^|]+?) \|", t)
        if m:
            h, mi = hhmm.split(":")
            return f"{text}\n⏭️ حصتك القادمة: {m.group(1)} {int(h)}:{mi} — {m.group(2)}"
    if "انتهى اليوم" in text:
        return text
    return f"{text}\n⏭️ لا حصص لك بعدها اليوم"


def send(text):
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": text}).encode()
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, data=data, timeout=20) as r:
                print("sent:", json.load(r).get("ok"), text)
                return
        except Exception as e:  # noqa: BLE001
            print("send failed, retrying:", e)
            time.sleep(5)


def already_done(mode):
    """True إذا سبق تشغيل آخر لنفس الفترة اليوم (لمنع تكرار الرسائل)."""
    repo, run_id, gh = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_RUN_ID"), os.environ.get("GITHUB_TOKEN")
    if not (repo and run_id and gh):
        return False
    today = dt.datetime.now(RIYADH).date().isoformat()
    url = f"https://api.github.com/repos/{repo}/actions/runs?per_page=100&created=%3E%3D{today}T00:00:00%2B03:00"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {gh}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            runs = json.load(r)["workflow_runs"]
    except Exception as e:  # noqa: BLE001
        print("could not check other runs:", e)
        return False
    me = next((x for x in runs if str(x["id"]) == run_id), None)
    for x in runs:
        if str(x["id"]) == run_id or x.get("display_title") != f"bell-{mode}":
            continue
        earlier = me is None or x["created_at"] <= me["created_at"]
        if earlier and (x["status"] != "completed" or x["conclusion"] == "success"):
            print("another run already handles this window:", x["id"])
            return True
    return False


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "morning"
    if mode in WINDOWS and already_done(mode):
        return
    if mode == "test":
        send("✅ منبّه الحصص يعمل! ستصلك الإشعارات في مواعيد الحصص من الأحد إلى الخميس.")
        return
    now = dt.datetime.now(RIYADH)
    lo, hi = WINDOWS[mode]
    events = SCHEDULE.get(now.weekday(), [])
    for i, (hhmm, _) in enumerate(events):
        text = with_next(events, i)
        if not (lo <= hhmm < hi):
            continue
        h, m = map(int, hhmm.split(":"))
        at = now.replace(hour=h, minute=m, second=0, microsecond=0)
        wait = (at - dt.datetime.now(RIYADH)).total_seconds()
        if wait > 0:
            print(f"waiting {int(wait)}s for {hhmm}")
            time.sleep(wait)
        elif -wait > LATE_LIMIT.total_seconds():
            print("skipped (too late):", hhmm)
            continue
        send(text)


if __name__ == "__main__":
    main()
