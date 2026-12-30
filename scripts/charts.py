"""Public profile charts. Store daily totals and rating points only."""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
import re
import time
from update_profile import ROOT, CF, LC, AC, CC, get_json, fetch

OUT = ROOT / "assets"
DAY = timedelta(days=1)
COLORS = {"Codeforces": "#63baff", "LeetCode": "#ffbc55",
          "CodeChef": "#fc9991", "AtCoder": "#a69bff"}


def utc(ts):
    return datetime.fromtimestamp(int(ts), timezone.utc).date()


def leetcode(today):
    fields = " ".join(f"y{y}:userCalendar(year:{y}){{submissionCalendar}}"
                      for y in (today.year-1, today.year))
    query = '''query($name:String!) {
      userContestRankingHistory(username:$name){attended rating contest{startTime}}
      matchedUser(username:$name){FIELDS}
    }'''.replace("FIELDS", fields)
    data = get_json("https://leetcode.com/graphql/",
                    {"query": query, "variables": {"name": LC}},
                    {"Referer": f"https://leetcode.com/u/{LC}/", "Origin": "https://leetcode.com"})
    if data.get("errors"):
        raise ValueError("Incomplete calendar")
    data = data["data"]
    ratings = [(utc(r["contest"]["startTime"]), round(r["rating"]))
               for r in data["userContestRankingHistory"] if r["attended"]]
    days = {}
    for year in data["matchedUser"].values():
        days.update({utc(k): v for k, v in json.loads(year["submissionCalendar"]).items()})
    return ratings, days


def codeforces(today):
    base = "https://codeforces.com/api/user."
    ratings = [(utc(r["ratingUpdateTimeSeconds"]), r["newRating"])
               for r in get_json(base+"rating?handle="+CF)["result"]]
    time.sleep(3)
    rows = get_json(base+"status?handle="+CF)["result"]
    return ratings, Counter(utc(r["creationTimeSeconds"]) for r in rows)


def codechef(today):
    raw = fetch("https://www.codechef.com/users/"+CC)
    marker = re.search(r"\ball_rating\s*=\s*", raw)
    if not marker:
        raise ValueError("Rating history missing")
    rows, _ = json.JSONDecoder().raw_decode(raw[marker.end():])
    return [(date(int(r["getyear"]), int(r["getmonth"]), int(r["getday"])),
             int(r["rating"])) for r in rows], None


def atcoder(today):
    rows = get_json(f"https://atcoder.jp/users/{AC}/history/json")
    return [(datetime.fromisoformat(r["EndTime"]).date(), r["NewRating"])
            for r in rows if r["IsRated"]], None


def text(x,y,label,size=13,fill="#aabbd1",bold=400,anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" '
            f'font-weight="{bold}" text-anchor="{anchor}">{label}</text>')


def svg(w,h,content):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" font-family="DejaVu Sans,Arial,sans-serif">'
            '<rect width="100%" height="100%" rx="16" fill="#101827"/>'
            + content + '</svg>\n')


def chart(name, rows):
    color = COLORS[name]
    values = [v for _, v in rows]
    low, high = min(values), max(values)
    pts = [(22+376*i/max(1,len(rows)-1), 154-68*(v-low)/max(1,high-low))
           for i,v in enumerate(values)]
    path = "M"+" L".join(f"{x:.1f},{y:.1f}" for x,y in pts)
    body = text(22,30,name,18,color,700)+text(398,30,f"{len(rows)} rated contests",13,anchor="end")
    body += text(22,64,f"{values[-1]:,}",26,"white",700)+text(398,62,f"Peak  {high:,}",15,anchor="end")
    for y in (86,120,154):
        body += f'<path d="M22 {y}H398" stroke="#25334a"/>'
    body += f'<path d="{path} L{pts[-1][0]} 162 H22 Z" fill="{color}" opacity=".10"/>'
    body += f'<path d="{path}" stroke="{color}" stroke-width="2.6" fill="none" stroke-linejoin="round"/>'
    for i,(x,y) in enumerate(pts):
        d,v = rows[i]
        body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4 if i==len(rows)-1 else 2.3}" fill="{color}"><title>{d} / {v}</title></circle>'
    return svg(420,202,body+text(22,186,str(rows[0][0]))+text(398,186,str(rows[-1][0]),anchor="end"))


def streaks(days,today):
    best = run = 0
    for i in reversed(range(365)):
        d = today-i*DAY
        if days.get(d,0):
            run += 1
        elif d != today:
            run = 0
        best = max(best,run)
    return run,best


def calendar(name,days,today):
    color = COLORS[name]
    start = today-364*DAY
    run,best = streaks(days,today)
    monthly = sum(n for d,n in days.items() if d.month==today.month and d.year==today.year)
    body = text(24,32,name,19,color,700)+text(818,31,f"365 days ending {today} UTC",14,anchor="end")
    for i,(key,val) in enumerate([("Current streak",run),("Best streak",best),("Active days",len(days)),
                                  ("Today",days.get(today,0)),(today.strftime("%b submissions"),monthly)]):
        x = 24+164*i
        body += text(x,60,key,14)+text(x,86,f"{val:,}",22,"white",700)
    for i in range(365):
        d = start+i*DAY
        x = 24+15*((i+start.weekday())//7)
        y = 122+15*d.weekday()
        if d.day==1 and x<790:
            body += text(x,113,d.strftime("%b"),12)
        n = days.get(d,0)
        alpha = 1 if not n or n>=10 else .72 if n>=5 else .49 if n>=2 else .28
        fill = color if n else "#243147"
        body += f'<rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="{fill}" opacity="{alpha}"><title>{d} / {n}</title></rect>'
    return svg(842,246,body)


def main():
    OUT.mkdir(exist_ok=True)
    today = datetime.now(timezone.utc).date()
    for name,source in zip(COLORS,(codeforces,leetcode,codechef,atcoder)):
        try:
            rows,days = source(today)
            rows = sorted(rows,key=lambda r:r[0])
            if not rows:
                raise ValueError("No contest data")
            files = {"rating": chart(name,rows)}
            if days is not None:
                if not days:
                    raise ValueError("No activity data")
                days = {d:v for d,v in days.items() if today-364*DAY<=d<=today and v>0}
                files["activity"] = calendar(name,days,today)
            for kind,content in files.items():
                (OUT/f"{name.lower()}-{kind}.svg").write_text(content,encoding="utf8")
            print(name,len(rows),rows[-1],streaks(days,today) if days else "")
        except Exception as exc:
            print(f"::warning::{name} charts retained ({exc})")
            if not (OUT/f"{name.lower()}-rating.svg").exists():
                raise


if __name__ == "__main__":
    main()
