"use strict";

const COLORS = {
  ink: "#1d231f",
  muted: "#667069",
  line: "#d7ded3",
  green: "#16784f",
  red: "#b53632",
  blue: "#286a9c",
  amber: "#a76514",
  surface: "#ffffff",
};

const controls = [
  {
    id: "sigma",
    label: "Volatility",
    min: 0,
    max: 0.08,
    step: 0.001,
    value: 0.025,
    format: (v) => v.toFixed(3),
    hint: "Higher volatility makes inventory more dangerous.",
  },
  {
    id: "baseHalfSpread",
    label: "Base half spread",
    min: 0.005,
    max: 0.15,
    step: 0.005,
    value: 0.035,
    format: (v) => v.toFixed(3),
    hint: "Wider quotes earn more per fill but trade less often.",
  },
  {
    id: "skewCoefficient",
    label: "Inventory skew",
    min: 0,
    max: 0.015,
    step: 0.001,
    value: 0.003,
    format: (v) => v.toFixed(3),
    hint: "Skew shifts quotes away from the side that grows risk.",
  },
  {
    id: "inventoryPenalty",
    label: "Inventory spread penalty",
    min: 0,
    max: 0.006,
    step: 0.0005,
    value: 0.001,
    format: (v) => v.toFixed(4),
    hint: "Adds spread as position gets larger.",
  },
  {
    id: "maxInventory",
    label: "Max inventory",
    min: 3,
    max: 60,
    step: 1,
    value: 20,
    format: (v) => Math.round(v).toString(),
    hint: "At the limit, the risky quote side turns off.",
  },
  {
    id: "latency",
    label: "Fair value latency",
    min: 0,
    max: 20,
    step: 1,
    value: 2,
    format: (v) => `${Math.round(v)} steps`,
    hint: "Latency makes the estimate lag the true value.",
  },
  {
    id: "probInformed",
    label: "Informed flow",
    min: 0,
    max: 0.6,
    step: 0.02,
    value: 0.12,
    format: (v) => `${Math.round(v * 100)}%`,
    hint: "Informed traders trade when your quote is stale.",
  },
  {
    id: "probNoTrade",
    label: "No-trade probability",
    min: 0.05,
    max: 0.75,
    step: 0.02,
    value: 0.38,
    format: (v) => `${Math.round(v * 100)}%`,
    hint: "More quiet steps mean lower fill rate.",
  },
  {
    id: "fairValueNoise",
    label: "Fair value noise",
    min: 0,
    max: 0.08,
    step: 0.002,
    value: 0.012,
    format: (v) => v.toFixed(3),
    hint: "Noisy estimates can make quotes accidentally aggressive.",
  },
  {
    id: "speed",
    label: "Playback speed",
    min: 1,
    max: 40,
    step: 1,
    value: 10,
    format: (v) => `${Math.round(v)}x`,
    hint: "Controls only the animation speed.",
  },
];

const presets = {
  baseline: {
    sigma: 0.012,
    baseHalfSpread: 0.03,
    skewCoefficient: 0,
    inventoryPenalty: 0,
    maxInventory: 50,
    latency: 0,
    probInformed: 0,
    probNoTrade: 0.35,
    fairValueNoise: 0,
    speed: 10,
  },
  inventory: {
    sigma: 0.025,
    baseHalfSpread: 0.025,
    skewCoefficient: 0.001,
    inventoryPenalty: 0.0005,
    maxInventory: 8,
    latency: 1,
    probInformed: 0.08,
    probNoTrade: 0.25,
    fairValueNoise: 0.012,
    speed: 10,
  },
  adverse: {
    sigma: 0.05,
    baseHalfSpread: 0.02,
    skewCoefficient: 0,
    inventoryPenalty: 0,
    maxInventory: 30,
    latency: 10,
    probInformed: 0.4,
    probNoTrade: 0.3,
    fairValueNoise: 0.005,
    speed: 10,
  },
  defensive: {
    sigma: 0.045,
    baseHalfSpread: 0.075,
    skewCoefficient: 0.005,
    inventoryPenalty: 0.002,
    maxInventory: 15,
    latency: 3,
    probInformed: 0.32,
    probNoTrade: 0.3,
    fairValueNoise: 0.01,
    speed: 10,
  },
};

