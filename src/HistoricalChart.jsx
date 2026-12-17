import { useEffect, useRef, useState } from "react";
import { BarChart3 } from "lucide-react";
import ChartTooltip, { nearestChartPoint } from "./ChartTooltip.jsx";

const compact = new Intl.NumberFormat("id-ID", { notation: "compact", maximumFractionDigits: 2 });
const dateLabel = new Intl.DateTimeFormat("id-ID", { dateStyle: "medium", timeZone: "UTC" });
const sourceLabel = { ds: "Referensi historis", app: "Pencatatan aplikasi" };
const dayMs = 86_400_000;

export function historicalTimeAxis(daily, period) {
  if (!daily.length) return null;
  const first = new Date(daily[0].date);
  const last = new Date(daily.at(-1).date);

  if (period === "active") {
    const start = first.getTime();
    const end = last.getTime();
    return start === end ? { start: start - dayMs / 2, end: end + dayMs / 2 } : { start, end };
  }

  if (period === "all") {
    return {
      start: Date.UTC(first.getUTCFullYear(), first.getUTCMonth(), 1),
      end: Date.UTC(last.getUTCFullYear(), last.getUTCMonth() + 1, 1),
    };
  }

  const days = Number(period) - 1;
  const end = last.getTime();
  const start = end - days * dayMs;
  return { start, end };
}

export default function HistoricalChart({ title, data, series, format, axis, wide = false }) {
  const plot = useRef(null);
  const [width, setWidth] = useState(620);
  const [selection, setSelection] = useState(null);
  const hasData = data.length > 0;
  useEffect(() => {
    if (!hasData || !plot.current) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(1, entry.contentRect.width)));
    observer.observe(plot.current);
    return () => observer.disconnect();
  }, [hasData]);

  const height = 230;
  const left = 48;
  const right = Math.max(left, width - 18);
  const top = 18;
  const bottom = height - 31;
  const values = series.flatMap(({ key }) => data.map((item) => item[key]).filter(Number.isFinite));
  const min = Math.min(0, ...values);
  const max = Math.max(1, ...values) * 1.12;
  const dates = data.map((row) => Date.parse(row.date));
  const timeX = (time) => left + (right - left) * (time - axis.start) / (axis.end - axis.start);
  const x = (index) => timeX(dates[index]);
  const y = (value) => bottom - (bottom - top) * (value - min) / (max - min);
  const active = selection?.index;
  const current = Number.isFinite(data[active]?.[selection?.key]) ? data[active] : null;
  const selectable = data.flatMap((row, index) => series.some(({ key }) => Number.isFinite(row[key])) ? [index] : []);
  const lastIndex = data.length - 1;
  const labelIndexes = hasData ? [0] : [];
  const labelGap = Math.max(43, (right - left) / 6);
  for (let i = 1; i < lastIndex; i += 1) {
    if (x(i) - x(labelIndexes.at(-1)) >= labelGap && x(lastIndex) - x(i) >= labelGap) labelIndexes.push(i);
  }
  if (lastIndex > 0) {
    if (x(lastIndex) - x(labelIndexes.at(-1)) < 43) labelIndexes.pop();
    labelIndexes.push(lastIndex);
  }

  function seriesPath(key) {
    return data.flatMap((item, index) => Number.isFinite(item[key]) ? [`${x(index)},${y(item[key])}`] : [])
      .map((point, index) => `${index ? "L" : "M"}${point}`).join(" ");
  }

  function selectPoint(event) {
    const points = data.flatMap((item, index) => series.flatMap(({ key }) =>
      Number.isFinite(item[key]) ? [{ index, key, x: x(index), y: y(item[key]) }] : []
    ));
    const point = nearestChartPoint(event, points);
    setSelection(point ? { index: point.index, key: point.key, pointer: { x: event.clientX, y: event.clientY } } : null);
  }

  return <section className={`panel chart-panel historical-chart${wide ? " historical-chart--wide" : ""}`}>
    <h3>{title}</h3>
    <div className="chart-legend">
      {series.map(({ key, label }, index) => <span key={key} className={`historical-series-${index}`}><i />{label}</span>)}
    </div>
    {hasData ? <div className="historical-chart__plot" ref={plot}>
      <svg viewBox={`0 0 ${width} ${height}`} tabIndex={0} role="group"
        aria-label={`${title}. Gunakan panah kiri atau kanan untuk membaca titik data.`}
        onPointerMove={(event) => { if (event.pointerType === "mouse") selectPoint(event); }}
        onPointerLeave={(event) => { if (event.pointerType === "mouse") setSelection(null); }}
        onClick={selectPoint} onBlur={() => setSelection(null)}
        onKeyDown={(event) => {
          if (event.key === "Escape") setSelection(null);
          if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
          event.preventDefault();
          if (!selectable.length) return;
          const position = selectable.indexOf(active);
          const next = selectable[position < 0 ? 0 : Math.max(0, Math.min(selectable.length - 1, position + (event.key === "ArrowRight" ? 1 : -1)))];
          setSelection({ index: next, key: series.find(({ key }) => Number.isFinite(data[next][key])).key });
        }}>
        {Array.from({ length: 5 }, (_, index) => min + (max - min) * index / 4).map((tick) => <g key={tick}>
          <line className="chart-grid-line" x1={left} x2={right} y1={y(tick)} y2={y(tick)} />
          <text x={0} y={y(tick)} dy=".35em">{compact.format(tick).replace(/\s*(?:ribu|rb)$/i, "k")}</text>
        </g>)}
        {series.map(({ key }, index) => <g key={key} className={`historical-series-${index}`}>
          <path d={seriesPath(key)} />
          {data.map((item, i) => Number.isFinite(item[key]) && <circle key={item.date} cx={x(i)} cy={y(item[key])}
            r={active === i && selection.key === key ? 4.5 : data.length > 50 ? 2.1 : 3}
            className={key === "stock_kg" && (item.negative_stock || item[key] < 0) ? "historical-chart__anomaly" : undefined} />)}
        </g>)}
        {labelIndexes.map((i) => <text className="historical-chart__x-label" key={i} x={x(i)} y={height - 8} textAnchor="middle">
          {data[i].date.slice(5).split("-").reverse().join("/")}
        </text>)}
      </svg>
      {current && <ChartTooltip label={series.find(({ key }) => key === selection.key).label} value={current[selection.key]}
        format={format} source={sourceLabel[current.source]}
        heading={`${current.weekStart ? "Pekan " : ""}${dateLabel.format(new Date(current.weekStart ?? current.date))}`}
        x={x(active)} y={y(current[selection.key])} pointer={selection.pointer} />}
    </div> : <div className="chart-empty"><BarChart3 size={22} /><span>Data analisis belum tersedia.</span></div>}
  </section>;
}
