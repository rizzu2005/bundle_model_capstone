const DAY_MS = 86_400_000;
const isoDate = (time) => new Date(time).toISOString().slice(0, 10);

function operationalDays({ cycles, orders, losses }) {
  const datedCycles = cycles.filter((cycle) => !cycle.datesNeedReview);
  const byCycle = new Map(datedCycles.map((cycle) => [cycle.id, new Map()]));
  const totals = new Map();

  function entriesFor(entries, date) {
    if (!entries.has(date)) entries.set(date, {
      date, sales_kg: null, revenue: null, purchases_kg: null, purchase_cost: null,
      stock_kg: null, losses: null, source: "app",
    });
    return entries.get(date);
  }

  for (const cycle of datedCycles) {
    const day = entriesFor(byCycle.get(cycle.id), cycle.startedAt);
    day.purchases_kg = cycle.totalKg;
    day.purchase_cost = cycle.totalCapital;
  }
  for (const order of orders) {
    const entries = byCycle.get(order.cycleId);
    if (!entries || order.type !== "customer" || !order.date) continue;
    const day = entriesFor(entries, order.date);
    day.sales_kg = (day.sales_kg ?? 0) + order.totalKg;
    day.revenue = (day.revenue ?? 0) + order.totalPrice;
  }
  for (const loss of losses) {
    const entries = byCycle.get(loss.cycleId);
    if (!entries || !loss.date) continue;
    const day = entriesFor(entries, loss.date);
    day.losses = (day.losses ?? 0) + loss.kg;
  }
  for (const cycle of datedCycles) {
    let stock = cycle.totalKg;
    for (const entry of [...byCycle.get(cycle.id).values()].sort((a, b) => a.date.localeCompare(b.date))) {
      stock -= (entry.sales_kg ?? 0) + (entry.losses ?? 0);
      const day = entriesFor(totals, entry.date);
      day.stock_kg = (day.stock_kg ?? 0) + Math.max(0, stock);
      day.stockScope = [...(day.stockScope ?? []), cycle.id];
      for (const key of ["sales_kg", "revenue", "purchases_kg", "purchase_cost", "losses"]) {
        if (entry[key] !== null) day[key] = (day[key] ?? 0) + entry[key];
      }
    }
  }
  return [...totals.values()].map((row) => ({ ...row, stockScope: row.stockScope.sort().join(",") }));
}

function weeklyHistory(daily) {
  const weeks = new Map();
  for (const row of daily) {
    const time = Date.parse(row.date);
    const weekday = new Date(time).getUTCDay() || 7;
    const monday = isoDate(time - (weekday - 1) * DAY_MS);
    const key = `${monday}:${row.source}`;
    if (!weeks.has(key)) weeks.set(key, {
      date: row.date, weekStart: monday, source: row.source,
      purchases_kg: null, sales_kg: null, purchase_cost: null, revenue: null,
    });
    const total = weeks.get(key);
    for (const field of ["purchases_kg", "sales_kg", "purchase_cost", "revenue"]) {
      if (row[field] !== null) total[field] = (total[field] ?? 0) + row[field];
    }
  }
  return [...weeks.values()].map((week) => ({
    ...week,
    sell_price: week.sales_kg ? week.revenue / week.sales_kg : null,
    buy_price: week.purchases_kg ? week.purchase_cost / week.purchases_kg : null,
  }));
}

export function chartHistory(reference, dashboard, source, period) {
  const ds = reference.map((row) => ({
    ...row, source: "ds", losses: row.shrinkage_kg + row.mortality_kg,
  })).sort((a, b) => a.date.localeCompare(b.date));
  const cutoff = ds.at(-1)?.date;
  const app = source === "ds" ? [] : operationalDays(dashboard);
  const rows = (source === "app" ? app : [...ds, ...app.filter((row) => !cutoff || row.date > cutoff)])
    .sort((a, b) => a.date.localeCompare(b.date));
  const end = rows.at(-1)?.date;
  const start = end && period !== "all" ? isoDate(Date.parse(end) - (Number(period) - 1) * DAY_MS) : null;
  const daily = start ? rows.filter((row) => row.date >= start) : rows;
  return { daily, weekly: weeklyHistory(daily), cutoff };
}
