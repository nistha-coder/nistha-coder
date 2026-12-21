"""Refresh the profile README from public data; preserve the last good snapshot."""
import argparse
import datetime as dt
import html
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
STATS = ROOT / "data/stats.json"
README = ROOT / "README.md"
START, END = "<!-- STATS:START -->", "<!-- STATS:END -->"
USER = "nistha-coder"
CF = "Nisthasarawagi"
LC = "NisthaSarawagi"
CC = "nistha_04"
AC = "nisthasarawagi"


def fetch(url, payload=None, headers=None):
    h = {"User-Agent": "nistha-coder-profile-refresh/1.0", "Accept": "application/json, text/html"}
    h.update(headers or {})
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        h["Content-Type"] = "application/json"
    request = Request(url, data=data, headers=h)
    with urlopen(request, timeout=22) as response:
        return response.read().decode("utf-8", errors="replace")


def get_json(url, payload=None, headers=None):
    return json.loads(fetch(url, payload, headers))


def plain(value):
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", value)).split())


def number(text):
    m = re.search(r"\d[\d,]*", text)
    return int(m[0].replace(",", "")) if m else None


def codeforces():
    result = get_json("https://codeforces.com/api/user.info?" + urlencode({"handles": CF}))
    if result.get("status") != "OK" or not result.get("result"):
        raise ValueError("Codeforces returned no user data")
    u = result["result"][0]
    return {"rating": u.get("rating"), "rank": u.get("rank", "Unrated").title(),
            "max_rating": u.get("maxRating"), "max_rank": u.get("maxRank", "Unrated").title()}


def parse_leetcode(result):
    data = result.get("data") or {}
    user = data.get("matchedUser") or {}
    counts = {i["difficulty"].lower(): i["count"] for i in
              (user.get("submitStatsGlobal") or {}).get("acSubmissionNum", [])}
    if "all" not in counts:
        raise ValueError("LeetCode did not return solved counts")
    contest = data.get("userContestRanking") or {}
    return {"solved": counts["all"], "easy": counts.get("easy"), "medium": counts.get("medium"),
            "hard": counts.get("hard"), "global_rank": (user.get("profile") or {}).get("ranking"),
            "contest_rating": round(contest["rating"]) if contest.get("rating") is not None else None,
            "contests": contest.get("attendedContestsCount")}


def leetcode():
    query = """query profile($username:String!) {
      matchedUser(username:$username) { profile { ranking }
        submitStatsGlobal { acSubmissionNum { difficulty count } } }
      userContestRanking(username:$username) { rating attendedContestsCount }
    }"""
    result = get_json("https://leetcode.com/graphql/", {"query": query, "variables": {"username": LC}},
                      {"Referer": f"https://leetcode.com/u/{LC}/", "Origin": "https://leetcode.com"})
    return parse_leetcode(result)


def parse_codechef(raw):
    m = re.search(r'<div\b[^>]*class=["\'][^"\']*\brating-number\b[^"\']*["\'][^>]*>(.*?)</div>', raw, re.I | re.S)
    if not m or number(plain(m[1])) is None:
        raise ValueError("CodeChef rating not found in public profile")
    rating = number(plain(m[1]))
    highest = re.search(r"Highest\s+Rating\s*:?\s*([\d,]+)", plain(raw), re.I)
    thresholds = (1400, 1600, 1800, 2000, 2200, 2500)
    stars = str(1 + sum(rating >= t for t in thresholds)) + "★" if rating > 0 else "Unrated"
    return {"rating": rating, "max_rating": number(highest[1]) if highest else None, "stars": stars}


def codechef():
    return parse_codechef(fetch(f"https://www.codechef.com/users/{CC}"))


def parse_atcoder(raw):
    # Use the first rating table (Algorithm profile, not Heuristic).
    for table in re.findall(r"<table\b[^>]*>(.*?)</table>", raw, flags=re.I | re.S):
        fields = {}
        for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, flags=re.I | re.S):
            cells = re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", row, flags=re.I | re.S)
            if len(cells) >= 2:
                fields[plain(cells[0]).lower()] = plain(cells[1])
        if "rating" not in fields:
            continue
        rating = number(fields["rating"])
        if rating is None:
            raise ValueError("AtCoder algorithm rating unavailable")
        highest = fields.get("highest rating", "")
        rank = re.search(r"\b\d+\s+(?:Kyu|Dan)\b", highest, re.I)
        return {"rating": rating, "max_rating": number(highest), "rank": rank[0] if rank else None,
                "global_rank": number(fields.get("rank", "")), "contests": number(fields.get("rated matches", ""))}
    raise ValueError("AtCoder rating table not found")


