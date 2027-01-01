"""Assemble index.html for GitHub Pages from src/page.html (the same page the Claude dashboard uses)."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
SUPABASE_URL = "https://uafivhnnkwrxacrgecfy.supabase.co"
SUPABASE_PUBLISHABLE_KEY = "sb_publishable_q7a6VXvSxqNmPTrt5xC3gQ_w_QyQyJP"  # public by design; it can only call the read-only wdw_ functions

page = (ROOT / "src" / "page.html").read_text()
parts = page.split("<script>")
body = parts[0].replace('<meta name="dash-one-writer">', "").replace('<meta name="dash-form" content="freeform">', "")
body = body.replace('id="fft-all-rides" open', 'id="fft-all-rides"')  # collapsed on the phone page; it is long
scripts = [p.split("</script>")[0] for p in parts[1:]]

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Disney World wait planner</title>
<meta name="description" content="Unofficial planner: live posted waits, odds that a wait falls in the next hour, and walking time from where you stand.">
<meta name="theme-color" content="#f6f4ee" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#161616" media="(prefers-color-scheme: dark)">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Wait planner">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icon.svg" type="image/svg+xml">
<style>
:root{--color-fg:#1a1a1a;--color-fg-muted:#5f5f5f;--color-bg:#f6f4ee;--color-panel:#ffffff;--color-border-line:#e2dfd6;--color-ok:#0b7a34;--color-warn:#a85f00;
--font-anthropic-sans:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--font-anthropic-serif:Georgia,"Times New Roman",serif;
--cds-font-size-caption:13px;--cds-font-size-body:15px;--cds-font-size-heading:17px;--cds-font-size-title:28px;--cds-font-weight-medium:600;
--cds-gap-xs:4px;--cds-gap-sm:8px;--cds-gap-md:12px;--cds-gap-lg:20px;--cds-pad-lg:16px;--cds-radius:12px;
--cds-chart-muted:#bdbdbd;--cds-chart-grid:#e7e7e7;--cds-chart-axis:#a9a9a9;--cds-text-secondary:#5f5f5f;color-scheme:light}
@media (prefers-color-scheme: dark){:root{--color-fg:#efefef;--color-fg-muted:#a3a3a3;--color-bg:#161616;--color-panel:#1f1f1f;--color-border-line:#333333;--color-ok:#35c46a;--color-warn:#f0a53a;
--cds-chart-muted:#555555;--cds-chart-grid:#303030;--cds-chart-axis:#5a5a5a;--cds-text-secondary:#a3a3a3;color-scheme:dark}}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--color-bg);color:var(--color-fg)}
#dash-root{max-width:1100px;margin:0 auto;padding:16px 16px 56px}
.dash-select{font:inherit;font-size:16px;color:var(--color-fg);background-color:var(--color-panel);border:1px solid var(--color-border-line);border-radius:10px;padding:8px 10px;min-height:42px}
.dash-skeleton{background:var(--color-border-line);border-radius:8px;opacity:.5}
.ak-btn{min-height:42px}
.ak-range input[type=range]{min-height:36px}
.ak-foot{margin:8px 0 0;font-size:12px;color:var(--color-fg-muted);line-height:1.5}
.ak-foot a{color:inherit}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style>
<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>
</head>
<body>
<div id="dash-root">
"""

