import html, json, sys, urllib.request
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PATH = "/the-mountain/mountain-conditions/snow-and-weather-report.aspx"
RESORTS = {"Heavenly": "https://www.skiheavenly.com" + PATH,
           "Northstar": "https://www.northstarcalifornia.com" + PATH,
           "Kirkwood": "https://www.kirkwood.com" + PATH}
ICONS = {"0": "❄️💨", "7": "💨", "11": "🌤️", "12": "⛅"}   # codes seen so far

def data(src, name):
    i = src.index(name + " = ") + len(name) + 3
    return json.JSONDecoder().raw_decode(src[i:])[0]

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")

def e(v):
    return html.escape(str(v))

def stat(value, unit, label):
    return f'<div class="stat"><strong>{e(value)}</strong>{unit}<small>{label}</small></div>'

def card(name, url, src, today):
    try:
        snow, now = data(src, "FR.snowReportData"), data(src, "FR.forecasts")[0]
        days = [d for d in now["ForecastData"] if d["Date"][:10] >= today.isoformat()]
        top = f'<div class="stats"><div class="stat cond">{e(snow["OverallSnowConditions"])}<small>Overall Snow Conditions</small></div>'
        for key, label in [("TwentyFourHourSnowfall", "24 Hour Snowfall"), ("FortyEightHourSnowfall", "48 Hour Snowfall"),
                           ("SevenDaySnowfall", "7 Day Snowfall"), ("BaseDepth", "Base Depth"), ("CurrentSeason", "Current Season")]:
            top += stat(snow[key]["Inches"], "in", label)
        top += f'</div><p class="up">{e(snow["LastUpdatedText"])}</p>'
        first, rows = "", ""
        for d in days:
            day = date.fromisoformat(d["Date"][:10])
            icon = ICONS.get(d["WeatherIconStatus"], "")
            hi, lo = round(d["HighTempStandard"]), round(d["LowTempStandard"])
            if day == today:
                first = (f'<h3>Today’s Forecast</h3><div class="stats"><div class="stat"><span class="big">{ICONS.get(now["WeatherIconStatus"], "")} '
                         f'{round(now["CurrentTempStandard"])}°F</span><small>{e(now["WeatherShortDescription"])}</small></div>'
                         + stat(f"{hi}°F", "", "↑ Hi") + stat(f"{lo}°F", "", "↓ Low") + f'</div><p>Winds: {e(now["Wind"])}</p>')
                continue
            title = "Tomorrow" if (day - today).days == 1 else f"{day:%A}"
            more = stat(f"{hi}°F", "", "↑ Hi") + stat(f"{lo}°F", "", "↓ Low")
            for key, label in [("SnowFallDayStandard", "Daytime Snow"), ("SnowFallNightStandard", "Overnight Snow")]:
                if d[key] is not None:
                    more += stat(d[key], "in", label)
            rows += (f'<details><summary><b>{day:%b}<big>{day.day}</big></b><span>{title}</span><span>{icon}</span>'
                     f'<span>{hi}°F Hi</span><span>{lo}°F Low</span><i></i></summary><div class="more"><div class="stats">{more}</div>'
                     f'<p>Winds: {e(d["Wind"])}</p><p><strong>{e(d["WeatherShortDescription"])}</strong></p></div></details>')
        body = f'<h3 class="bar">Snow Report</h3>{top}<h3 class="bar">Forecast</h3>{first}<h3>Weather Ahead</h3>{rows}'
    except (ValueError, KeyError, IndexError, TypeError) as err:
        title = src.partition("<title>")[2].partition("</title>")[0].strip()
        print(f"{name}: {err} | {len(src)} characters | title: {title!r} | "
              f"snow data: {'FR.snowReportData' in src} | forecast data: {'FR.forecasts' in src}", file=sys.stderr)
        body = "<p>Couldn’t load this report.</p>"
    return f'<section id="{name}"><h2>{name}</h2>{body}<p><a href="{url}">Open {name}’s page</a></p></section>'

CSS = """body{margin:0 auto;max-width:1170px;padding:16px;background:#fff;color:#444;font:15px "Prompt",system-ui,sans-serif}
h1,h2,h3{font-family:"Barlow Condensed","Arial Narrow",sans-serif;text-transform:uppercase;color:#9b1b26}
nav{display:flex;gap:24px}a{color:#9b1b26}section{margin-top:40px}.bar{background:#eee;padding:14px}
.stats{display:flex;flex-wrap:wrap;color:#9b1b26}.stat{padding:4px 26px;border-left:1px solid #ccc}.stat:first-child{border:0}
.stat strong{font-size:36px;font-weight:300}.big{font-size:56px}.cond{font-size:22px}
small{display:block;font:700 15px "Barlow Condensed","Arial Narrow",sans-serif;text-transform:uppercase}.up{font-size:13px}
details{background:#eee;margin:8px 0;box-shadow:0 1px 4px #0005}
summary{display:flex;align-items:center;gap:6%;list-style:none;cursor:pointer;color:#9b1b26;font-weight:700}
summary::-webkit-details-marker{display:none}summary span{min-width:90px}
summary b{background:#9b1b26;color:#fff;padding:9px 16px;text-align:center;text-transform:uppercase;font-size:12px}
summary big{display:block;font-size:21px;font-weight:400}
summary i{margin-left:auto;padding-right:20px;font:700 30px sans-serif}summary i::after{content:"+"}details[open] i::after{content:"−"}
.more{padding:12px 24px 12px 28%}"""

def build(sources, today):
    nav = "".join(f'<a href="#{n}">{n}</a>' for n in RESORTS)
    cards = "".join(card(n, u, sources.get(n, ""), today) for n, u in RESORTS.items())
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Tahoe snow and weather</title>'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@700&family=Prompt:wght@300;400;700&display=swap">'
            f'<style>{CSS}</style><h1>Tahoe snow and weather</h1><nav>{nav}</nav>{cards}</html>')

if __name__ == "__main__":
    sources = {}
    for name, url in RESORTS.items():
        try:
            sources[name] = fetch(url)
        except OSError as err:
            print(f"{name} failed: {err}", file=sys.stderr)
    if not sources:
        sys.exit("All three failed; keeping the last page.")
    Path("site").mkdir(exist_ok=True)
    today = datetime.now(ZoneInfo("America/Los_Angeles")).date()
    Path("site/index.html").write_text(build(sources, today), encoding="utf-8")
