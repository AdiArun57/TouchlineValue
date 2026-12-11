"use strict";

const $ = (id) => document.getElementById(id);
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
reducedMotion.addEventListener("change", () => {
  if (reducedMotion.matches) document.querySelector(".profile")?.getAnimations().forEach((animation) => animation.cancel());
});
const fmt = new Intl.NumberFormat("en", { maximumFractionDigits: 1 });
const metricFmt = new Intl.NumberFormat("en", { maximumFractionDigits: 2 });
const day = new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeZone: "UTC" });
const date = (d) => day.format(new Date(d));
const fold = (s) => s.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
const euro = (n) => n == null ? "—" : n >= 1e9 ? "€" + fmt.format(n / 1e9) + "bn"
  : n >= 1e6 ? "€" + fmt.format(n / 1e6) + "m" : n >= 1e3 ? "€" + fmt.format(n / 1e3) + "k"
  : "€" + fmt.format(n);
const finalValue = (p) => p.history.at(-1)?.[1] ?? null;
let data, current, plotted = [];
let clubs = {};
let showHistory = true;
let results = [];
let shown = 0;
const pageSize = 60;

function element(tag, content, className) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.textContent = content;
  return node;
}

function renderResults() {
  const query = fold($("search").value.trim());
  const league = $("league").value;
  const position = $("position").value;
  results = data.players.filter((p) => (!league || league === p.league) && (!position || position === p.pos)
    && fold(p.name + " " + p.club).includes(query));
  $("count").textContent = fmt.format(results.length) + (results.length === 1 ? " player" : " players");
  $("players").replaceChildren();
  $("players").scrollTop = 0;
  shown = 0;
  if (results.length === 0) {
    $("players").append(element("li", "No players match your filters.", "empty"));
    return;
  }
  appendResults();
}

function appendResults() {
  const fragment = document.createDocumentFragment();
  for (const player of results.slice(shown, shown + pageSize)) {
    const row = element("li", "");
    const button = element("button", "", "player-button");
    button.type = "button";
    button.dataset.id = player.id;
    button.setAttribute("aria-current", player.id === current?.id ? "true" : "false");
    const label = element("span", player.name);
    label.append(element("small", player.club));
    button.append(label, element("b", euro(finalValue(player))));
    button.addEventListener("click", () => selectPlayer(player, true));
    row.append(button);
    fragment.append(row);
  }
  shown += pageSize;
  $("players").append(fragment);
}

function stat(label, value) {
  const block = element("div", "");
  block.append(element("small", label), element("strong", value));
  return block;
}

function formatMetric(name, key, metric) {
  if (!metric) return [name, "—"];
  const [value, proxy] = metric;
  if (key === "progression" && proxy) name = "Final third passes / 90 (proxy)";
  if (key === "shots_faced" && proxy) name = "Saves + goals allowed / 90 (proxy)";
  if (key === "actions" && proxy) name = "Defensive actions / 90 (provider definition)";
  return [name, key.endsWith("_share") || key === "return_rate" ? fmt.format(value * 100) + "%" : metricFmt.format(value)];
}

