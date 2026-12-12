import { useEffect, useRef, useState } from "react";
import { BarChart3 } from "lucide-react";

const compact = new Intl.NumberFormat("id-ID", { notation: "compact", maximumFractionDigits: 2 });
const month = new Intl.DateTimeFormat("id-ID", { month: "short", timeZone: "UTC" });
const dateLabel = new Intl.DateTimeFormat("id-ID", { dateStyle: "medium", timeZone: "UTC" });

export default function HistoricalChart({ title, data, series, format, wide = false }) {
  const plot = useRef(null);
  const [width, setWidth] = useState(620);
  const [active, setActive] = useState(null);
  const hasData = data.length > 0;
  useEffect(() => {
    if (!hasData || !plot.current) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(1, entry.contentRect.width)));
    observer.observe(plot.current);
    return () => observer.disconnect();
  }, [hasData]);

  const height = 230;
  const left = 48;
  const right = width - 18;
  const top = 18;
  const bottom = height - 31;
  const values = series.flatMap(({ key }) => data.map((item) => item[key]));
  const min = Math.min(0, ...values);
  const max = Math.max(1, ...values) * 1.12;
  const x = (index) => data.length > 1 ? left + (right - left) * index / (data.length - 1) : (left + right) / 2;
  const y = (value) => bottom - (bottom - top) * (value - min) / (max - min);
  const labelCount = Math.min(data.length, width < 400 ? 4 : 7);
  const labelIndexes = Array.from({ length: labelCount }, (_, i) => Math.round(i * (data.length - 1) / Math.max(1, labelCount - 1)));
  const monthLabels = data.length > 1 && data[0].date.slice(0, 7) !== data.at(-1).date.slice(0, 7)
    && new Set(labelIndexes.map((i) => data[i].date.slice(0, 7))).size === labelIndexes.length;
  const current = data[active];

  function selectPoint(event) {
    const rect = event.currentTarget.getBoundingClientRect();
    const plotX = event.clientX - rect.left;
    setActive(Math.round(Math.max(0, Math.min(1, (plotX - left) / (right - left))) * (data.length - 1)));
  }

  return <section className={`panel chart-panel historical-chart${wide ? " historical-chart--wide" : ""}`}>
    <h3>{title}</h3>
    <div className="chart-legend">
      {series.map(({ key, label }, index) => <span key={key} className={`historical-series-${index}`}><i />{label}</span>)}
    </div>
    {data.length ? <div className="historical-chart__plot" ref={plot}>
      <svg viewBox={`0 0 ${width} ${height}`} tabIndex={0} role="group"
        aria-label={`${title}. Gunakan panah kiri atau kanan untuk membaca titik data.`}
        onPointerMove={(event) => { if (event.pointerType === "mouse") selectPoint(event); }}
        onPointerLeave={(event) => { if (event.pointerType === "mouse") setActive(null); }}
        onClick={selectPoint} onBlur={() => setActive(null)}
        onKeyDown={(event) => {
          if (event.key === "Escape") setActive(null);
          if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
          event.preventDefault();
          setActive((index) => index == null ? 0 : Math.min(data.length - 1, Math.max(0, index + (event.key === "ArrowRight" ? 1 : -1))));
        }}>
        {Array.from({ length: 5 }, (_, index) => min + (max - min) * index / 4).map((tick) => <g key={tick}>
          <line className="chart-grid-line" x1={left} x2={right} y1={y(tick)} y2={y(tick)} />
          <text x={0} y={y(tick)} dy=".35em">{compact.format(tick).replace(/\s*(?:ribu|rb)$/i, "k")}</text>
        </g>)}
        {series.map(({ key }, index) => <g key={key} className={`historical-series-${index}`}>
          <polyline points={data.map((item, i) => `${x(i)},${y(item[key])}`).join(" ")} />
          {data.map((item, i) => <circle key={item.week ?? item.date} cx={x(i)} cy={y(item[key])}
            r={active === i ? 4.5 : data.length > 50 ? 2.1 : 3}
            className={key === "stock_kg" && (item.negative_stock || item[key] < 0) ? "historical-chart__anomaly" : undefined} />)}
        </g>)}
        {labelIndexes.map((i) => <text key={i} x={x(i)} y={height - 8} textAnchor="middle">
          {monthLabels ? month.format(new Date(data[i].date)) : data[i].date.slice(5).split("-").reverse().join("/")}
        </text>)}
      </svg>
      {current && <div className="historical-chart__tooltip" role="status"
        style={{ left: Math.min(Math.max(x(active), 89), Math.max(89, width - 89)) }}>
        <strong>{current.week ? `${current.week} · ` : ""}{dateLabel.format(new Date(current.date))}</strong>
        {series.map(({ key, label }) => <span key={key}>{label}: {format(current[key])}</span>)}
      </div>}
    </div> : <div className="chart-empty"><BarChart3 size={22} /><span>Data analisis belum tersedia.</span></div>}
  </section>;
}