def atcoder():
    return parse_atcoder(fetch(f"https://atcoder.jp/users/{AC}?contestType=algo"))


def github():
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    user = get_json(f"https://api.github.com/users/{USER}", headers=headers)
    repos = []
    for page in range(1, 11):
        results = get_json(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner", headers=headers)
        if not isinstance(results, list):
            raise ValueError("GitHub returned an unexpected repository list")
        repos.extend(results)
        if len(results) < 100:
            break
    else:
        raise ValueError("GitHub repository list exceeds page limit")
    original = [r for r in repos if not r.get("fork") and not r.get("private")]
    return {"public_repos": user["public_repos"], "followers": user["followers"],
            "stars": sum(r["stargazers_count"] for r in original),
            "forks": sum(r["forks_count"] for r in original)}


FETCHERS = {"codeforces": codeforces, "leetcode": leetcode, "codechef": codechef, "atcoder": atcoder, "github": github}


def fmt(v):
    if v is None:
        return "—"
    if isinstance(v, int):
        return f"{v:,}"
    return str(v).replace("|", "\\|").replace("\n", " ")


def render(stats):
    cf, lc, cc, ac, gh = (stats.get(key, {}) for key in FETCHERS)
    def val(d, k):
        return fmt(d.get(k))
    def date(d):
        return val(d, "updated")
    return "\n".join([
        "| Platform | Current | Personal best / Progress | Last successful update |",
        "| :--- | :--- | :--- | :--- |",
        f"| [**Codeforces**](https://codeforces.com/profile/{CF}) | Rating {val(cf, 'rating')} · {val(cf, 'rank')} | Max {val(cf, 'max_rating')} · {val(cf, 'max_rank')} | {date(cf)} |",
        f"| [**LeetCode**](https://leetcode.com/u/{LC}/) | **{val(lc, 'solved')}** solved · Contest rating {val(lc, 'contest_rating')} | Easy {val(lc, 'easy')} / Medium {val(lc, 'medium')} / Hard {val(lc, 'hard')} · Global rank {val(lc, 'global_rank')} | {date(lc)} |",
        f"| [**CodeChef**](https://www.codechef.com/users/{CC}) | Rating {val(cc, 'rating')} · {val(cc, 'stars')} | Max {val(cc, 'max_rating')} | {date(cc)} |",
        f"| [**AtCoder**](https://atcoder.jp/users/{AC}) | Rating {val(ac, 'rating')} · {val(ac, 'rank')} | Max {val(ac, 'max_rating')} · {val(ac, 'contests')} rated contests | {date(ac)} |",
        "", "<sub>Updated daily by GitHub Actions. A dash means unavailable; if a source fails, its last successful snapshot remains visible. Ratings are platform-specific and not directly comparable.</sub>",
        "", "### GitHub in numbers", "",
        "| Public repositories | Followers | Stars on original repos | Forks of original repos |",
        "| :---: | :---: | :---: | :---: |",
        f"| **{val(gh, 'public_repos')}** | **{val(gh, 'followers')}** | **{val(gh, 'stars')}** | **{val(gh, 'forks')}** |",
        "", f"<sub>GitHub snapshot: {date(gh)} · [Contribution activity](https://github.com/{USER}#js-contribution-activity)</sub>",
    ])


def replace_region(readme, generated):
    if readme.count(START) != 1 or readme.count(END) != 1 or readme.index(START) >= readme.index(END):
        raise ValueError("README markers missing, duplicated, or out of order")
    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)
    return before + START + "\n\n" + generated + "\n\n" + END + after


def refresh(stats, fetchers=FETCHERS):
    day = dt.datetime.now(dt.timezone.utc).date().isoformat() + " UTC"
    successes = 0
    for key, fetcher in fetchers.items():
        try:
            values = fetcher()
            if not values:
                raise ValueError("Empty data")
            stats[key] = {**values, "updated": day}
            successes += 1
            print(f"Updated {key}")
        except Exception as exc:
            print(f"Could not update {key}; retained previous snapshot ({type(exc).__name__}: {exc})", file=sys.stderr)
    return successes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="Render stored data without making network calls")
    args = parser.parse_args()
    stats = json.loads(STATS.read_text(encoding="utf-8"))
    original = README.read_text(encoding="utf-8")
    if not args.offline and refresh(stats) == 0:
        print("All sources unavailable; existing snapshots remain unchanged", file=sys.stderr)
        return 1
    rendered = replace_region(original, render(stats))
    STATS.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    README.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