function selectPlayer(player, clicked = false) {
  current = player;
  if (clicked) document.querySelector(".profile").getAnimations().forEach((animation) => animation.cancel());
  if (clicked && !reducedMotion.matches) {
    document.querySelector(".profile").animate(
      [{ opacity: .55, transform: "translateY(6px)" }, { opacity: 1, transform: "translateY(0)" }],
      { duration: 240, easing: "cubic-bezier(.22,1,.36,1)" }
    );
  }
  if (clicked) window.history.replaceState(null, "", "#" + player.id);
  $("details").setAttribute("aria-busy", "false");
  document.title = player.name + " market value forecast | Touchline Value";
  $("share-player").disabled = false;
  $("share-player").textContent = "Copy player link";
  $("chart").setAttribute("aria-label", player.name + " published valuation history and five annual forecasts. Exact forecast values are available in the annual values table.");
  for (const button of $("players").querySelectorAll("button[data-id]")) {
    button.setAttribute("aria-current", +button.dataset.id === player.id ? "true" : "false");
  }
  const heading = element("div", "");
  heading.append(element("h2", player.name), element("p",
    [player.club, data.leagues[player.league], player.role || player.pos, player.age == null ? null : "Age " + player.age]
      .filter(Boolean).join(" · ")));
  if (player.source) {
    const link = element("a", "Transfermarkt profile");
    link.href = player.source;
    link.target = "_blank";
    link.rel = "noopener";
    const line = element("p", "");
    line.append(link);
    heading.append(line);
  }
  const portrait = document.createElement("img");
  portrait.className = "player-portrait";
  portrait.src = "assets/player-placeholder.svg";
  portrait.alt = "";
  portrait.width = 64;
  portrait.height = 80;
  $("identity").replaceChildren(portrait, heading);
  showClubCrest(player);
  const latest = player.history.at(-1);
  const future = player.forecast.at(-1);
  $("headline-values").replaceChildren(
    stat(latest ? "Published " + date(latest[0]) : "Published value", euro(latest?.[1])),
    stat(future ? "Forecast " + future[0].slice(0, 4) : "Five year forecast", euro(future?.[1]))
  );
  $("chart-note").textContent = future ? "Transfermarkt market value in euros · Forecast as of " + date(data.asOf)
    : "Transfermarkt market value in euros";
  $("history").disabled = !future;
  $("table-details").hidden = !future;
  $("chart-empty").textContent = "Insufficient linked valuation history for this player.";
  $("chart-empty").hidden = Boolean(latest);
  const oldValue = latest && Date.parse(data.asOf) - Date.parse(latest[0]) > 365 * 86400000;
  if (oldValue && future) $("chart-note").textContent += " · Older valuation";
  $("stats-note").textContent = future
    ? "Domestic league data through " + date(data.asOf) + (player.minutes == null
      ? " · Insufficient match data" : " · " + fmt.format(player.minutes) + " tracked minutes")
    : "Performance inputs are unavailable for this forecast.";
  $("stats").replaceChildren();
  for (const [key, metricLabel] of Object.entries(data.metrics[player.pos] || {})) {
    const [label, value] = formatMetric(metricLabel, key, player.metrics[key]);
    const block = element("div", "", "metric");
    block.append(element("strong", value, value === "—" ? "unavailable" : ""), element("span", label));
    $("stats").append(block);
  }
  renderTable(player);
  drawChart();
  if (clicked && window.matchMedia("(max-width: 820px)").matches) {
    $("details").scrollIntoView({ block: "start" });
  }
}

function showClubCrest(player) {
  const crest = $("club-crest");
  const badge = clubs[player.club];
  crest.hidden = !badge;
  if (!badge) return;
  const img = crest.querySelector("img");
  const initials = crest.querySelector("span");
  const destination = badge.website ? "official website" : "official Instagram";
  crest.href = badge.website || badge.instagram;
  crest.setAttribute("aria-label", "Visit " + player.club + "’s " + destination + " (opens in a new tab)");
  crest.title = player.club + " · " + destination;
  initials.textContent = player.club.split(/\s+/).slice(0, 3).map((s) => s[0]).join("");
  initials.hidden = Boolean(badge.crest);
  img.hidden = !badge.crest;
  img.alt = player.club + " club crest";
  let fallbackUsed = false;
  img.onerror = () => {
    if (badge.thumbnail && !fallbackUsed) {
      fallbackUsed = true;
      img.src = badge.crest;
      return;
    }
    img.hidden = true;
    initials.hidden = false;
  };
  if (badge.crest) img.src = badge.thumbnail || badge.crest;
}

function renderTable(player) {
  const table = element("table", "");
  const thead = document.createElement("thead");
  const labels = document.createElement("tr");
  for (const label of ["Date", "Forecast", "Low", "High"]) {
    const cell = element("th", label);
    cell.scope = "col";
    labels.append(cell);
  }
  thead.append(labels);
  const rows = document.createElement("tbody");
  for (const [d, v, low, high] of player.forecast) {
    const row = document.createElement("tr");
    row.append(...[date(d), euro(v), euro(low), euro(high)].map((s) => element("td", s)));
    rows.append(row);
  }
  table.append(thead, rows);
  $("forecast-table").replaceChildren(table);
}