SHIM = """
window.AK_STANDALONE = true;
(function () {
  var SUPA = '%s', KEY = '%s';
  var S = {}, reg = {}, mounted = new Map(), ondata = [];
  var dark = window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches;
  function runData() { ondata.forEach(function (f) { try { f(); } catch (e) { console.error(e); } }); }
  function runAll() { runData(); Object.keys(reg).forEach(function (n) { dash.draw(n); }); }
  window.dash = {
    colors: dark ? ['#338ced', '#e76624', '#00a888'] : ['#257de0', '#f47230', '#00b894'],
    data: function (id) { return S[id] || {status: 'loading', data: []}; },
    loader: function () {},
    onData: function (f) { ondata.push(f); try { f(); } catch (e) { console.error(e); } },
    refresh: function (id) { if (id === 'live') { loadLive(); loadOutages(); } if (id === 'today') loadToday(); if (id === 'weather') loadWeather(); if (id === 'outages') loadOutages(); },
    draw: function (name, fn) {
      if (fn) reg[name] = fn;
      var f = reg[name]; if (!f) return;
      document.querySelectorAll('[data-draw="' + name + '"]').forEach(function (el) {
        if (el.closest('[hidden]')) return;
        try {
          if (typeof f === 'function') f(el);
          else { if (!mounted.has(el)) mounted.set(el, f.mount(el)); f.update(el, mounted.get(el)); }
        } catch (e) { console.error(name, e); }
      });
    }
  };
  function loadFile(id) {
    return fetch('data/' + id + '.json', {cache: 'no-cache'}).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (rows) { S[id] = {status: 'ok', data: rows}; }, function () { S[id] = {status: 'error', data: []}; });
  }
  function loadLive() {
    return fetch(SUPA + '/rest/v1/rpc/wdw_live_waits', {method: 'POST', headers: {apikey: KEY, 'Content-Type': 'application/json'}, body: '{}'})
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (rows) { S.live = {status: 'ok', data: rows}; }, function () { if (!S.live || S.live.status !== 'ok') S.live = {status: 'error', data: []}; })
      .then(function () { runData(); if (window.AK_REDRAW) window.AK_REDRAW(); else ['rides', 'lastpoll'].forEach(function (n) { dash.draw(n); }); });
  }
  function loadOutages() {
    return fetch(SUPA + '/rest/v1/rpc/wdw_outages', {method: 'POST', headers: {apikey: KEY, 'Content-Type': 'application/json'}, body: '{}'})
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (rows) { S.outages = {status: 'ok', data: rows}; }, function () { if (!S.outages || S.outages.status !== 'ok') S.outages = {status: 'error', data: []}; })
      .then(function () { runData(); ['down', 'rides'].forEach(function (n) { dash.draw(n); }); });
  }
  function loadToday() {
    return fetch(SUPA + '/rest/v1/rpc/wdw_today_waits', {method: 'POST', headers: {apikey: KEY, 'Content-Type': 'application/json'}, body: '{}'})
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (rows) { S.today = {status: 'ok', data: rows}; }, function () { if (!S.today || S.today.status !== 'ok') S.today = {status: 'error', data: []}; })
      .then(function () { runData(); ['netmin', 'netnote', 'net', 'netlist'].forEach(function (n) { dash.draw(n); }); });
  }
  function loadWeather() {
    return fetch(SUPA + '/rest/v1/rpc/wdw_weather_today', {method: 'POST', headers: {apikey: KEY, 'Content-Type': 'application/json'}, body: '{}'})
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (rows) { S.weather = {status: 'ok', data: rows}; }, function () { if (!S.weather || S.weather.status !== 'ok') S.weather = {status: 'error', data: []}; })
      .then(function () { runData(); if (window.AK_REDRAW) window.AK_REDRAW(); });
  }
  window.AK_BOOT = function () {
    Promise.all(['rides', 'profile', 'components', 'bands', 'places', 'season', 'parktrends'].map(loadFile)).then(runAll);
    loadLive(); setInterval(function () { if (!document.hidden) loadLive(); }, 60000);
    loadOutages(); setInterval(function () { if (!document.hidden) loadOutages(); }, 60000);
    loadWeather(); setInterval(function () { if (!document.hidden) loadWeather(); }, 900000);
    var todayAt = Date.now(); loadToday(); setInterval(function () { if (!document.hidden) { todayAt = Date.now(); loadToday(); } }, 300000);
    document.addEventListener('visibilitychange', function () { if (document.hidden) return; loadLive(); loadOutages(); if (Date.now() - todayAt > 300000) { todayAt = Date.now(); loadToday(); } });
    var t = null, w = window.innerWidth;
    window.addEventListener('resize', function () { if (window.innerWidth === w) return; w = window.innerWidth; clearTimeout(t); t = setTimeout(runAll, 200); });
  };
})();
""" % (SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY)

FOOT = """
<p class="ak-foot">Unofficial, and not affiliated with or endorsed by Disney. Live and recent waits come from <a href="https://www.themeparks.wiki/">ThemeParks.wiki</a>; older history from the <a href="https://touringplans.com/">TouringPlans</a> public datasets. Posted waits are what the parks display, not measured queue times.</p>
</div>
"""

out = HEAD + body + FOOT + "<script>" + SHIM + "</script>\n" + "".join("<script>" + s + "</script>\n" for s in scripts) + "<script>AK_BOOT();</script>\n</body>\n</html>\n"
(ROOT / "index.html").write_text(out)
print("index.html", len(out))