const els = {
  controls: document.querySelector("#controls"),
  presetSelect: document.querySelector("#presetSelect"),
  playButton: document.querySelector("#playButton"),
  stepButton: document.querySelector("#stepButton"),
  burstButton: document.querySelector("#burstButton"),
  resetButton: document.querySelector("#resetButton"),
  metricStep: document.querySelector("#metricStep"),
  metricPnl: document.querySelector("#metricPnl"),
  metricInventory: document.querySelector("#metricInventory"),
  metricFillRate: document.querySelector("#metricFillRate"),
  liveFairValue: document.querySelector("#liveFairValue"),
  liveEstimate: document.querySelector("#liveEstimate"),
  liveBid: document.querySelector("#liveBid"),
  liveAsk: document.querySelector("#liveAsk"),
  liveHalfSpread: document.querySelector("#liveHalfSpread"),
  liveSkew: document.querySelector("#liveSkew"),
  bidState: document.querySelector("#bidState"),
  askState: document.querySelector("#askState"),
  riskState: document.querySelector("#riskState"),
  spreadCapture: document.querySelector("#spreadCapture"),
  inventoryPnl: document.querySelector("#inventoryPnl"),
  adverseSelection: document.querySelector("#adverseSelection"),
  tradeCount: document.querySelector("#tradeCount"),
  eventTitle: document.querySelector("#eventTitle"),
  eventText: document.querySelector("#eventText"),
  insightList: document.querySelector("#insightList"),
  tradeTape: document.querySelector("#tradeTape"),
  realWorldText: document.querySelector("#realWorldText"),
  priceChart: document.querySelector("#priceChart"),
  inventoryChart: document.querySelector("#inventoryChart"),
  pnlChart: document.querySelector("#pnlChart"),
  inventoryRiskLabel: document.querySelector("#inventoryRiskLabel"),
  drawdownLabel: document.querySelector("#drawdownLabel"),
};

let params = {};
let state;
let running = false;
let timer = null;