function path(ctx, points, x, y, field) {
  for (const [index, point] of points.entries()) {
    const action = index === 0 ? "moveTo" : "lineTo";
    ctx[action](x(point[0]), y(point[field]));
  }
}

function drawChart() {
  const canvas = $("chart");
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const dpr = window.devicePixelRatio || 1;
  canvas.width = width * dpr;
  canvas.height = height * dpr;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);
  plotted = [];
  $("tooltip").hidden = true;
  if (!current?.history.length || width < 80) return;
  const forecast = current.forecast;
  const latest = current.history.at(-1);
  const history = showHistory || !forecast.length ? current.history : [latest];
  const firstDate = Date.parse(history[0][0]);
  const lastDate = Date.parse(forecast.at(-1)?.[0] || latest[0]);
  const max = Math.max(...history.map((p) => p[1]), ...forecast.map((p) => p[3]), 1);
  const magnitude = 10 ** Math.floor(Math.log10(max / 4));
  const step = Math.ceil(max / 4 / magnitude) * magnitude;
  const left = 64, right = width - 17, top = 18, bottom = height - 34;
  const x = (stamp) => lastDate === firstDate ? (left + right) / 2
    : left + (Date.parse(stamp) - firstDate) / (lastDate - firstDate) * (right - left);
  const y = (value) => bottom - (value / (4 * step)) * (bottom - top);
  ctx.font = '14px Manrope, sans-serif';
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  for (let i = 0; i <= 4; i++) {
    const value = i * step;
    ctx.strokeStyle = "#e1dacd";
    ctx.beginPath();
    ctx.moveTo(left, y(value));
    ctx.lineTo(right, y(value));
    ctx.stroke();
    ctx.fillStyle = "#696458";
    ctx.fillText(euro(value), left - 7, y(value));
  }
  const anchor = [data.asOf, latest[1], latest[1], latest[1]];
  if (forecast.length) {
    const trajectory = [anchor, ...forecast];
    ctx.fillStyle = "rgba(37,91,73,0.12)";
    ctx.beginPath();
    path(ctx, trajectory, x, y, 3);
    for (const p of trajectory.toReversed()) ctx.lineTo(x(p[0]), y(p[2]));
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = "#255b49";
    ctx.lineWidth = 2.4;
    ctx.setLineDash([6, 5]);
    ctx.beginPath();
    path(ctx, trajectory, x, y, 1);
    ctx.stroke();
    ctx.setLineDash([]);
    for (const point of forecast) dot(ctx, point, x, y, "#255b49");
  }
  ctx.lineWidth = 2;
  ctx.strokeStyle = "#946b33";
  ctx.beginPath();
  path(ctx, history, x, y, 1);
  ctx.stroke();
  dot(ctx, latest, x, y, "#946b33");
  ctx.fillStyle = "#696458";
  ctx.textAlign = "center";
  let lastTick = -Infinity;
  for (let yr = new Date(firstDate).getUTCFullYear(); yr <= new Date(lastDate).getUTCFullYear(); yr++) {
    const location = x(yr + "-06-30");
    if (location >= left - 4 && location <= right + 4 && location - lastTick > 45) {
      ctx.fillText(yr, location, height - 16);
      lastTick = location;
    }
  }
  if (firstDate === lastDate) ctx.fillText(latest[0].slice(0, 4), x(latest[0]), height - 16);
  plotted = [...history, ...forecast].map((p) => ({ point: p, x: x(p[0]), y: y(p[1]) }));
}

function dot(ctx, point, x, y, color) {
  ctx.beginPath();
  ctx.arc(x(point[0]), y(point[1]), 3.4, 0, 2 * Math.PI);
  ctx.fillStyle = color;
  ctx.fill();
}

