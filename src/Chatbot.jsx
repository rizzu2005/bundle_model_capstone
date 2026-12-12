import { useEffect, useRef, useState } from "react";
import { Bot, CalendarDays, ChevronRight, CircleHelp, Info, Layers3, Lightbulb, Menu, MessageSquareText, Send, Sparkles, Target, Trash2, TrendingUp, UserRound } from "lucide-react";
import { createOrderId, requestApi } from "./api";
import { predictionAppearance } from "./predictionAppearance";
import "./chatbot.css";

const SUGGESTIONS = [
  "Bagaimana kondisi usaha saya hari ini?",
  "Apakah saya diprediksi untung di akhir siklus?",
  "Apa yang harus saya lakukan jika stok menumpuk?",
  "Berapa rekomendasi pembelian untuk siklus berikutnya?",
];

function historyHeaders() {
  const key = "apm-advisor-session";
  let session = localStorage.getItem(key);
  if (!/^[a-f0-9]{64}$/.test(session ?? "")) {
    session = Array.from(crypto.getRandomValues(new Uint8Array(32)), (byte) =>
      byte.toString(16).padStart(2, "0")).join("");
    localStorage.setItem(key, session);
  }
  return { Authorization: `Bearer ${session}` };
}

function inlineText(text) {
  return text.split(/(\*\*[^*]+\*\*|__[^_]+__|`[^`]+`|\*[^*\n]+\*|(?<!\w)_[^_\n]+_(?!\w))/g).map((part, index) => {
    if (part.startsWith("**") || part.startsWith("__")) return <strong key={index}>{part.slice(2, -2)}</strong>;
    if (part.startsWith("`") && part.endsWith("`")) return <code key={index}>{part.slice(1, -1)}</code>;
    if ((part.startsWith("*") && part.endsWith("*")) || (part.startsWith("_") && part.endsWith("_"))) {
      return <em key={index}>{part.slice(1, -1)}</em>;
    }
    return part;
  });
}

function tableCells(line) {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());
}

function isTableSeparator(line) {
  const cells = tableCells(line);
  return cells.length > 0 && cells.every((cell) => /^:?-{3,}:?$/.test(cell));
}

const LIMIT_QUESTION = /\b(?:jaminan|menjamin|kepastian|pasti|akurasi|akurat|andalan|keterbatasan|batasan|keandalan|seberapa yakin)\b/i;
const ROUTINE_PREDICTION_NOTE = String.raw`(?:hasil\s+)?prediksi\s+(?:bukan(?:\s+merupakan)?\s+fakta(?:\s+atau\s+jaminan\s+laba\s+aktual)?|tidak\s+menjamin\s+(?:keuntungan|laba)\s+aktual|merupakan\s+perkiraan,\s+bukan\s+jaminan\s+laba\s+aktual)`;
const PARENTHETICAL_PREDICTION_NOTE = new RegExp(String.raw`[ \t]*\(\s*${ROUTINE_PREDICTION_NOTE}[.!]?\s*\)`, "gi");
const STANDALONE_PREDICTION_NOTE = new RegExp(String.raw`(?:^|(?<=[.!?\n]))[ \t]*(?:[-*][ \t]+)?${ROUTINE_PREDICTION_NOTE}(?:[.!?]|(?=\n|$))`, "gi");
const SOURCE_PATH = String.raw`(?:[A-Za-z]:[/\\]|[/\\])?(?:[\w.-]+[/\\])*`;
const INTERNAL_DISPLAY_TERMS = [
  [/\btim\s+(?:DS|AE)(?:\s+dan\s+(?:tim\s+)?(?:DS|AE))?\b/gi, "sumber pencatatan"],
  [/`?(?:(?:GET|POST|PATCH|DELETE|PUT)\s+)?(?:https?:\/\/[^/\s`]+)?\/api\/v\d+(?:\/[\w.{}-]+)*(?:\?[^\s)`]+)?`?/gi, "pencatatan usaha"],
  [new RegExp("`?" + SOURCE_PATH + String.raw`pembelian_bersih\.csv\b` + "`?", "gi"), "riwayat pembelian"],
  [new RegExp("`?" + SOURCE_PATH + String.raw`dataset_harian_bersih\.csv\b` + "`?", "gi"), "riwayat pencatatan usaha"],
  [new RegExp("`?" + SOURCE_PATH + String.raw`(?:dataset_dummy_[\w.-]+\.(?:csv|xlsx)|dummy_harian)\b` + "`?", "gi"), "data simulasi"],
  [new RegExp("`?" + SOURCE_PATH + String.raw`[\w.-]+\.(?:joblib|pkl|onnx)\b` + "`?", "gi"), "hasil prediksi"],
  [new RegExp("`?" + SOURCE_PATH + String.raw`[\w.-]+\.(?:csv|parquet|json|sql|py|jsx?|tsx?)\b` + "`?", "gi"), "data yang tersedia"],
  [new RegExp("`?" + SOURCE_PATH + String.raw`(?:dashboard[/\\]dash(?:[/\\][\w.-]+)*|(?:src|migrations)[/\\][\w./\\-]+)` + "`?", "gi"), "pencatatan usaha"],
  [/\b(?:stock_ledger|actual\.current_stock)\b/gi, "catatan stok"],
  [/\b(?:stock_losses_effective|actual\.stock_losses)\b/gi, "catatan susut dan kematian"],
  [/\b(?:business\.cycles|cycle_days|active_cycle_id|cycle_id|current_day)\b/gi, "data siklus"],
  [/\b(?:PostgreSQL\s+)?(?:actual\.orders|orders)\b/gi, "catatan pesanan"],
  [/\b(?:price_lists|business\.price_list)\b/gi, "daftar harga"],
  [/\bactual\.sales\b/gi, "catatan penjualan"],
  [/\b(?:predictions|estimated_profit_pct|estimated_profit_rp|input_through_day|model_name|model_artifact|prediction_model)\b/gi, "hasil prediksi"],
  [/\b(?:chat_sessions|chat_turns)\b/gi, "riwayat percakapan"],
  [/\b(?:legacy_import|project_datasets|DATA_TERPILIH_JSON)\b/gi, "pencatatan usaha"],
  [/\b(?:data_contract|backend|PostgreSQL|SQL|database|basis data)\b/gi, "sistem pencatatan"],
  [/\bpembelian_bersih\b/gi, "riwayat pembelian"],
  [/\bdataset_harian_bersih\b/gi, "riwayat pencatatan usaha"],
  [/\b(?:dataset_dummy_[\w]+|dataset dummy harian)\b/gi, "data simulasi"],
  [/`[A-Za-z][\w.]*(?:_[\w.]+|[a-z][A-Z][\w.]*)[\w.]*`/g, "informasi pencatatan"],
  [/\b[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+\b/g, "informasi pencatatan"],
];
const DISPLAY_TERMS = [
  [/\bsaldo buku\b/gi, "sisa stok tercatat"],
  [/\bstatus prediksi ML\b/gi, "status prediksi"],
  [/\bhari input prediksi\b/gi, "hari prediksi"],
  [/\bestimasi profit ML\b/gi, "estimasi keuntungan"],
  [/\bprediksi (?:machine learning|ML)\b/gi, "prediksi"],
  [/\bmortalitas\b/gi, "ayam mati"],
  [/\bdata historis\b/gi, "riwayat pencatatan"],
  [/\bprofit\b/gi, "keuntungan"],
  [/\brevenue\b/gi, "pendapatan"],
  [/\bforecasting\b/gi, "perkiraan"],
  [/\bloss\b/gi, "kerugian"],
  [/\bstock\b/gi, "stok"],
];
const MODEL_NAME = String.raw`(?:linear[ _-]*regression|regresi\s+lini?[ea]r|random[ _-]*forest(?:[ _-]*regressor)?|gradient[ _-]*boosting(?:[ _-]*regressor)?|xgboost|xgbregressor|lightgbm|catboost|time[ _-]*series|sarima|arima|prophet|lstm|machine[ _-]*learning(?:\s*\(ML\))?|ML)`;
const MODEL_DAY = new RegExp(String.raw`\(\s*${MODEL_NAME}(?:\s*\(terpisah\))?\s+(hari\s+(?:ke[- ]?)?\d+)\s*\)`, "gi");
const MODEL_TERMS = [
  [/\bperkiraan\s*\(estimasi\)(?=\s*:)/gi, "prediksi"],
  [new RegExp(String.raw`\bberdasarkan\s+(?:pemodelan|model(?:\s+prediksi)?)(?:\s+${MODEL_NAME}(?:\s*\(terpisah\))?)?\b`, "gi"), "berdasarkan data pencatatan"],
  [new RegExp(String.raw`\b${MODEL_NAME}(?:\s*\(terpisah\))?(?!\w)`, "gi"), "perkiraan"],
  [/\b[\w.-]+\.joblib\b/gi, "hasil prediksi"],
  [/\b(?:model prediksi|pemodelan)\b/gi, "perkiraan"],
  [/\b(?:nama\s+)?algoritma\b/gi, "cara membuat perkiraan"],
];

function advisorText(text, explainLimits = false) {
  const normalized = [...INTERNAL_DISPLAY_TERMS, ...DISPLAY_TERMS, ...MODEL_TERMS].reduce((result, [pattern, replacement]) =>
    result.replace(pattern, (term) => /^[A-Z]/.test(term)
      ? replacement[0].toUpperCase() + replacement.slice(1) : replacement),
  String(text ?? "").replace(MODEL_DAY, (_, day) => day[0].toUpperCase() + day.slice(1).toLowerCase()))
    .replace(/(\bkerugian\s+sebesar\s+)[−-](?=\d+[.,]?\d*\s*%)/gi, "$1")
    .replace(/(\bkerugian\s+sebesar\s+[\d.,]+\s*%)\s+dengan\s+status\s+prediksi\s+rugi\b/gi, "$1");
  return explainLimits ? normalized : normalized
    .replace(PARENTHETICAL_PREDICTION_NOTE, "")
    .replace(STANDALONE_PREDICTION_NOTE, "")
    .trim();
}

function renderFormattedMessage(text) {
  const lines = String(text ?? "").split(/\r?\n/);
  const blocks = [];
  let paragraph = [];
  let index = 0;
  let nextNumber = 1;

  function flushParagraph() {
    if (paragraph.length) {
      blocks.push({ type: "paragraph", lines: paragraph });
      paragraph = [];
    }
  }

  while (index < lines.length) {
    const line = lines[index];
    const nextLine = lines[index + 1];
    if (line.trim().startsWith("|") && nextLine && isTableSeparator(nextLine)) {
      flushParagraph();
      const headers = tableCells(line);
      index += 2;
      const rows = [];
      while (index < lines.length && lines[index].trim().startsWith("|")) {
        rows.push(tableCells(lines[index]));
        index += 1;
      }
      blocks.push({ type: "table", headers, rows });
      continue;
    }

    const listMatch = line.match(/^\s*(?:([-*+])|(\d+)[.)])\s+(.+)$/);
    if (listMatch) {
      flushParagraph();
      const ordered = listMatch[2] !== undefined;
      const start = ordered ? Math.max(nextNumber, Number(listMatch[2])) : undefined;
      const items = [];
      while (index < lines.length) {
        const itemMatch = lines[index].match(/^\s*(?:([-*+])|(\d+)[.)])\s+(.+)$/);
        if (!itemMatch || (itemMatch[2] !== undefined) !== ordered) break;
        items.push(itemMatch[3]);
        index += 1;
      }
      blocks.push({ type: "list", ordered, start, items });
      nextNumber = ordered ? start + items.length : 1;
      continue;
    }

    const headingMatch = line.trim().match(/^(?:#{1,6}\s+(.+?)\s*#*|\*\*([^*]+)\*\*:?)$/);
    if (headingMatch) {
      flushParagraph();
      blocks.push({ type: "heading", text: headingMatch[1] ?? headingMatch[2] });
      nextNumber = 1;
      index += 1;
      continue;
    }

    if (!line.trim()) {
      flushParagraph();
      index += 1;
      continue;
    }
    paragraph.push(line);
    index += 1;
  }
  flushParagraph();

  function renderBlock(block, blockIndex) {
    if (block.type === "list") {
      const List = block.ordered ? "ol" : "ul";
      return (
        <List className="apm-chatbot__list" key={blockIndex} start={block.start}>
          {block.items.map((item, itemIndex) => <li key={itemIndex}>{inlineText(item)}</li>)}
        </List>
      );
    }
    if (block.type === "table") {
      return (
        <div className="apm-chatbot__table-wrap" key={blockIndex}>
          <table className="apm-chatbot__table">
            <thead>
              <tr>{block.headers.map((cell, cellIndex) => <th key={cellIndex}>{inlineText(cell)}</th>)}</tr>
            </thead>
            <tbody>
              {block.rows.map((row, rowIndex) => (
                <tr key={rowIndex}>
                  {block.headers.map((_header, cellIndex) => (
                    <td key={cellIndex}>{inlineText(row[cellIndex] ?? "")}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    }
    return <p key={blockIndex}>{inlineText(block.lines.join("\n"))}</p>;
  }

  const sections = [{ title: "", blocks: [] }];
  for (const block of blocks) {
    if (block.type === "heading") sections.push({ title: block.text, blocks: [] });
    else sections.at(-1).blocks.push(block);
  }
  return sections.map(({ title, blocks: content }, index) => {
    if (!title) return content.map(renderBlock);
    const recommendation = /rekomendasi|saran|catatan/i.test(title);
    return <section key={index} className={`advisor-reply-card${recommendation ? " advisor-reply-card--accent" : ""}`}>
      <h4>{recommendation && <Lightbulb size={15} aria-hidden="true" />}{inlineText(title)}</h4>
      {content.map(renderBlock)}
    </section>;
  });
}

const amount = new Intl.NumberFormat("id-ID", { maximumFractionDigits: 3 });
const unavailable = "Belum tersedia";
const kg = (value) => value == null ? unavailable : `${amount.format(value)} kg`;
const birds = (value) => value == null ? unavailable : `${amount.format(value)} ekor`;
const rupiah = (value) => value == null ? unavailable : `Rp ${amount.format(value)}`;
const predictionPercent = (prediction) => prediction?.estimated_profit_pct == null
  ? null : `${amount.format(prediction.estimated_profit_pct)}%`;

function ReplyCard({ title, accent = false, children, predictionTone }) {
  return <section className={`advisor-reply-card${accent ? " advisor-reply-card--accent" : ""}${predictionTone ? " prediction-card" : ""}`} data-prediction-tone={predictionTone}>
    <h4>{accent && <Lightbulb size={15} aria-hidden="true" />}{title}</h4>
    {children}
  </section>;
}

function PredictionBadge({ prediction }) {
  return <strong className="advisor-prediction-badge" data-status={prediction?.status}>{prediction?.status ?? unavailable}</strong>;
}

function StockValue({ cycle }) {
  if (cycle?.stock_birds == null) return kg(cycle?.stock_kg);
  return birds(cycle.stock_birds);
}

function SalesLine({ sales }) {
  if (!sales || sales.kg == null && sales.revenue == null && !sales.orders) return "Belum ada penjualan tercatat.";
  return [sales.orders != null && `${sales.orders} pesanan`, sales.birds != null && birds(sales.birds),
    sales.kg != null && kg(sales.kg), sales.revenue != null && rupiah(sales.revenue)].filter(Boolean).join(" · ");
}

function LossLine({ cycle }) {
  if (cycle?.shrinkage == null && cycle?.mortality == null) return "Belum dicatat";
  return `Susut: ${cycle.shrinkage == null ? "belum dicatat" : kg(cycle.shrinkage)} · Mati: ${cycle.mortality == null ? "belum dicatat" : kg(cycle.mortality)}`;
}

const ANALYSIS_COLUMNS = {
  date: ["Tanggal / periode", (value) => value],
  status: ["Pencatatan", (value) => value],
  orders: ["Pesanan", (value) => amount.format(value)],
  birds: ["Ayam terjual", birds],
  kg: ["Berat terjual", kg],
  revenue: ["Pendapatan aktual", rupiah],
  capital: ["Modal pembelian", rupiah],
  initial_birds: ["Stok awal", birds],
  initial_kg: ["Berat stok awal", kg],
  stock_kg: ["Sisa stok tercatat (kg)", kg],
  stock_birds: ["Sisa stok tercatat (ekor)", birds],
  shrinkage: ["Susut tercatat", kg],
  mortality: ["Ayam mati tercatat", kg],
  prediction_status: ["Status prediksi", (value) => value],
  prediction_day: ["Hari prediksi", (value) => amount.format(value)],
  profit_rp: ["Estimasi keuntungan", rupiah],
  profit_pct: ["Persentase prediksi", (value) => `${amount.format(value)}%`],
  sell_price: ["Harga jual rata-rata", (value) => `${rupiah(value)}/kg`],
  buy_price: ["Harga beli rata-rata", (value) => `${rupiah(value)}/kg`],
};

function analysisValue(key, value) {
  return value == null ? unavailable : ANALYSIS_COLUMNS[key][1](value);
}

const monthPeriod = new Intl.DateTimeFormat("id-ID", { month: "long", year: "numeric", timeZone: "UTC" });

function AnalysisTable({ rows, kind }) {
  const monthly = kind === "historical-monthly";
  const rowLabel = (label) => monthly && /^\d{4}-(0[1-9]|1[0-2])$/.test(label)
    ? monthPeriod.format(new Date(`${label}-01T00:00:00Z`)) : label;
  const columns = Object.keys(ANALYSIS_COLUMNS).filter((key) =>
    rows.some((row) => row[key] != null) || (kind === "day" && ["revenue", "stock_kg", "prediction_status"].includes(key)),
  );
  return <div className="apm-chatbot__table-wrap" tabIndex={0} role="region" aria-label="Tabel hasil analisis">
    <table className="apm-chatbot__table">
      {rows.length === 1 ? <>
        <thead><tr><th scope="col">Indikator</th><th scope="col">{rowLabel(rows[0].label)}</th></tr></thead>
        <tbody>{columns.map((key) => <tr key={key}><th scope="row">{ANALYSIS_COLUMNS[key][0]}</th><td>{analysisValue(key, rows[0][key])}</td></tr>)}</tbody>
      </> : <>
        <thead><tr><th scope="col">{monthly ? "Periode" : "Cakupan"}</th>{columns.map((key) => <th key={key} scope="col">{ANALYSIS_COLUMNS[key][0]}</th>)}</tr></thead>
        <tbody>{rows.map((row, index) => <tr key={index}><th scope="row">{rowLabel(row.label)}</th>{columns.map((key) => <td key={key}>{analysisValue(key, row[key])}</td>)}</tr>)}</tbody>
      </>}
    </table>
  </div>;
}

function ProfitComparison({ rows }) {
  const [before, after] = rows;
  if (!Number.isFinite(before?.profit_pct) || !Number.isFinite(after?.profit_pct)) return null;
  const label = ({ profit_pct, prediction_status }) => {
    const percent = analysisValue("profit_pct", profit_pct).replace(/^-/, "−");
    return prediction_status ? `${percent} (${prediction_status})` : percent;
  };
  const trend = after.profit_pct > before.profit_pct ? "naik" : "turun";
  return <li>{before.profit_pct === after.profit_pct
    ? `Estimasi keuntungan tetap di ${label(after)}.`
    : `Estimasi keuntungan ${trend} dari ${label(before)} menjadi ${label(after)}.`}</li>;
}

function AnalysisCards({ presentation, reply }) {
  const { title, kind, rows, notes, changes, ranking, historical, total } = presentation;
  return <>
    <ReplyCard title={title}>
      {rows.length > 0 && <AnalysisTable rows={rows} kind={kind} />}
      {total && <p><strong>Total periode:</strong> <SalesLine sales={total} /></p>}
      {ranking && <p>{ranking.lowest ? "Terendah" : "Tertinggi"} untuk {ANALYSIS_COLUMNS[ranking.metric][0].toLocaleLowerCase("id-ID")}: {ranking.labels.join(", ")} ({analysisValue(ranking.metric, ranking.value)}).</p>}
      {notes.map((note) => <p key={note}>{advisorText(note)}</p>)}
    </ReplyCard>
    {Object.keys(changes).length > 0 && <ReplyCard title={`Perubahan dari ${rows[0].label} ke ${rows[1].label}`}>
      <ul className="apm-chatbot__list">{Object.entries(changes).map(([key, change]) => key === "profit_pct" ? <ProfitComparison key={key} rows={rows} /> : <li key={key}>
        {ANALYSIS_COLUMNS[key][0]}: {change.difference > 0 ? "+" : ""}{analysisValue(key, change.difference)}
        {change.percent == null ? " · persentase tidak tersedia karena nilai awal nol" : ` (${change.percent > 0 ? "+" : ""}${amount.format(change.percent)}%)`}
      </li>)}</ul>
    </ReplyCard>}
    {historical?.length > 0 && <ReplyCard title="Riwayat Penjualan Bulanan">
      <p>Data historis penjualan, terpisah dari pencatatan siklus pada aplikasi.</p>
      <AnalysisTable rows={historical} kind="historical-monthly" />
    </ReplyCard>}
    <ReplyCard title="Evaluasi dan saran" accent>{renderFormattedMessage(reply)}</ReplyCard>
  </>;
}

function AdvisorData({ presentation, reply }) {
  if (presentation.topic === "analysis") return <AnalysisCards presentation={presentation} reply={reply} />;
  const { topic, cycle, previous, availability } = presentation;
  const day = cycle?.day ? ` — Hari ${cycle.day}` : "";
  const cycleName = cycle ? `${cycle.name}${day}` : null;
  const missingCycle = availability === "cycle_not_found" ? "Siklus yang diminta belum ditemukan." : "Belum ada siklus aktif.";
  const prediction = cycle?.prediction;
  const forecast = predictionAppearance(prediction?.status, prediction?.estimated_profit_pct, prediction?.estimated_profit_rp);
  const predictionDetail = forecast.status
    ? [predictionPercent(prediction), prediction.estimated_profit_rp != null && rupiah(prediction.estimated_profit_rp)].filter(Boolean).join(" · ")
    : "";
  const badge = forecast.status ? prediction : null;
  const advice = renderFormattedMessage(reply);

  if (topic === "profit") return <>
    <ReplyCard title="Hasil prediksi" predictionTone={forecast.tone}>
      <p><PredictionBadge prediction={badge} />{predictionDetail && <span className="prediction-figure">{` · ${predictionDetail}`}</span>}</p>
      {prediction?.input_through_day && <p>Menggunakan catatan sampai Hari {prediction.input_through_day}.</p>}
      {!cycle && <p>{missingCycle}</p>}
    </ReplyCard>
    <ReplyCard title="Estimasi aritmetika"><p>Estimasi aritmetika belum tersedia.</p></ReplyCard>
    <ReplyCard title="Catatan" accent>{advice}</ReplyCard>
  </>;

  if (topic === "purchase") {
    const next = presentation.next_cycle_name || "Siklus Berikutnya";
    return <>
      <ReplyCard title={`Persiapan ${next}`}>
        {cycle ? <>
          <p><strong>Data siklus berjalan ({cycle.name})</strong></p>
          <ul className="apm-chatbot__list">
            <li>Hari pencatatan: {cycle.day > 0 ? `Hari ${cycle.day}` : "Belum tersedia"}</li>
            <li>Total pesanan: {cycle.total?.orders == null ? unavailable : cycle.total.orders === 0
              ? "Belum ada pesanan tercatat" : `${amount.format(cycle.total.orders)} pesanan`}</li>
            <li>Total ayam terjual: {birds(cycle.total?.birds)}</li>
            <li>Total berat terjual: {kg(cycle.total?.kg)}</li>
            <li>Total pendapatan: {rupiah(cycle.total?.revenue)}</li>
            <li>Stok awal: {birds(cycle.initial_birds)}</li>
            <li>Sisa stok tercatat: <StockValue cycle={cycle} /></li>
            <li>Susut dan ayam mati: <LossLine cycle={cycle} /></li>
            {predictionDetail && <li>Perkiraan hasil siklus: {forecast.status} · {predictionDetail}</li>}
          </ul>
        </> : <p>Belum ada siklus aktif.</p>}
        {previous ? <p><strong>{cycle ? "Siklus sebelumnya yang sudah selesai" : "Siklus terakhir yang sudah selesai"} ({previous.name})</strong> · <SalesLine sales={previous.total} /></p>
          : <p>Belum ada siklus selesai dalam riwayat yang tersedia.</p>}
      </ReplyCard>
      <ReplyCard title={`Rekomendasi Pembelian ${next}`} accent>{advice}</ReplyCard>
    </>;
  }

  if (topic === "stock") return <>
    <ReplyCard title="Data aktual pencatatan">
      <ul className="apm-chatbot__list">
        <li>{cycleName ?? missingCycle}</li>
        <li>Hari ini: <SalesLine sales={cycle?.today} /></li>
        <li>Total siklus: <SalesLine sales={cycle?.total} /></li>
        <li>Sisa stok: <StockValue cycle={cycle} />{cycle?.stock_birds != null && cycle?.stock_kg != null && ` · ${kg(cycle.stock_kg)}`}</li>
        <li>Susut dan mati: <LossLine cycle={cycle} /></li>
      </ul>
    </ReplyCard>
    <ReplyCard title="Saran tindakan" accent>{advice}</ReplyCard>
  </>;

  const sales = topic === "today" ? cycle?.today : cycle?.total;
  return <>
    <ReplyCard title={topic === "today" ? `Berikut ringkasan kondisi usaha Anda hari ini${cycleName ? ` (${cycleName})` : ""}:` : `Ringkasan hasil siklus${cycleName ? ` (${cycleName})` : ""}`}>
      {!cycle && <p>{missingCycle}</p>}
      <div className="advisor-metrics">
        <div className="advisor-metric"><TrendingUp size={19} aria-hidden="true" /><div><span>{topic === "today" ? "Penjualan Hari Ini" : "Penjualan Siklus"}</span><strong>{rupiah(sales?.revenue)}</strong><small><SalesLine sales={sales} /></small></div></div>
        <div className="advisor-metric"><Layers3 size={19} aria-hidden="true" /><div><span>Sisa Stok</span><strong><StockValue cycle={cycle} /></strong><small>{cycle?.stock_birds != null && cycle?.stock_kg != null && `${kg(cycle.stock_kg)} · `}Stok awal {birds(cycle?.initial_birds)}</small></div></div>
        <div className="advisor-metric prediction-card" data-prediction-tone={forecast.tone}><Target size={19} aria-hidden="true" /><div><span className="prediction-figure">Estimasi Hasil Siklus</span><PredictionBadge prediction={badge} /><small className={predictionDetail ? "prediction-figure" : undefined}>{predictionDetail || "Prediksi belum tersedia"}</small></div></div>
      </div>
      {topic === "cycle" && <ul className="apm-chatbot__list"><li>Modal pembelian: {rupiah(cycle?.capital)}</li><li>Susut dan mati: <LossLine cycle={cycle} /></li></ul>}
    </ReplyCard>
    <ReplyCard title="Rekomendasi:" accent>{advice}</ReplyCard>
  </>;
}

export default function Chatbot({ hidden, onOpenMenu, cycleName, cycleDay, hasPrediction, Modal }) {
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [showClearConfirmation, setShowClearConfirmation] = useState(false);
  const [clearError, setClearError] = useState("");
  const [clearing, setClearing] = useState(false);
  const [historyState, setHistoryState] = useState("loading");
  const [historyError, setHistoryError] = useState("");
  const [before, setBefore] = useState(null);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const messagesContainerRef = useRef(null);
  const conversationRef = useRef(null);
  const clearButtonRef = useRef(null);
  const draftInputRef = useRef(null);
  const pendingRequest = useRef(false);
  const initialLoad = useRef(false);
  const revision = useRef(0);
  const retryTurn = useRef(null);
  const scrollPosition = useRef(null);
  const cycleLabel = `${cycleName} · ${cycleDay > 0 ? `Hari ${cycleDay}` : "Belum dimulai"}`;
  const suggestions = [...SUGGESTIONS, "Rangkum hasil siklus aktif untuk saya."];

  useEffect(() => {
    const container = messagesContainerRef.current;
    if (!container || hidden) return;
    container.scrollTop = scrollPosition.current == null
      ? container.scrollHeight
      : container.scrollHeight - scrollPosition.current;
    scrollPosition.current = null;
  }, [messages, busy, error, hidden]);

  async function loadHistory() {
    setHistoryState("loading");
    try {
      const page = await requestApi("/chat/history", { headers: historyHeaders() });
      if (!Number.isSafeInteger(page.revision) || page.revision < 0 || !Array.isArray(page.messages)) {
        throw new Error("Format riwayat dari layanan tidak sesuai.");
      }
      revision.current = page.revision;
      setMessages(page.messages);
      setBefore(page.before);
      setError("");
      setHistoryError("");
      setHistoryState("ready");
      return page;
    } catch (failure) {
      setHistoryError(failure.status === 404
        ? "Layanan riwayat belum tersedia. Coba muat ulang beberapa saat lagi."
        : "Riwayat percakapan gagal dimuat. Coba lagi.");
      setHistoryState("failed");
      return null;
    }
  }

  useEffect(() => {
    if (hidden || initialLoad.current) return;
    initialLoad.current = true;
    void loadHistory();
  }, [hidden]);

  async function loadOlder() {
    setLoadingOlder(true);
    try {
      const page = await requestApi(`/chat/history?before=${before}`, { headers: historyHeaders() });
      if (page.revision !== revision.current) {
        await loadHistory();
        return;
      }
      const container = messagesContainerRef.current;
      if (container) scrollPosition.current = container.scrollHeight - container.scrollTop;
      setMessages((current) => [...page.messages, ...current]);
      setBefore(page.before);
    } catch {
      setError("Pesan sebelumnya gagal dimuat. Coba lagi.");
    } finally {
      setLoadingOlder(false);
    }
  }

  function closeClearConfirmation() {
    if (pendingRequest.current) return;
    setClearError("");
    setShowClearConfirmation(false);
    clearButtonRef.current?.focus();
  }

  async function confirmClearConversation() {
    if (pendingRequest.current) return;
    pendingRequest.current = true;
    setClearing(true);
    setClearError("");
    try {
      const result = await requestApi("/chat/history", { method: "DELETE", headers: historyHeaders() });
      revision.current = result.revision;
      retryTurn.current = null;
      setMessages([]);
      setBefore(null);
      setDraft("");
      setError("");
      setShowClearConfirmation(false);
    } catch (failure) {
      setClearError(failure.message);
    } finally {
      pendingRequest.current = false;
      setClearing(false);
    }
  }

  async function sendMessage(value, topic = null) {
    const text = value.trim();
    if (!text || pendingRequest.current || showClearConfirmation || historyState === "loading" || loadingOlder) return;
    pendingRequest.current = true;

    let currentMessages = messages;
    if (historyState === "failed") {
      const restored = await loadHistory();
      if (!restored) {
        setDraft(text);
        pendingRequest.current = false;
        return;
      }
      currentMessages = restored.messages;
    }

    if (retryTurn.current?.text !== text || retryTurn.current.revision !== revision.current) {
      retryTurn.current = { text, revision: revision.current, id: createOrderId() };
    }
    const turn = retryTurn.current;
    const pending = [...currentMessages, { role: "user", text, id: `${turn.id}-user` }];
    setMessages(pending);
    setDraft("");
    setError("");
    setBusy(true);
    if (topic != null && window.matchMedia("(max-width: 800px)").matches) {
      conversationRef.current?.scrollIntoView({ block: "start" });
    }
    try {
      const result = await requestApi("/chat", {
        method: "POST",
        headers: { ...historyHeaders(), "X-Chat-Turn": `${turn.revision}:${turn.id}` },
        body: { message: text, history: [], conversation_id: null },
      });
      if (result?.success !== true || typeof result.reply !== "string") {
        throw new Error(result?.error?.message || "Chatbot tidak dapat memberikan jawaban. Coba lagi.");
      }
      revision.current = result.revision;
      retryTurn.current = null;
      setMessages((current) => [...current, {
        id: `${result.revision}-model`, role: "model", text: result.reply, presentation: result.presentation,
      }]);
    } catch (requestError) {
      setMessages((current) => current.slice(0, -1));
      setDraft(text);
      setError(requestError instanceof Error ? requestError.message : "Pesan gagal dikirim. Coba lagi.");
      if (requestError.status === 409) {
        setHistoryError("Riwayat berubah di tab lain. Muat ulang untuk melanjutkan.");
        setHistoryState("failed");
      }
    } finally {
      pendingRequest.current = false;
      setBusy(false);
    }
  }

  return (
    <section className="apm-chatbot-page" aria-label="AI Business Advisor" hidden={hidden}>
      <header className="apm-chatbot-page__heading">
        <div className="apm-chatbot-page__title">
          <button type="button" className="icon-button menu-toggle" aria-label="Buka menu" onClick={onOpenMenu}>
            <Menu size={20} />
          </button>
          <Sparkles className="apm-chatbot-page__title-icon" size={27} aria-hidden="true" />
          <div>
            <h1>AI Business Advisor</h1>
            <p>Asisten AI yang membantu menganalisis hasil pencatatan, menjawab pertanyaan, dan memberi rekomendasi untuk usaha ayam Anda.</p>
          </div>
        </div>
        <div className="apm-chatbot-page__cycle">
          <CalendarDays size={16} aria-hidden="true" />
          <span>{cycleLabel}</span>
        </div>
      </header>

      <div className="apm-chatbot-page__layout">
        <aside className="apm-chatbot-page__suggestions" aria-label="Contoh pertanyaan">
          <div className="apm-chatbot-page__suggestion-heading">
            <CircleHelp size={21} aria-hidden="true" />
            <h2>Contoh Pertanyaan</h2>
          </div>
          <p>Pilih pertanyaan untuk melihat analisis dari data siklus aktif.</p>
          <div className="apm-chatbot-page__suggestion-list">
            {suggestions.map((suggestion, index) => (
              <button
                type="button"
                className="apm-chatbot-page__suggestion"
                key={suggestion}
                onClick={() => sendMessage(suggestion, index)}
                disabled={busy || historyState === "loading" || loadingOlder || clearing}
              >
                <span>{suggestion}</span>
                <ChevronRight size={17} aria-hidden="true" />
              </button>
            ))}
          </div>
        </aside>

        <section ref={conversationRef} className="apm-chatbot-page__conversation" aria-label="Percakapan dengan AI Business Advisor">
          <header className="apm-chatbot-page__conversation-header">
            <div className="apm-chatbot-page__notice">
              <Info size={15} aria-hidden="true" />
              <span>{historyState === "loading" ? "Memuat riwayat" : busy ? "Memproses pertanyaan" : error ? "Permintaan terakhir gagal" : "Analisis berdasarkan data pencatatan"} · {hasPrediction ? "Prediksi tercatat" : "Prediksi belum tersedia"}</span>
            </div>
            <button
              type="button"
              className="apm-chatbot-page__clear"
              ref={clearButtonRef}
              onClick={() => setShowClearConfirmation(true)}
              disabled={busy || clearing || loadingOlder || historyState !== "ready" || messages.length === 0}
            >
              <Trash2 size={14} aria-hidden="true" />
              <span>Hapus Percakapan</span>
            </button>
          </header>

          <div className="apm-chatbot-page__messages" aria-live="polite" ref={messagesContainerRef}>
            {historyState === "loading" && <p className="apm-chatbot-page__status" role="status">Memuat riwayat percakapan…</p>}
            {historyState === "failed" && <div className="apm-chatbot-page__status">
              <p role="alert">{historyError}</p>
              <button type="button" className="button button-outline" onClick={loadHistory}>Muat ulang riwayat</button>
            </div>}
            {before != null && historyState === "ready" && <button type="button" className="button button-outline"
              onClick={loadOlder} disabled={loadingOlder || busy || clearing}>
              {loadingOlder ? "Memuat…" : "Muat pesan sebelumnya"}
            </button>}
            {historyState === "ready" && messages.length === 0 && (
              <div className="apm-chatbot-page__empty">
                <span className="apm-chatbot-page__empty-icon"><MessageSquareText size={40} aria-hidden="true" /></span>
                <strong>Belum ada percakapan</strong>
                <p>Pilih contoh pertanyaan atau tulis pertanyaan tentang penjualan, stok, dan estimasi siklus.</p>
              </div>
            )}
            {messages.map((message, index) => {
              const question = messages[index - 1]?.text ?? "";
              const reply = message.role === "model"
                ? advisorText(message.text, LIMIT_QUESTION.test(question)) : null;
              return (
              <div className={`apm-chatbot__message apm-chatbot__message--${message.role}`} key={message.id}>
                {message.role === "model" && <span className="apm-chatbot-page__avatar"><Bot size={16} aria-hidden="true" /></span>}
                <div className="apm-chatbot__message-content">
                  <strong className="advisor-message-label">{message.role === "user" ? "Anda" : "Business Advisor"}</strong>
                  {message.role === "user" ? <p>{message.text}</p> : <>
                    {message.presentation ? <AdvisorData presentation={message.presentation} reply={reply} /> : renderFormattedMessage(reply)}
                  </>}
                </div>
                {message.role === "user" && <span className="apm-chatbot-page__avatar"><UserRound size={16} aria-hidden="true" /></span>}
              </div>
              );
            })}
            {busy && <p className="apm-chatbot-page__status" role="status">Menyiapkan jawaban…</p>}
            {error && <p className="apm-chatbot-page__error" role="alert">{error}</p>}
          </div>

          <form className="apm-chatbot-page__form" onSubmit={(event) => { event.preventDefault(); void sendMessage(draft); }}>
            <textarea
              ref={draftInputRef}
              aria-label="Pesan untuk chatbot"
              maxLength={2000}
              placeholder="Tanyakan sesuatu tentang usaha Anda…"
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={(event) => {
                if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
                event.preventDefault();
                void sendMessage(draft);
              }}
              disabled={busy || clearing}
              rows={1}
            />
            <button type="submit" aria-label="Kirim pesan" disabled={busy || clearing || loadingOlder || historyState === "loading" || !draft.trim()}>
              <Send size={17} />
            </button>
          </form>
        </section>
      </div>
      {!hidden && showClearConfirmation && (
        <Modal title="Hapus Percakapan?" variant="cycle-settings" onClose={closeClearConfirmation}>
          <p>Apakah Anda yakin ingin menghapus seluruh percakapan dengan AI Business Advisor? Percakapan yang telah dihapus tidak dapat dikembalikan.</p>
          {clearError && <p className="apm-chatbot-page__error" role="alert">{clearError}</p>}
          <div className="date-editor-actions">
            <button className="button date-editor-cancel" type="button" onClick={closeClearConfirmation} disabled={clearing} autoFocus>Batal</button>
            <button className="button button-green" type="button" onClick={confirmClearConversation} disabled={clearing}>Hapus Percakapan</button>
          </div>
        </Modal>
      )}
    </section>
  );
}