function createRng(seed) {
  let t = seed >>> 0;
  return function rand() {
    t += 0x6d2b79f5;
    let x = t;
    x = Math.imul(x ^ (x >>> 15), x | 1);
    x ^= x + Math.imul(x ^ (x >>> 7), x | 61);
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

function normal(rng) {
  const u1 = Math.max(rng(), 1e-12);
  const u2 = Math.max(rng(), 1e-12);
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

function initControls() {
  params = Object.fromEntries(controls.map((control) => [control.id, control.value]));
  els.controls.innerHTML = controls
    .map(
      (control) => `
        <div class="control-row">
          <div class="control-label">
            <label for="${control.id}">${control.label}</label>
            <strong id="${control.id}Value">${control.format(control.value)}</strong>
          </div>
          <input
            id="${control.id}"
            type="range"
            min="${control.min}"
            max="${control.max}"
            step="${control.step}"
            value="${control.value}"
          />
          <p class="hint">${control.hint}</p>
        </div>
      `,
    )
    .join("");

  for (const control of controls) {
    const input = document.querySelector(`#${control.id}`);
    input.addEventListener("input", () => {
      params[control.id] = Number(input.value);
      document.querySelector(`#${control.id}Value`).textContent = control.format(params[control.id]);
      syncProbabilityBounds();
      rebuildStaticQuotes();
      render();
    });
  }
}

function syncProbabilityBounds() {
  const maxInformed = Math.min(0.95 - params.probNoTrade, 0.6);
  if (params.probInformed > maxInformed) {
    params.probInformed = maxInformed;
    const informedInput = document.querySelector("#probInformed");
    informedInput.value = params.probInformed;
    document.querySelector("#probInformedValue").textContent =
      `${Math.round(params.probInformed * 100)}%`;
  }
}

function applyPreset(name) {
  const next = presets[name];
  for (const [key, value] of Object.entries(next)) {
    params[key] = value;
    const input = document.querySelector(`#${key}`);
    const control = controls.find((item) => item.id === key);
    input.value = value;
    document.querySelector(`#${key}Value`).textContent = control.format(value);
  }
  resetSimulation();
}

function resetSimulation() {
  const rng = createRng(42);
  state = {
    rng,
    t: 0,
    fairValue: 100,
    fairValues: [100],
    estimates: [100],
    bids: [99.97],
    asks: [100.03],
    cash: 0,
    inventory: 0,
    mtm: 0,
    runningMax: 0,
    drawdown: 0,
    spreadCapture: 0,
    inventoryPnl: 0,
    adverseSelection: 0,
    tradeCount: 0,
    bidHitCount: 0,
    askLiftCount: 0,
    tradingEnabled: true,
    tape: [],
    rows: [],
    lastEvent: {
      title: "Ready",
      text: "The market maker is waiting for the first order.",
      order: "none",
    },
  };
  rebuildStaticQuotes();
  render();
}

function rebuildStaticQuotes() {
  if (!state) return;
  const quote = makeQuote(currentEstimate(), recentVolatility(), state.inventory);
  state.bids[state.bids.length - 1] = quote.bid;
  state.asks[state.asks.length - 1] = quote.ask;
}

function currentEstimate() {
  const latency = Math.round(params.latency);
  let base;
  if (latency === 0) {
    base = state.fairValue;
  } else {
    const lastIdx = state.fairValues.length - 1;
    const currentIsRecorded = Math.abs(state.fairValues[lastIdx] - state.fairValue) < 1e-12;
    const idx = currentIsRecorded
      ? Math.max(0, lastIdx - latency)
      : Math.max(0, state.fairValues.length - latency);
    base = state.fairValues[idx];
  }
  return base + normal(state.rng) * params.fairValueNoise;
}

function recentVolatility() {
  const values = state.fairValues;
  const start = Math.max(1, values.length - 50);
  const changes = [];
  for (let i = start; i < values.length; i += 1) {
    changes.push(values[i] - values[i - 1]);
  }
  if (changes.length < 2) return 0;
  const mean = changes.reduce((sum, value) => sum + value, 0) / changes.length;
  const variance =
    changes.reduce((sum, value) => sum + (value - mean) ** 2, 0) / (changes.length - 1);
  return Math.sqrt(Math.max(0, variance));
}

function makeQuote(estimate, volatility, inventory) {
  const halfSpread = Math.max(
    0.01,
    params.baseHalfSpread + 0.8 * volatility + params.inventoryPenalty * Math.abs(inventory),
  );
  const skew = params.skewCoefficient * inventory;
  let bid = estimate - halfSpread - skew;
  let ask = estimate + halfSpread - skew;
  if (!state.tradingEnabled) {
    bid = null;
    ask = null;
  }
  if (inventory >= Math.round(params.maxInventory)) bid = null;
  if (inventory <= -Math.round(params.maxInventory)) ask = null;
  return { bid, ask, halfSpread, skew };
}

function sampleOrder(quote) {
  if (quote.bid === null && quote.ask === null) return "none";
  const draw = state.rng();
  const probNoTrade = params.probNoTrade;
  const probInformed = params.probInformed;
  const probUninformed = Math.max(0, 1 - probNoTrade - probInformed);
  if (draw < probNoTrade) return "none";
  if (draw < probNoTrade + probUninformed) return sampleUninformed(quote);
  return sampleInformed(quote);
}

function sampleUninformed(quote) {
  const fillProbability = 0.15 + 0.85 * Math.exp(-quote.halfSpread / 0.08);
  if (state.rng() > fillProbability) return "none";
  const wantsToBuy = state.rng() < 0.5;
  if (wantsToBuy && quote.ask !== null) return "customer_buy";
  if (!wantsToBuy && quote.bid !== null) return "customer_sell";
  if (quote.ask !== null) return "customer_buy";
  if (quote.bid !== null) return "customer_sell";
  return "none";
}

function sampleInformed(quote) {
  if (quote.ask !== null && state.fairValue > quote.ask) return "customer_buy";
  if (quote.bid !== null && state.fairValue < quote.bid) return "customer_sell";
  return "none";
}

function stepSimulation() {
  const previousFairValue = state.fairValue;
  const previousMtm = state.mtm;
  const inventoryStart = state.inventory;

  state.fairValue += params.sigma * normal(state.rng);
  const estimate = currentEstimate();
  const quote = makeQuote(estimate, recentVolatility(), state.inventory);
  const order = sampleOrder(quote);
  let tradePrice = null;
  let spreadCapture = 0;
  let explanation;

  if (order === "customer_buy" && quote.ask !== null) {
    tradePrice = quote.ask;
    state.cash += quote.ask;
    state.inventory -= 1;
    state.askLiftCount += 1;
    state.tradeCount += 1;
    spreadCapture = tradePrice - estimate;
    explanation =
      "A customer bought from the ask. You sold one unit, cash increased, and inventory moved shorter.";
  } else if (order === "customer_sell" && quote.bid !== null) {
    tradePrice = quote.bid;
    state.cash -= quote.bid;
    state.inventory += 1;
    state.bidHitCount += 1;
    state.tradeCount += 1;
    spreadCapture = estimate - tradePrice;
    explanation =
      "A customer sold into the bid. You bought one unit, cash decreased, and inventory moved longer.";
  } else {
    explanation =
      "No trade printed. Either no order arrived, the quote was too wide, or the informed trader had no edge.";
  }

  state.spreadCapture += spreadCapture;
  const inventoryPnl = inventoryStart * (state.fairValue - previousFairValue);
  state.inventoryPnl += inventoryPnl;
  const adverse = computeAdverse(order, tradePrice);
  state.adverseSelection += adverse;
  state.mtm = state.cash + state.inventory * state.fairValue;
  const pnlChange = state.mtm - previousMtm;
  state.runningMax = Math.max(state.runningMax, state.mtm);
  state.drawdown = state.mtm - state.runningMax;
  if (state.drawdown < -100) state.tradingEnabled = false;

  state.t += 1;
  state.fairValues.push(state.fairValue);
  state.estimates.push(estimate);
  state.bids.push(quote.bid);
  state.asks.push(quote.ask);
  state.rows.push({
    t: state.t,
    fairValue: state.fairValue,
    estimate,
    bid: quote.bid,
    ask: quote.ask,
    inventory: state.inventory,
    mtm: state.mtm,
    drawdown: state.drawdown,
    order,
    tradePrice,
    pnlChange,
  });

  const title = titleForOrder(order, tradePrice, adverse);
  state.lastEvent = {
    title,
    text: addCausality(explanation, pnlChange, spreadCapture, inventoryPnl, adverse),
    order,
  };
  if (order !== "none") {
    state.tape.unshift({
      t: state.t,
      order,
      tradePrice,
      pnlChange,
      adverse,
    });
    state.tape = state.tape.slice(0, 18);
  }
}

function computeAdverse(order, tradePrice) {
  if (tradePrice === null) return 0;
  if (order === "customer_buy") return state.fairValue - tradePrice;
  if (order === "customer_sell") return tradePrice - state.fairValue;
  return 0;
}

function titleForOrder(order, tradePrice, adverse) {
  if (order === "customer_buy") {
    return adverse > 0
      ? `Ask lifted at ${formatPrice(tradePrice)} but fair value was higher`
      : `Ask lifted at ${formatPrice(tradePrice)}`;
  }
  if (order === "customer_sell") {
    return adverse > 0
      ? `Bid hit at ${formatPrice(tradePrice)} but fair value was lower`
      : `Bid hit at ${formatPrice(tradePrice)}`;
  }
  return "No fill";
}

function addCausality(base, pnlChange, spreadCapture, inventoryPnl, adverse) {
  const parts = [base];
  if (spreadCapture > 0) {
    parts.push(`Quoted edge added about ${formatMoney(spreadCapture)}.`);
  }
  if (Math.abs(inventoryPnl) > 0.005) {
    parts.push(`Existing inventory marked ${formatSignedMoney(inventoryPnl)} as fair value moved.`);
  }
  if (adverse > 0.005) {
    parts.push(`Adverse selection cost about ${formatMoney(adverse)} because the trade was against true value.`);
  }
  parts.push(`Step PnL was ${formatSignedMoney(pnlChange)}.`);
  return parts.join(" ");
}

function runBurst(count) {
  for (let i = 0; i < count; i += 1) {
    stepSimulation();
    if (!state.tradingEnabled) break;
  }
  render();
}

function setRunning(next) {
  running = next;
  els.playButton.textContent = running ? "Pause" : "Run";
  if (timer) clearInterval(timer);
  if (running) {
    timer = setInterval(() => {
      const count = Math.max(1, Math.round(params.speed / 4));
      runBurst(count);
      if (!state.tradingEnabled) setRunning(false);
    }, 120);
  }
}

function render() {
  const lastQuote = makeQuote(
    state.estimates[state.estimates.length - 1],
    recentVolatility(),
    state.inventory,
  );
  const fillRate = state.t === 0 ? 0 : state.tradeCount / state.t;
  els.metricStep.textContent = state.t.toLocaleString();
  els.metricPnl.textContent = formatMoney(state.mtm);
  els.metricPnl.className = state.mtm >= 0 ? "positive" : "negative";
  els.metricInventory.textContent = state.inventory.toString();
  els.metricFillRate.textContent = `${(fillRate * 100).toFixed(1)}%`;
  els.liveFairValue.textContent = formatPrice(state.fairValue);
  els.liveEstimate.textContent = formatPrice(state.estimates[state.estimates.length - 1]);
  els.liveBid.textContent = lastQuote.bid === null ? "Off" : formatPrice(lastQuote.bid);
  els.liveAsk.textContent = lastQuote.ask === null ? "Off" : formatPrice(lastQuote.ask);
  els.liveHalfSpread.textContent = lastQuote.halfSpread.toFixed(3);
  els.liveSkew.textContent = lastQuote.skew.toFixed(3);
  els.bidState.textContent = lastQuote.bid === null ? "No" : "Yes";
  els.askState.textContent = lastQuote.ask === null ? "No" : "Yes";
  els.riskState.textContent = state.tradingEnabled ? "Trading" : "Stopped";
  els.spreadCapture.textContent = formatMoney(state.spreadCapture);
  els.inventoryPnl.textContent = formatMoney(state.inventoryPnl);
  els.adverseSelection.textContent = formatMoney(state.adverseSelection);
  els.tradeCount.textContent = state.tradeCount.toLocaleString();
  els.eventTitle.textContent = state.lastEvent.title;
  els.eventText.textContent = state.lastEvent.text;
  els.inventoryRiskLabel.textContent = `${state.inventory} / ${Math.round(params.maxInventory)}`;
  els.drawdownLabel.textContent = formatMoney(state.drawdown);
  els.drawdownLabel.className = state.drawdown < 0 ? "negative" : "";
  renderInsights(lastQuote);
  renderTape();
  renderCharts();
}

function renderInsights(quote) {
  const inventoryAbs = Math.abs(state.inventory);
  const limit = Math.round(params.maxInventory);
  const items = [];
  if (state.inventory !== 0 && params.skewCoefficient === 0) {
    items.push("Inventory is not flat, but skew is disabled, so quotes do not lean against the position.");
  } else if (state.inventory > 0) {
    items.push(`Long inventory shifts both quotes lower by ${quote.skew.toFixed(3)} to encourage selling.`);
  } else if (state.inventory < 0) {
    items.push(`Short inventory shifts both quotes higher by ${Math.abs(quote.skew).toFixed(3)} to encourage buying.`);
  } else {
    items.push("Flat inventory means the quote is centered mostly on the fair-value estimate.");
  }
  if (params.probInformed > 0.25) {
    items.push("High informed flow means fills are more likely when the quote is stale or mispriced.");
  } else if (params.probInformed === 0) {
    items.push("With no informed flow, spread capture is mostly limited by inventory drift and volatility.");
  } else {
    items.push("Some informed flow is present, so stale quotes can still be picked off.");
  }
  if (params.latency >= 5) {
    items.push("Latency is high enough that the estimate can lag fast fair-value moves.");
  }
  if (inventoryAbs >= limit * 0.8) {
    items.push("Inventory is close to the limit, so one side of the market may turn off soon.");
  }
  if (!state.tradingEnabled) {
    items.push("The drawdown kill switch stopped quoting, matching a real risk-control workflow.");
  }
  els.insightList.innerHTML = items.map((item) => `<li>${item}</li>`).join("");
  els.realWorldText.textContent = realWorldText();
}

function realWorldText() {
  if (!state.tradingEnabled) {
    return "In production, a kill switch would stop quoting or widen aggressively until risk is reviewed.";
  }
  if (params.probInformed > 0.3 && params.latency > 5) {
    return "This resembles a fast market where better-informed participants hit stale quotes before the market maker updates.";
  }
  if (Math.abs(state.inventory) > params.maxInventory * 0.6) {
    return "A real desk would skew, hedge, or reduce quote size because inventory PnL can dominate spread capture.";
  }
  if (params.baseHalfSpread > 0.08) {
    return "Wide markets protect against adverse selection, but customers trade less often because the quote is expensive.";
  }
  return "The model removes queue position and fees so the spread, inventory, latency, and selection tradeoff is easier to see.";
}

function renderTape() {
  if (state.tape.length === 0) {
    els.tradeTape.innerHTML = '<div class="tape-row"><span class="tag none">None</span><span>No trades yet</span><strong>$0.00</strong></div>';
    return;
  }
  els.tradeTape.innerHTML = state.tape
    .map((trade) => {
      const isBuy = trade.order === "customer_buy";
      const tag = isBuy ? "Ask" : "Bid";
      const cls = isBuy ? "buy" : "sell";
      const text = isBuy ? "Customer bought from MM" : "Customer sold to MM";
      return `
        <div class="tape-row">
          <span class="tag ${cls}">${tag}</span>
          <span>t=${trade.t} ${text} @ ${formatPrice(trade.tradePrice)}</span>
          <strong class="${trade.pnlChange >= 0 ? "positive" : "negative"}">
            ${formatSignedMoney(trade.pnlChange)}
          </strong>
        </div>
      `;
    })
    .join("");
}

function renderCharts() {
  const maxPoints = 240;
  const start = Math.max(0, state.fairValues.length - maxPoints);
  const series = {
    fair: state.fairValues.slice(start),
    estimate: state.estimates.slice(start),
    bid: state.bids.slice(start),
    ask: state.asks.slice(start),
    inventory: state.rows.slice(Math.max(0, state.rows.length - maxPoints)).map((row) => row.inventory),
    pnl: state.rows.slice(Math.max(0, state.rows.length - maxPoints)).map((row) => row.mtm),
    drawdown: state.rows.slice(Math.max(0, state.rows.length - maxPoints)).map((row) => row.drawdown),
  };
  if (series.inventory.length === 0) series.inventory = [0];
  if (series.pnl.length === 0) series.pnl = [0];
  if (series.drawdown.length === 0) series.drawdown = [0];

  renderLineChart(els.priceChart, [
    { values: series.fair, color: COLORS.ink },
    { values: series.estimate, color: COLORS.blue },
    { values: series.bid, color: COLORS.green },
    { values: series.ask, color: COLORS.red },
  ]);
  renderLineChart(els.inventoryChart, [
    { values: series.inventory, color: COLORS.amber },
    { values: new Array(series.inventory.length).fill(params.maxInventory), color: COLORS.red, dash: true },
    { values: new Array(series.inventory.length).fill(-params.maxInventory), color: COLORS.red, dash: true },
  ]);
  renderLineChart(els.pnlChart, [
    { values: series.pnl, color: COLORS.green },
    { values: series.drawdown, color: COLORS.red },
  ]);
}

function renderLineChart(svg, lines) {
  const width = 900;
  const height = svg.id === "priceChart" ? 330 : 250;
  const pad = { left: 42, right: 16, top: 18, bottom: 30 };
  const innerWidth = width - pad.left - pad.right;
  const innerHeight = height - pad.top - pad.bottom;
  const values = lines.flatMap((line) => line.values).filter((value) => Number.isFinite(value));
  let min = Math.min(...values);
  let max = Math.max(...values);
  if (!Number.isFinite(min) || !Number.isFinite(max)) {
    min = 0;
    max = 1;
  }
  if (min === max) {
    min -= 1;
    max += 1;
  }
  const padding = (max - min) * 0.08;
  min -= padding;
  max += padding;

  const yFor = (value) => pad.top + innerHeight - ((value - min) / (max - min)) * innerHeight;
  const xFor = (idx, length) => pad.left + (idx / Math.max(1, length - 1)) * innerWidth;
  const grid = [0, 0.33, 0.66, 1].map((ratio) => {
    const y = pad.top + ratio * innerHeight;
    const value = max - ratio * (max - min);
    return `
      <line x1="${pad.left}" y1="${y}" x2="${pad.left + innerWidth}" y2="${y}" stroke="${COLORS.line}" />
      <text x="${pad.left - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="${COLORS.muted}">
        ${value.toFixed(2)}
      </text>
    `;
  });
  const paths = lines
    .map((line) => {
      const points = line.values
        .map((value, idx) => {
          if (!Number.isFinite(value)) return null;
          return `${xFor(idx, line.values.length).toFixed(2)},${yFor(value).toFixed(2)}`;
        })
        .filter(Boolean)
        .join(" ");
      return `<polyline points="${points}" fill="none" stroke="${line.color}" stroke-width="2" ${
        line.dash ? 'stroke-dasharray="6 5"' : ""
      } />`;
    })
    .join("");
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.innerHTML = `
    <rect x="0" y="0" width="${width}" height="${height}" fill="${COLORS.surface}" />
    <rect x="${pad.left}" y="${pad.top}" width="${innerWidth}" height="${innerHeight}" fill="none" stroke="${COLORS.line}" />
    ${grid.join("")}
    ${paths}
  `;
}

function formatPrice(value) {
  return Number.isFinite(value) ? value.toFixed(2) : "Off";
}

function formatMoney(value) {
  const sign = value < 0 ? "-" : "";
  return `${sign}$${Math.abs(value).toFixed(2)}`;
}

function formatSignedMoney(value) {
  return `${value >= 0 ? "+" : "-"}$${Math.abs(value).toFixed(2)}`;
}

els.playButton.addEventListener("click", () => setRunning(!running));
els.stepButton.addEventListener("click", () => runBurst(1));
els.burstButton.addEventListener("click", () => runBurst(250));
els.resetButton.addEventListener("click", resetSimulation);
els.presetSelect.addEventListener("change", () => applyPreset(els.presetSelect.value));

initControls();
applyPreset("baseline");