function modelInfo(d) {
  const body = $("model-content");
  const title = element("h2", "Model & sources");
  title.id = "model-title";
  body.append(title);
  body.append(element("p", "The model estimates future published Transfermarkt values, in euros. Forecasts use valuation history, minutes, position-specific age curves and available match metrics. Club strength, domestic league and club changes are tested as optional features."));
  body.append(element("p", "Start share is starts divided by league appearances. Opponents are rated before each match, then split above or below the league median. Clean sheets count appearances of at least 60 minutes when the club conceded zero. Goalkeeper context includes shots faced and the club’s average goals conceded in their appearances."));
  body.append(element("p", "Ranges use the middle 80% of errors from rolling historical forecasts and are widened below 450 tracked minutes or when the last valuation is more than a year old. Results describe players with observed future valuations, including after moves abroad. Unobserved outcomes such as retirement with no published valuation are excluded."));
  body.append(element("p", "Roster snapshot " + date(d.snapshot) + " · Valuations available through " + date(d.valuationCutoff) + ". A dated archive can lag active squads and recent updates. A dash indicates unavailable evidence."));
  const table = document.createElement("table");
  const caption = element("caption", "Mean absolute error on the final held-out year");
  const head = document.createElement("tr");
  for (const x of ["Horizon", "Selected model", "Hold last value", "Age curve", "Players"]) {
    const th = element("th", x); th.scope = "col"; head.append(th);
  }
  const tableHead = document.createElement("thead");
  tableHead.append(head);
  const tableBody = document.createElement("tbody");
  for (const report of d.reports) {
    const row = document.createElement("tr");
    const selected = element("td", euro(report.mae[report.chosen]));
    selected.title = report.chosen;
    row.append(element("td", report.year + " yr"), selected, element("td", euro(report.mae["Flat value"])),
      element("td", euro(report.mae["Position age curve"])), element("td", fmt.format(report.test)));
    tableBody.append(row);
  }
  table.append(caption, tableHead, tableBody);
  const scroll = element("div", "", "table-scroll");
  scroll.setAttribute("tabindex", "0");
  scroll.setAttribute("role", "region");
  scroll.setAttribute("aria-label", "Model benchmark table");
  scroll.append(table);
  body.append(scroll);
  const sources = element("ul", "");
  for (const [title, url] of [
    ["Transfermarkt valuation and match archive by dcaribou", "https://github.com/dcaribou/transfermarkt-datasets"],
    ["11footy squad data", "https://github.com/fm-devlab/11footy-dataset"],
    ["11footy data license (CC BY-NC 4.0)", "https://creativecommons.org/licenses/by-nc/4.0/"],
    ["worldfootballR advanced player stats archive", "https://github.com/JaseZiv/worldfootballR_data"],
    ["Top 5 Football Dataset recent season stats", "https://github.com/m-mahadi/top5-football-dataset"],
  ]) {
    const item = element("li", "");
    const link = element("a", title);
    link.href = url;
    item.append(link);
    sources.append(item);
  }
  body.append(sources);
  body.append(element("p", "Squad records are joined, filtered and relabeled for this dashboard."));
  body.append(element("p", "Club crests are provided by ESPN."));
}

$("model-button").onclick = () => $("model").showModal();
$("menu-toggle").onclick = () => {
  $("menu-toggle").setAttribute("aria-expanded", "true");
  $("mobile-menu").showModal();
};
$("mobile-menu").addEventListener("close", () => {
  $("menu-toggle").setAttribute("aria-expanded", "false");
});
$("menu-model").onclick = () => {
  $("mobile-menu").close();
  $("model").showModal();
};
$("menu-players").onclick = () => {
  $("mobile-menu").close();
  $("search").scrollIntoView({ block: "center" });
  $("search").focus({ preventScroll: true });
};
for (const button of document.querySelectorAll("[data-dialog]")) {
  button.addEventListener("click", () => $(button.dataset.dialog).showModal());
}
$("copyright-year").textContent = new Date().getFullYear();
$("reset-filters").onclick = () => {
  $("search").value = "";
  $("league").value = "";
  $("position").value = "";
  renderResults();
  $("search").focus();
};
$("share-player").onclick = async () => {
  if (!current) return;
  const url = new URL(location.href);
  url.hash = current.id;
  try {
    await navigator.clipboard.writeText(url.href);
    $("share-player").textContent = "Link copied";
    $("status").textContent = "Link copied for " + current.name + ".";
  } catch {
    window.history.replaceState(null, "", url);
    $("status").textContent = "Copy is unavailable in this browser. Copy the player link from the address bar.";
  }
};
$("search").addEventListener("input", renderResults);
$("league").addEventListener("change", renderResults);
$("position").addEventListener("change", renderResults);
$("players").addEventListener("scroll", (e) => {
  const list = e.currentTarget;
  if (shown < results.length && list.scrollTop + list.clientHeight >= list.scrollHeight - 120) appendResults();
});
$("history").addEventListener("click", () => {
  showHistory = !showHistory;
  $("history").setAttribute("aria-pressed", showHistory);
  drawChart();
});
new ResizeObserver(drawChart).observe($("chart-frame"));
$("chart").addEventListener("pointermove", (e) => {
  const tooltip = $("tooltip");
  const point = plotted.reduce((best, p) =>
    !best || Math.abs(p.x - e.offsetX) < Math.abs(best.x - e.offsetX) ? p : best, null);
  if (!point || Math.abs(point.x - e.offsetX) > 28) {
    tooltip.hidden = true;
    return;
  }
  const [d, v, low, high] = point.point;
  tooltip.textContent = date(d) + " · " + euro(v) + (low == null ? "" : "\n" + euro(low) + " to " + euro(high));
  tooltip.hidden = false;
  tooltip.style.left = Math.max(0, Math.min(point.x + 9, $("chart-frame").clientWidth - tooltip.offsetWidth)) + "px";
  tooltip.style.top = Math.max(0, point.y - tooltip.offsetHeight - 8) + "px";
});
$("chart").addEventListener("pointerleave", () => { $("tooltip").hidden = true; });

