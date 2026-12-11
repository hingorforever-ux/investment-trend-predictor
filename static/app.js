let horizon = "short";
let currentTicker = "AAPL";

const $ = (id) => document.getElementById(id);
const statusEl = $("status"), resultEl = $("result");

function setStatus(msg, isError) {
  statusEl.textContent = msg;
  statusEl.className = "status" + (isError ? " error" : "");
}

async function analyse() {
  const ticker = $("ticker").value.trim().toUpperCase();
  if (!ticker) return;
  currentTicker = ticker;
  setStatus("Fetching live price history for " + ticker + " …");
  resultEl.hidden = true;
  try {
    const res = await fetch("/api/analyze?ticker=" + encodeURIComponent(ticker) + "&horizon=" + horizon);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || ("Request failed: " + res.status));
    render(data);
    setStatus("Done — data as of " + data.as_of + (data.cached ? " (cached, refreshed every 30 min)." : " (freshly fetched)."));
  } catch (e) {
    setStatus("Error: " + e.message, true);
  }
}

function render(d) {
  resultEl.hidden = false;
  $("r-ticker").textContent = d.ticker + " · " + (d.horizon === "short" ? "Short-term" : "Long-term");
  const sign = d.change >= 0 ? "+" : "";
  $("r-price").textContent = "$" + d.price.toFixed(2) + "  (" + sign + d.change.toFixed(2) + ", " + sign + d.change_pct.toFixed(2) + "%)";
  $("r-asof").textContent = "As of " + d.as_of + " · " + d.bars + " bars";
  const v = $("r-verdict");
  v.textContent = d.verdict;
  v.className = "verdict " + (d.score >= 20 ? "up" : d.score <= -20 ? "down" : "neutral");
  $("r-score").textContent = "Consensus score: " + d.score + " / 100";
  $("r-votes").textContent = d.bullish + " bullish · " + d.bearish + " bearish · " + d.neutral + " neutral (30 indicators)";
  $("r-gauge-fill").style.width = "100%";
  $("r-gauge-mark").style.left = ((d.score + 100) / 2) + "%";

  const tbody = $("r-indicators");
  tbody.innerHTML = "";
  d.indicators.forEach((ind) => {
    const tr = document.createElement("tr");
    const voteCls = ind.vote > 0 ? "vote-bull" : ind.vote < 0 ? "vote-bear" : "vote-neutral";
    const voteTxt = ind.vote > 0 ? "▲ Bullish (+1)" : ind.vote < 0 ? "▼ Bearish (−1)" : "— Neutral (0)";
    tr.innerHTML = "<td>" + ind.name + "</td><td>" + ind.value + "</td><td class='" + voteCls + "'>" + voteTxt + "</td>";
    const expl = document.createElement("tr");
    expl.className = "expl";
    expl.innerHTML = "<td colspan='3'>" + ind.explanation + "</td>";
    expl.hidden = true;
    tr.style.cursor = "pointer";
    tr.onclick = () => { expl.hidden = !expl.hidden; };
    tbody.appendChild(tr);
    tbody.appendChild(expl);
  });
  drawChart(d.chart);
}

function drawChart(chart) {
  const canvas = $("chart");
  const ctx = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);
  const closes = chart.close, vols = chart.volume;
  const all = closes.concat(chart.sma20.filter((x) => x !== null), chart.sma50.filter((x) => x !== null));
  const lo = Math.min(...all), hi = Math.max(...all);
  const maxV = Math.max(...vols);
  const pad = 30, chartH = H - 70;
  const x = (i) => pad + (i / (closes.length - 1)) * (W - pad * 2);
  const y = (v) => 10 + (1 - (v - lo) / (hi - lo || 1)) * chartH;
  // volume
  ctx.fillStyle = "#334155";
  vols.forEach((v, i) => {
    const h = (v / maxV) * 40;
    ctx.fillRect(x(i) - 1, H - 10 - h, 2, h);
  });
  const line = (series, color, width) => {
    ctx.strokeStyle = color; ctx.lineWidth = width; ctx.beginPath();
    let started = false;
    series.forEach((v, i) => {
      if (v === null || v === undefined) return;
      if (!started) { ctx.moveTo(x(i), y(v)); started = true; }
      else ctx.lineTo(x(i), y(v));
    });
    ctx.stroke();
  };
  line(chart.sma50, "#38bdf8", 1.5);
  line(chart.sma20, "#f59e0b", 1.5);
  line(closes, "#ffffff", 2);
}

$("search-form").addEventListener("submit", (e) => { e.preventDefault(); analyse(); });
$("btn-short").onclick = () => { horizon = "short"; $("btn-short").classList.add("active"); $("btn-long").classList.remove("active"); analyse(); };
$("btn-long").onclick = () => { horizon = "long"; $("btn-long").classList.add("active"); $("btn-short").classList.remove("active"); analyse(); };

analyse();