async function init() {
  $("load-error").hidden = true;
  $("retry").disabled = true;
  $("snapshot").textContent = "Loading squad data…";
  $("players").setAttribute("aria-busy", "true");
  $("details").setAttribute("aria-busy", "true");
  $("status").textContent = "";
  const [response, clubData] = await Promise.all([
    fetch("players.json", { signal: AbortSignal.timeout(15000) }),
    fetch("clubs.json", { signal: AbortSignal.timeout(15000) }).then((r) => r.ok ? r.json() : {}).catch(() => ({}))
  ]);
  if (!response.ok) throw new Error("Could not load the player dataset.");
  data = await response.json();
  if (!Array.isArray(data.players) || !data.players.length || !data.leagues || !data.metrics || !data.reports) {
    throw new Error("The player dataset is incomplete.");
  }
  clubs = clubData;
  data.players.sort((a, b) => (finalValue(b) ?? -1) - (finalValue(a) ?? -1) || a.name.localeCompare(b.name));
  $("snapshot").textContent = "Squad data · " + date(data.snapshot);
  $("league").replaceChildren(element("option", "All leagues"));
  $("league").firstElementChild.value = "";
  for (const [key, label] of Object.entries(data.leagues)) {
    const option = element("option", label);
    option.value = key;
    $("league").append(option);
  }
  $("model-content").replaceChildren();
  modelInfo(data);
  for (const node of document.querySelectorAll(".loading-block")) node.classList.remove("loading-block");
  selectPlayer(data.players.find((p) => p.id === +location.hash.slice(1))
    || data.players.find((p) => p.forecast.length) || data.players[0]);
  renderResults();
  $("players").setAttribute("aria-busy", "false");
  for (const key of ["search", "league", "position", "reset-filters", "model-button", "menu-model"]) $(key).disabled = false;
  if (!Object.keys(clubs).length) $("status").textContent = "Player forecasts loaded. Club badges are currently unavailable.";
}

function showLoadError() {
  $("snapshot").textContent = "Data unavailable";
  $("load-error").hidden = false;
  $("retry").disabled = false;
  $("players").setAttribute("aria-busy", "false");
  $("players").replaceChildren(element("li", "Player records will appear here after the data loads.", "empty"));
  for (const node of document.querySelectorAll(".loading-block")) node.classList.remove("loading-block");
  $("identity").replaceChildren(element("p", "Player data is unavailable. Use Retry loading above to try again."));
  $("details").setAttribute("aria-busy", "false");
  for (const key of ["search", "league", "position", "history", "reset-filters", "share-player", "model-button", "menu-model"]) $(key).disabled = true;
}

$("retry").onclick = () => init().catch(showLoadError);
window.addEventListener("hashchange", () => {
  const player = data?.players.find((p) => p.id === +location.hash.slice(1));
  if (player) selectPlayer(player);
});
document.fonts.ready.then(drawChart);
init().catch(showLoadError);
