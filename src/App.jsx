import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  BarChart3,
  CalendarDays,
  Check,
  ChevronDown,
  CircleHelp,
  ClipboardList,
  Clock3,
  Download,
  Egg,
  Filter,
  Home,
  Layers3,
  Menu,
  Package,
  Plus,
  RotateCcw,
  Settings2,
  ShoppingBasket,
  Tag,
  TrendingUp,
  X,
} from "lucide-react";

const STORAGE_KEY = "apm-siklus-data-v1";
const DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"];
const PRICE_PER_KG = 43000;
const PRICE_LIST = [
  { weight: 0.6, price: 26000 },
  { weight: 0.65, price: 28000 },
  { weight: 0.7, price: 30000 },
  { weight: 0.75, price: 32500 },
  { weight: 0.8, price: 34500 },
  { weight: 0.85, price: 37000 },
  { weight: 0.9, price: 39000 },
  { weight: 0.95, price: 41000 },
  { weight: 1, price: 43000 },
];
const TODAY = new Date();
const INITIAL_CYCLE = {
  name: "Siklus 1",
  startedAt: TODAY.toISOString().slice(0, 10),
  totalKg: 1800,
  totalBirds: 2000,
  totalCapital: 63000000,
  buyPrice: 35000,
  sellPrice: PRICE_PER_KG,
  startDay: (TODAY.getDay() + 6) % 7,
};

function readSavedState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return { cycle: INITIAL_CYCLE, currentDay: 1, sales: [], predictions: [], orders: [], losses: [], completedDays: [] };
    const parsed = JSON.parse(raw);
    const cycle = { ...INITIAL_CYCLE, ...parsed.cycle, sellPrice: PRICE_PER_KG };
    cycle.totalCapital = Number(cycle.totalCapital ?? Number(cycle.totalKg) * Number(cycle.buyPrice));
    cycle.totalBirds = Number(cycle.totalBirds ?? Math.round(Number(cycle.totalKg) / 0.91));
    const sales = Array.isArray(parsed.sales) ? parsed.sales : [];
    const completedDays = Array.isArray(parsed.completedDays) ? parsed.completedDays : [];
    const lastRecordedDay = Math.max(...sales.filter((sale) => sale.cycleName === cycle.name).map((sale) => Number(sale.day) || 0), 0);
    const legacyTodayComplete = completedDays.includes(`${cycle.name}:${TODAY.toISOString().slice(0, 10)}`);
    const migratedDay = legacyTodayComplete
      ? Math.min(Math.max(lastRecordedDay, 1) + 1, 3)
      : Math.min(Math.max(lastRecordedDay, 1), 3);
    if (legacyTodayComplete) {
      const completedDayKey = `${cycle.name}:day:${Math.min(Math.max(lastRecordedDay, 1), 3)}`;
      if (!completedDays.includes(completedDayKey)) completedDays.push(completedDayKey);
    }
    const currentDay = Number.isInteger(parsed.currentDay)
      ? Math.min(Math.max(parsed.currentDay, 0), 3)
      : migratedDay;
    return {
      cycle,
      currentDay,
      sales,
      predictions: Array.isArray(parsed.predictions) ? parsed.predictions : [],
      orders: Array.isArray(parsed.orders) ? parsed.orders : [],
      losses: Array.isArray(parsed.losses) ? parsed.losses : [],
      completedDays,
    };
  } catch {
    return { cycle: INITIAL_CYCLE, currentDay: 1, sales: [], predictions: [], orders: [], losses: [], completedDays: [] };
  }
}

function formatRupiah(value, short = false) {
  const amount = Math.round(Number(value) || 0);
  if (short && Math.abs(amount) >= 1_000_000) {
    return `Rp ${(amount / 1_000_000).toLocaleString("id-ID", { maximumFractionDigits: 1 })} jt`;
  }
  if (short && Math.abs(amount) >= 1000) {
    return `Rp ${(amount / 1000).toLocaleString("id-ID", { maximumFractionDigits: 1 })} rb`;
  }
  return `Rp ${amount.toLocaleString("id-ID")}`;
}

function formatKg(value, digits = 1) {
  return `${Number(value || 0).toLocaleString("id-ID", {
    minimumFractionDigits: 0,
    maximumFractionDigits: digits,
  })} kg`;
}

function formatWeight(value) {
  return `${Number(value).toLocaleString("id-ID", {
    minimumFractionDigits: Number.isInteger(Number(value)) ? 0 : 1,
    maximumFractionDigits: 2,
  })} kg`;
}

function formatDate(value, options = { day: "numeric", month: "long", year: "numeric" }) {
  if (!value) return "—";
  return new Intl.DateTimeFormat("id-ID", options).format(new Date(`${value}T00:00:00`));
}

function IconButton({ label, onClick, children, className = "" }) {
  return (
    <button className={`icon-button ${className}`} type="button" aria-label={label} title={label} onClick={onClick}>
      {children}
    </button>
  );
}

function App() {
  const [saved, setSaved] = useState(readSavedState);
  const [page, setPage] = useState("dashboard");
  const [showCycleModal, setShowCycleModal] = useState(false);
  const [showOrdersModal, setShowOrdersModal] = useState(false);
  const orderFormRef = useRef(null);
  const orderQuantityRef = useRef(null);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [notice, setNotice] = useState("");
  const [modelError, setModelError] = useState("");
  const [predictionLoading, setPredictionLoading] = useState(false);
  const [modelOnline, setModelOnline] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [analyticsError, setAnalyticsError] = useState("");
  const [filter, setFilter] = useState("Semua");
  const [cycleDraft, setCycleDraft] = useState(saved.cycle);
  const [orderDraft, setOrderDraft] = useState({
    quantity: "30",
    weight: 0.85,
    customerName: "",
  });

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(saved));
  }, [saved]);

  useEffect(() => {
    if (!notice) return undefined;
    const timeout = window.setTimeout(() => setNotice(""), 3800);
    return () => window.clearTimeout(timeout);
  }, [notice]);

  useEffect(() => {
    let active = true;
    Promise.all([
      fetch("/api/health").then((response) => {
        if (!response.ok) throw new Error("Layanan model tidak tersedia.");
        return response.json();
      }),
      fetch("/api/analytics").then(async (response) => {
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Data analisis tidak dapat dimuat.");
        return data;
      }),
    ])
      .then(([, data]) => {
        if (active) {
          setModelOnline(true);
          setAnalytics(data);
          setAnalyticsError("");
        }
      })
      .catch((error) => {
        if (!active) return;
        fetch("/api/health").then((response) => {
          if (active) setModelOnline(response.ok);
        }).catch(() => { if (active) setModelOnline(false); });
        setAnalyticsError(error.message === "Failed to fetch"
          ? "Nyalakan API Python untuk memuat daftar harga dan grafik historis."
          : error.message);
      });
    return () => { active = false; };
  }, []);

  const cycleSales = saved.sales.filter((sale) => sale.cycleName === saved.cycle.name);
  const saleKg = cycleSales.reduce((sum, sale) => sum + Number(sale.kg), 0);
  const prediction = saved.predictions.find((item) => item.cycleName === saved.cycle.name) || null;
  const lossEstimate = prediction?.estimasi_penyusutan?.find((item) => item.hari === prediction.hari_terisi) || null;
  const estimatedShrinkageKg = Number(lossEstimate?.susut_kumulatif_kg || 0);
  const estimatedMortalityKg = Number(lossEstimate?.mati_perkiraan_kg || 0);
  const estimatedLossKg = estimatedShrinkageKg + estimatedMortalityKg;
  const remainingKg = Math.max(Number(saved.cycle.totalKg || 0) - saleKg - estimatedLossKg, 0);
  const stockPct = saved.cycle.totalKg ? Math.min((saleKg / saved.cycle.totalKg) * 100, 100) : 0;
  const todaySales = cycleSales.filter((sale) => sale.date === TODAY.toISOString().slice(0, 10) && sale.day === saved.currentDay);
  const todayOrders = (saved.orders || []).filter((order) => order.type === "customer" && order.cycleName === saved.cycle.name && order.date === TODAY.toISOString().slice(0, 10) && order.day === saved.currentDay);
  const todaySaleKg = todaySales.reduce((sum, sale) => sum + sale.kg, 0);
  const todayRevenue = todaySales.reduce((sum, sale) => sum + Number(sale.revenue ?? sale.kg * PRICE_PER_KG), 0);
  const latestPrediction = saved.predictions[0] || null;
  const lossEstimateDay = prediction ? Math.min(prediction.hari_terisi + 1, 3) : null;
  const kgPerEkor = analytics?.kg_per_ekor ?? 0.9104573938520935;
  const cycleOrders = (saved.orders || []).filter((order) => order.type === "customer" && order.cycleName === saved.cycle.name);
  const soldBirdCount = cycleOrders.length
    ? cycleOrders.reduce((sum, order) => sum + order.quantity, 0)
    : Math.round(saleKg / kgPerEkor);
  const todayBirdCount = todayOrders.length
    ? todayOrders.reduce((sum, order) => sum + order.quantity, 0)
    : Math.round(todaySaleKg / kgPerEkor);
  const selectedOrderPrice = PRICE_LIST.find((item) => item.weight === Number(orderDraft.weight));
  const orderTotalKg = (Number(orderDraft.quantity) || 0) * (Number(orderDraft.weight) || 0);
  const orderTotalPrice = (Number(orderDraft.quantity) || 0) * (selectedOrderPrice?.price || 0);
  const totalRevenue = cycleSales.reduce((sum, sale) => sum + Number(sale.revenue ?? sale.kg * PRICE_PER_KG), 0);
  const legacyPurchaseOrders = (saved.orders || []).filter((order) => order.cycleName === saved.cycle.name && order.type !== "customer");
  const totalPurchaseCost = legacyPurchaseOrders.length
    ? legacyPurchaseOrders.reduce((sum, order) => sum + order.totalKg * order.buyPrice, 0)
    : Number(saved.cycle.totalCapital ?? Number(saved.cycle.totalKg || 0) * Number(saved.cycle.buyPrice || 0));
  const todayKey = `${saved.cycle.name}:day:${saved.currentDay}`;
  const todayComplete = saved.currentDay === 0 || saved.completedDays.includes(todayKey);
  const nextDay = saved.currentDay;

  const filteredSales = useMemo(() => {
    if (filter === "Semua") return saved.sales;
    if (filter === "Siklus aktif") return saved.sales.filter((sale) => sale.cycleName === saved.cycle.name);
    return saved.sales.filter((sale) => sale.date === TODAY.toISOString().slice(0, 10));
  }, [filter, saved.sales, saved.cycle.name]);

  async function requestPrediction(sales = cycleSales, cycle = saved.cycle) {
    if (!sales.length) {
      setModelError("Catat penjualan hari pertama untuk mulai mendapatkan estimasi.");
      return;
    }
    setPredictionLoading(true);
    setModelError("");
    try {
      const soldKg = sales.reduce((sum, sale) => sum + Number(sale.kg), 0);
      const soldRevenue = sales.reduce((sum, sale) => sum + Number(sale.revenue ?? sale.kg * PRICE_PER_KG), 0);
      const response = await fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          total_ayam_kg: Number(cycle.totalKg),
          harga_beli_per_kg: Number(cycle.buyPrice),
          harga_jual_per_kg: soldKg > 0 ? Math.round(soldRevenue / soldKg) : PRICE_PER_KG,
          penjualan_kg: [1, 2, 3].map((day) => sales.find((item) => item.day === day)?.kg ?? null),
          hari_mulai: Number(cycle.startDay),
        }),
      });
      if (!response.headers.get("content-type")?.includes("application/json")) {
        throw new Error(`Layanan model tidak merespons JSON (HTTP ${response.status}). Pastikan API Python aktif.`);
      }
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || data.error || "Prediksi gagal diproses.");
      const predictionRecord = {
        ...data,
        id: `${Date.now()}-${Math.random().toString(16).slice(2, 7)}`,
        cycleName: cycle.name,
        date: TODAY.toISOString().slice(0, 10),
        createdAt: new Date().toISOString(),
      };
      setSaved((current) => ({ ...current, predictions: [predictionRecord, ...current.predictions] }));
    } catch (error) {
      setModelError(error.message === "Failed to fetch"
        ? "Layanan model belum berjalan. Catatan tetap tersimpan; jalankan API Python untuk membuat estimasi."
        : error.message);
    } finally {
      setPredictionLoading(false);
    }
  }

  function saveOrder(event) {
    event.preventDefault();
    const quantity = Number(orderDraft.quantity);
    const price = PRICE_LIST.find((item) => item.weight === Number(orderDraft.weight));
    if (!Number.isInteger(quantity) || quantity <= 0 || !price) {
      setNotice("Isi jumlah ayam dan pilih bobot dari price list.");
      return;
    }
    if (nextDay === 0 || todayComplete) {
      setNotice("Selesaikan pengaturan siklus atau lanjutkan ke hari berikutnya sebelum mencatat pesanan.");
      return;
    }
    const totalKg = quantity * price.weight;
    if (totalKg > remainingKg) {
      setNotice("Jumlah pesanan melebihi sisa stok tercatat.");
      return;
    }
    const orderId = `${Date.now()}-${Math.random().toString(16).slice(2, 7)}`;
    const totalPrice = quantity * price.price;
    const order = {
      id: orderId,
      type: "customer",
      cycleName: saved.cycle.name,
      date: TODAY.toISOString().slice(0, 10),
      day: todaySales[0]?.day ?? nextDay,
      quantity,
      unit: "ekor",
      weightPerBird: price.weight,
      pricePerBird: price.price,
      customerName: orderDraft.customerName.trim(),
      totalKg,
      totalPrice,
      createdAt: new Date().toISOString(),
    };
    const todayRecord = todaySales[0];
    const sales = todayRecord
      ? saved.sales.map((sale) => sale.id === todayRecord.id
        ? {
          ...sale,
          kg: sale.kg + totalKg,
          revenue: Number(sale.revenue ?? sale.kg * PRICE_PER_KG) + totalPrice,
          sellPrice: Math.round((Number(sale.revenue ?? sale.kg * PRICE_PER_KG) + totalPrice) / (sale.kg + totalKg)),
          note: [sale.note, order.customerName].filter(Boolean).join(" · "),
          orderIds: [...(sale.orderIds || []), orderId],
        }
        : sale)
      : [...saved.sales, {
        id: orderId,
        cycleName: saved.cycle.name,
        day: order.day,
        date: order.date,
        kg: totalKg,
        sellPrice: Math.round(totalPrice / totalKg),
        revenue: totalPrice,
        note: [order.customerName, `Pesanan ${quantity} ekor`].filter(Boolean).join(" · "),
        orderIds: [orderId],
        createdAt: order.createdAt,
      }];
    const activeSales = sales.filter((sale) => sale.cycleName === saved.cycle.name);
    setSaved((current) => ({
      ...current,
      orders: [order, ...(current.orders || [])],
      sales,
    }));
    setOrderDraft({ quantity: "", weight: price.weight, customerName: "" });
    setNotice(`Pesanan ${quantity} ekor berhasil dicatat untuk total ${formatRupiah(totalPrice)}.`);
    void requestPrediction(activeSales, saved.cycle);
  }

  function completeToday() {
    if (todayComplete) return;
    setSaved((current) => ({
      ...current,
      currentDay: Math.min(current.currentDay + 1, 3),
      completedDays: [...new Set([...(current.completedDays || []), todayKey])],
    }));
    setNotice(nextDay === 3 ? "Input hari ke-3 selesai. Siklus siap diselesaikan." : `Input hari ke-${nextDay} selesai. Lanjut ke hari ke-${nextDay + 1}.`);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function openOrderForm() {
    setPage("dashboard");
    setShowOrdersModal(false);
    window.setTimeout(() => {
      orderFormRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
      orderQuantityRef.current?.focus({ preventScroll: true });
    }, 100);
  }

  function saveCycle(event) {
    event.preventDefault();
    const totalKg = Number(cycleDraft.totalKg);
    const totalBirds = Number(cycleDraft.totalBirds);
    const totalCapital = Number(cycleDraft.totalCapital);
    if (![totalKg, totalBirds, totalCapital].every((value) => Number.isFinite(value) && value > 0)) {
      setNotice("Jumlah ayam, total bobot, dan total modal harus lebih dari 0.");
      return;
    }
    if (saleKg > totalKg) {
      setNotice("Bobot ayam awal tidak boleh kurang dari jumlah penjualan yang sudah dicatat.");
      return;
    }
    const cycle = {
      ...cycleDraft,
      name: cycleDraft.name.trim() || saved.cycle.name,
      totalKg,
      totalBirds,
      totalCapital,
      buyPrice: totalCapital / totalKg,
      sellPrice: PRICE_PER_KG,
      startDay: Number(cycleDraft.startDay),
    };
    setSaved((current) => ({
      ...current,
      cycle,
      currentDay: current.currentDay === 0 ? 1 : current.currentDay,
      sales: current.currentDay === 0 ? current.sales : current.sales.map((sale) => sale.cycleName === current.cycle.name ? { ...sale, cycleName: cycle.name } : sale),
      orders: current.currentDay === 0 ? current.orders : (current.orders || []).map((order) => order.cycleName === current.cycle.name ? { ...order, cycleName: cycle.name } : order),
      predictions: current.currentDay === 0 ? current.predictions : current.predictions.map((item) => item.cycleName === current.cycle.name ? { ...item, cycleName: cycle.name } : item),
      losses: current.currentDay === 0 ? current.losses : current.losses.map((loss) => loss.cycleName === current.cycle.name ? { ...loss, cycleName: cycle.name } : loss),
    }));
    setShowCycleModal(false);
    setNotice(saved.currentDay === 0 ? "Siklus baru disiapkan. Silakan mulai input hari ke-1." : "Informasi siklus berhasil diperbarui.");
    if (saved.currentDay !== 0 && cycleSales.length) void requestPrediction(cycleSales, cycle);
  }

  function startNewCycle() {
    const hasSales = cycleSales.length > 0;
    const cycleNumber = Number(saved.cycle.name.match(/\d+/)?.[0] || 1) + 1;
    const cycle = { ...saved.cycle, name: `Siklus ${cycleNumber}`, startedAt: TODAY.toISOString().slice(0, 10) };
    setSaved((current) => ({ ...current, cycle, currentDay: 0 }));
    setModelError("");
    setShowCycleModal(false);
    setNotice(hasSales ? "Siklus sebelumnya selesai dan tersimpan di riwayat. Kelola siklus baru untuk memulai hari ke-1." : "Siklus baru menunggu data pembelian.");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function finishCycle() {
    if (nextDay !== 3 || !todayComplete) return;
    startNewCycle();
  }

  function exportCsv() {
    const rows = [
      ["Tanggal", "Siklus", "Hari", "Penjualan (kg)", "Omzet", "Catatan"],
      ...filteredSales.map((sale) => [
        sale.date,
        sale.cycleName,
        `Hari ${sale.day}`,
        sale.kg,
        Number(sale.revenue ?? sale.kg * PRICE_PER_KG),
        sale.note,
      ]),
    ];
    const csv = rows.map((row) => row.map((field) => `"${String(field ?? "").replaceAll('"', '""')}"`).join(",")).join("\r\n");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob(["\uFEFF", csv], { type: "text/csv;charset=utf-8" }));
    link.download = "riwayat-penjualan-apm.csv";
    link.click();
    URL.revokeObjectURL(link.href);
  }

  const nav = [
    { key: "dashboard", label: "Dashboard Status", icon: Home },
    { key: "history", label: "Riwayat Prediksi", icon: Clock3 },
  ];

  return (
    <div className="app-shell">
      {mobileNavOpen && <button className="mobile-backdrop" aria-label="Tutup menu" onClick={() => setMobileNavOpen(false)} />}
      <aside className={`sidebar ${mobileNavOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><span>dp</span></div>
          <div>
            <strong>APM</strong>
            <span>Angga Putra Mandiri</span>
          </div>
          <IconButton label="Tutup menu" className="sidebar-close" onClick={() => setMobileNavOpen(false)}><X size={18} /></IconButton>
        </div>
        <div className="sidebar-label">MENU UTAMA</div>
        <nav className="side-nav" aria-label="Navigasi utama">
          {nav.map(({ key, label, icon: Icon }) => (
            <button key={key} type="button" className={`nav-item ${page === key ? "active" : ""}`} onClick={() => { setPage(key); setMobileNavOpen(false); }}>
              <Icon size={17} strokeWidth={1.8} /><span>{label}</span>
            </button>
          ))}
        </nav>

        <div className="side-cycle">
          <div className="cycle-heading"><span>Siklus berjalan</span><span className="live-dot" /></div>
          <div className="side-cycle-name"><span className="cycle-icon"><CalendarDays size={16} /></span><strong>{saved.cycle.name}</strong></div>
          <div className="cycle-subtext">{nextDay === 0 ? "Hari 0 dari 3 · Atur siklus" : `Hari ${nextDay} dari 3`}</div>
          <div className="side-progress"><span style={{ width: `${Math.min((nextDay / 3) * 100, 100)}%` }} /></div>
          <div className="cycle-date">Mulai {formatDate(saved.cycle.startedAt, { day: "numeric", month: "short", year: "numeric" })}</div>
        </div>
        <div className="sidebar-bottom">
          <div className="sidebar-foot">Demo interaktif · data tersimpan di browser ini.</div>
        </div>
      </aside>

      <main className="main-area">
        <div className="page-content">
          {page === "dashboard" && (
            <>
              <div className="page-heading">
                <IconButton label="Buka menu" className="menu-toggle" onClick={() => setMobileNavOpen(true)}><Menu size={20} /></IconButton>
                <div>
                  <h1>Dashboard Status</h1>
                  <p>Pantau penjualan, estimasi hasil siklus, dan kondisi stok ayam.</p>
                </div>
                <button className="button button-outline" type="button" onClick={() => { setCycleDraft(saved.cycle); setShowCycleModal(true); }}>
                  <Settings2 size={16} /> Kelola Siklus <ChevronDown size={15} />
                </button>
              </div>

              <div className="cycle-banner">
                <div className="cycle-banner-info">
                  <span className="cycle-pill">
                    <small className="cycle-pill-name">{saved.cycle.name.toUpperCase()}</small>
                    <strong className="cycle-pill-day">HARI {nextDay}</strong>
                  </span>
                  <span className="banner-date"><CalendarDays size={15} />{formatDate(saved.cycle.startedAt, { weekday: "long", day: "numeric", month: "long", year: "numeric" })}</span>
                </div>
                <button className="button button-outline" type="button" onClick={() => { setCycleDraft(saved.cycle); setShowCycleModal(true); }}>Kelola Siklus</button>
              </div>

              <section className="status-summary-grid" aria-label="Ringkasan status">
                <StatusCard label="PENJUALAN HARI INI" value={formatRupiah(todayRevenue)} detail={`${todayBirdCount.toLocaleString("id-ID")} ekor • ${formatKg(todaySaleKg)} • ${todayOrders.length} pesanan`} />
                <div className={`status-card prediction-status-card ${prediction ? `prediction-${prediction.status.toLowerCase()}` : ""}`}>
                  <strong className="status-card-label">ESTIMASI HASIL SIKLUS</strong>
                  {prediction ? <>
                    <span className="prediction-conclusion">{prediction.status}</span>
                    <span className="prediction-profit">{formatRupiah(prediction.profit_rp)}</span>
                    <span className="status-card-detail">Perubahan {prediction.profit_pct > 0 ? "+" : ""}{prediction.profit_pct}% dari modal</span>
                  </> : <>
                    <span className="status-card-value">—</span>
                    <span className="status-card-detail">{modelOnline === false ? "Belum tersedia • model ML belum terhubung" : modelOnline ? "Belum ada prediksi untuk siklus ini" : "Memeriksa koneksi model ML"}</span>
                  </>}
                </div>
                <StatusCard label="SISA STOK ESTIMASI" value={formatKg(remainingKg)} detail="Setelah penjualan dan estimasi susut/mati" />
              </section>

              <section className="panel stock-panel">
                <div className="stock-heading"><h2>Pantau Stok &amp; Siklus</h2></div>
                <div className="stock-content">
                  <div className="stock-progress-wrap">
                    <div className="progress-ring" style={{ "--progress": `${stockPct}%` }}>
                      <div><strong>{Math.round(stockPct)}%</strong><span>terjual</span></div>
                    </div>
                    <div className="progress-copy">
                      <div className="progress-title">{Math.round(stockPct)}% stok awal tercatat terjual</div>
                      <p>Berdasarkan penjualan yang dicatat dalam siklus ini.</p>
                      <div className="stock-stats">
                        <StockStat icon={Egg} title="Ayam terjual" value={`${soldBirdCount.toLocaleString("id-ID")} ekor`} />
                        <StockStat icon={Layers3} title="Sisa estimasi" value={formatKg(remainingKg)} />
                        <StockStat icon={AlertTriangle} title="Susut estimasi" value={formatKg(estimatedShrinkageKg)} detail={lossEstimateDay ? `Kumulatif hingga hari ${lossEstimateDay}` : "Menunggu penjualan"} />
                        <StockStat icon={AlertTriangle} title="Mati estimasi" value={formatKg(estimatedMortalityKg)} detail={lossEstimateDay ? `Kumulatif hingga hari ${lossEstimateDay}` : "Menunggu penjualan"} />
                      </div>
                    </div>
                  </div>
                  <div className="price-card" aria-label="Daftar harga jual">
                    <div className="price-card-header"><Tag size={14} /> PRICE LIST</div>
                    <div className="price-list-rows">
                      {PRICE_LIST.map(({ weight, price }) => (
                        <div className="price-row" key={weight}>
                          <span>{formatWeight(weight)}</span>
                          <strong>{formatRupiah(price)}</strong>
                        </div>
                      ))}
                    </div>
                    <div className="price-card-footnote">Harga per ekor • otomatis dipakai saat input pesanan</div>
                  </div>
                </div>
                {prediction?.peringatan?.length > 0 && (
                  <div className="model-warning"><AlertTriangle size={16} /><div><strong>Prediksi di luar rentang data latih</strong><span>{prediction.peringatan.join(" ")}</span></div></div>
                )}
              </section>

              <section className="panel order-input-panel" ref={orderFormRef}>
                <div className="order-input-heading">
                  <span className="order-input-icon"><ShoppingBasket size={17} /></span>
                  <h2>Input Pesanan</h2>
                </div>
                <form className="order-input-form" onSubmit={saveOrder}>
                  <div className="order-input-fields">
                    <label className="order-field">
                      <span>Jumlah ayam (ekor)</span>
                      <input ref={orderQuantityRef} type="number" min="1" step="1" placeholder="Contoh: 30" value={orderDraft.quantity} onChange={(event) => setOrderDraft((current) => ({ ...current, quantity: event.target.value }))} required />
                    </label>
                    <label className="order-field">
                      <span>Berat rata-rata (kg/ekor)</span>
                      <input type="number" min="0.6" max="1" step="0.05" placeholder="0,85" value={orderDraft.weight} onChange={(event) => setOrderDraft((current) => ({ ...current, weight: event.target.value }))} required />
                    </label>
                    <div className="order-estimate" aria-live="polite">
                      <span>Estimasi berat</span>
                      <strong>{formatKg(orderTotalKg)}</strong>
                      <small>{selectedOrderPrice ? `≈ ${formatRupiah(orderTotalPrice)} (${formatRupiah(selectedOrderPrice.price)}/ekor)` : "Berat tidak tersedia di Price List"}</small>
                    </div>
                    <label className="order-field">
                      <span>Nama pelanggan <i>(opsional)</i></span>
                      <input type="text" maxLength="60" placeholder="Contoh: pelanggan A" value={orderDraft.customerName} onChange={(event) => setOrderDraft((current) => ({ ...current, customerName: event.target.value }))} />
                    </label>
                    <button className="button button-green order-save-button" type="submit" disabled={todayComplete}><ClipboardList size={15} /> Simpan Pesanan</button>
                  </div>
                  <div className="order-input-note"><CircleHelp size={13} /><span>{nextDay === 0 ? "Kelola siklus terlebih dahulu untuk memulai pencatatan." : todayComplete ? "Input hari ini sudah selesai. Lanjutkan ke hari berikutnya." : "Harga jual otomatis dari Price List sesuai berat rata-rata. Tidak perlu input harga jual."}</span></div>
                </form>
              </section>

              <section className="panel today-recording-panel">
                <h2>Estimasi Susut &amp; Mati Otomatis</h2>
                <p className="loss-estimate-note">
                  {prediction
                    ? `Perkiraan susut dan kematian dihitung otomatis dari asumsi model berbasis dataset dummy, saat ini sampai Hari ${lossEstimateDay}. Angka diperbarui setelah penjualan hari berikutnya dicatat.`
                    : "Perkiraan susut dan kematian dihitung otomatis dari asumsi model berbasis dataset dummy setelah penjualan hari pertama dicatat. Tidak perlu input manual."}
                </p>
              </section>

              <section className="panel overall-recording-panel">
                <h2>Pencatatan Keseluruhan</h2>
                <p className="overall-subtitle">Rekap {saved.cycle.name} {nextDay === 0 ? "menunggu pengaturan" : `sampai Hari ${nextDay}`}</p>
                <div className="overall-grid">
                  <StatusCard label="Total Ayam Terjual" value={`${soldBirdCount.toLocaleString("id-ID")} ekor`} detail={`${formatKg(saleKg)}`} />
                  <StatusCard label="Pendapatan" value={formatRupiah(totalRevenue)} detail="Akumulasi penjualan" />
                  <StatusCard label="Modal Pembelian" value={formatRupiah(totalPurchaseCost)} detail="Modal siklus aktif" />
                </div>
              </section>

              <section className="analytics-section">
                <div className="analytics-title-row"><div><h2>Grafik &amp; Analisis Siklus</h2></div><span className="analytics-period">30 hari terakhir <ChevronDown size={14} /></span></div>
                {analyticsError && <div className="analytics-error"><AlertTriangle size={15} />{analyticsError}</div>}
                {analytics && <div className="analytics-grid">
                  <LineChartPanel title="Tren penjualan harian" subtitle="Volume penjualan, kg · 30 hari terakhir" data={analytics.daily} valueKey="sales_kg" label="Penjualan" format={formatKg} accent="green" />
                  <BarChartPanel title="Pembelian vs penjualan" subtitle="Volume mingguan, kg" data={analytics.weekly} firstKey="purchases_kg" secondKey="sales_kg" firstLabel="Pembelian" secondLabel="Penjualan" />
                  <LineChartPanel title="Pergerakan harga" subtitle="Harga beli & jual rata-rata, Rp/kg" data={analytics.weekly} valueKey="sell_price" secondaryKey="buy_price" label="Harga jual" secondaryLabel="Harga beli" format={(value) => formatRupiah(value, true)} accent="blue" />
                  <StockChartPanel title="Stok dan penyesuaian" subtitle="Stok akhir, susut, dan mati tercatat · kg" data={analytics.daily} />
                </div>}
                <div className="analytics-disclaimer"><CircleHelp size={14} /><span>Grafik menggunakan data operasional dari folder dashboard. Susut/mati pada grafik adalah catatan data riil; estimasi siklus aktif dihitung model berbasis dataset dummy.</span></div>
              </section>

            </>
          )}

          {page === "history" && (
            <div className="secondary-page">
              <div className="page-heading">
                <IconButton label="Buka menu" className="menu-toggle" onClick={() => setMobileNavOpen(true)}><Menu size={20} /></IconButton>
                <div><div className="eyebrow"><span className="eyebrow-mark"><TrendingUp size={13} /></span>ANALISIS <span className="eyebrow-separator">/</span> RIWAYAT</div><h1>Riwayat Prediksi</h1><p>Rekap hasil prediksi dan catatan penjualan yang tersimpan di perangkat ini.</p></div>
                <button className="button button-outline" type="button" onClick={exportCsv}><Download size={16} /> Ekspor CSV</button>
              </div>
              <div className="history-summary">
                <SummaryCard icon={TrendingUp} tone="mint" label="PREDIKSI TERAKHIR" value={latestPrediction ? `${latestPrediction.profit_pct > 0 ? "+" : ""}${latestPrediction.profit_pct}%` : "—"} detail={latestPrediction ? latestPrediction.status : "Belum ada prediksi"} />
                <SummaryCard icon={ClipboardList} tone="blue" label="TOTAL CATATAN" value={`${saved.sales.length}`} detail="Catatan penjualan tersimpan" />
                <SummaryCard icon={Package} tone="amber" label="SIKLUS AKTIF" value={saved.cycle.name} detail={formatDate(saved.cycle.startedAt, { day: "numeric", month: "short", year: "numeric" })} />
              </div>
              <section className="panel table-panel">
                <div className="panel-heading">
                  <div><h2>Riwayat Penjualan</h2><p>Catatan penjualan dan hasil prediksi terkait.</p></div>
                  <div className="table-actions">
                    <label className="filter-control"><Filter size={15} /><select value={filter} onChange={(event) => setFilter(event.target.value)}><option>Semua</option><option>Siklus aktif</option><option>Hari ini</option></select><ChevronDown size={14} /></label>
                    <button className="button button-outline compact-button export-small" type="button" onClick={exportCsv}><Download size={14} /> Ekspor</button>
                  </div>
                </div>
                {filteredSales.length ? (
                  <div className="table-scroll"><table>
                    <thead><tr><th>TANGGAL</th><th>SIKLUS / HARI</th><th>PENJUALAN</th><th>ESTIMASI OMZET</th><th>ESTIMASI HASIL</th></tr></thead>
                    <tbody>{filteredSales.slice().reverse().map((sale) => (
                      <tr key={sale.id}>
                        <td>{formatDate(sale.date, { day: "numeric", month: "short", year: "numeric" })}</td>
                        <td><strong className="cycle-cell">{sale.cycleName}</strong><span className="table-subtext">Hari {sale.day}</span></td>
                        <td className="strong-cell">{formatKg(sale.kg)}</td>
                        <td>{formatRupiah(sale.revenue ?? sale.kg * PRICE_PER_KG)}</td>
                        <td><HistoryPrediction predictions={saved.predictions} sale={sale} /></td>
                      </tr>
                    ))}</tbody>
                  </table></div>
                ) : <EmptyTable onAdd={openOrderForm} />}
              </section>
              {prediction && <section className="panel history-prediction">
                <div className="prediction-result-icon"><TrendingUp size={19} /></div>
                <div className="prediction-result-copy"><span>HASIL MODEL TERBARU • HARI KE-{prediction.hari_terisi}</span><strong>{prediction.status} <i>{prediction.profit_pct > 0 ? "+" : ""}{prediction.profit_pct}%</i></strong><p>Estimasi laba/rugi {formatRupiah(prediction.profit_rp)} dengan rentang {prediction.rentang_pct[0]}% – {prediction.rentang_pct[1]}%.</p></div>
                <button className="button button-outline compact-button" type="button" onClick={() => void requestPrediction()}>Perbarui Prediksi <RotateCcw size={14} /></button>
              </section>}
              <div className="data-note"><CircleHelp size={14} /><span>Model dilatih dari data simulasi. Hasilnya merupakan estimasi, bukan jaminan laba/rugi aktual.</span></div>
            </div>
          )}
        </div>
      </main>

      {page === "dashboard" && (
        <div className="daily-footer">
          <button className="button button-outline" type="button" onClick={() => setShowOrdersModal(true)}><ClipboardList size={15} /> Lihat Pesanan Hari Ini</button>
          {nextDay === 0 ? (
            <button className="button button-green" type="button" onClick={() => { setCycleDraft(saved.cycle); setShowCycleModal(true); }}><Settings2 size={15} /> Kelola Siklus</button>
          ) : <>
            <button className="button button-green" type="button" onClick={completeToday} disabled={todayComplete}><Check size={15} /> Input Hari Ini Selesai</button>
            {nextDay === 3 && <button className="button button-green" type="button" onClick={finishCycle} disabled={!todayComplete}><RotateCcw size={15} /> Siklus Selesai</button>}
          </>}
        </div>
      )}

      {modelError && <div className="model-error" role="status"><AlertTriangle size={17} /><span>{modelError}</span><button type="button" aria-label="Tutup pesan" onClick={() => setModelError("")}><X size={15} /></button></div>}
      {notice && <div className="toast" role="status"><Check size={16} />{notice}<button type="button" aria-label="Tutup pesan" onClick={() => setNotice("")}><X size={14} /></button></div>}
      {showOrdersModal && (
        <Modal title="Pesanan Hari Ini" subtitle={formatDate(TODAY.toISOString().slice(0, 10), { weekday: "long", day: "numeric", month: "long", year: "numeric" })} onClose={() => setShowOrdersModal(false)}>
          {todayOrders.length ? (
            <div className="today-orders-list">
              {todayOrders.map((order) => (
                <div className="today-order-row" key={order.id}>
                  {order.type === "customer" ? (
                    <>
                      <div><strong>{order.customerName || `${order.quantity.toLocaleString("id-ID")} ekor · ${formatWeight(order.weightPerBird)}`}</strong><span>{order.quantity.toLocaleString("id-ID")} ekor · {formatWeight(order.weightPerBird)} · {formatRupiah(order.pricePerBird)}/ekor · {order.cycleName}</span></div>
                      <strong>{formatRupiah(order.totalPrice)}</strong>
                    </>
                  ) : (
                    <>
                      <div><strong>{order.cycleName}</strong><span>{formatKg(order.totalKg)} ayam · {formatRupiah(order.buyPrice)}/kg</span></div>
                      <strong>{formatRupiah(order.totalKg * order.buyPrice)}</strong>
                    </>
                  )}
                </div>
              ))}
            </div>
          ) : <div className="orders-empty">Belum ada pesanan yang dicatat hari ini.</div>}
          <div className="modal-actions"><button className="button button-green" type="button" onClick={openOrderForm}><Plus size={15} /> Input Pesanan</button></div>
        </Modal>
      )}
      {showCycleModal && (
        <Modal title="Pengaturan Siklus" subtitle="Catat total modal, jumlah ayam, dan total bobot pembelian." onClose={() => setShowCycleModal(false)}>
          <form onSubmit={saveCycle}>
            <label className="form-field"><span>Nama siklus</span><input type="text" maxLength="40" value={cycleDraft.name} onChange={(event) => setCycleDraft((current) => ({ ...current, name: event.target.value }))} required /></label>
            <label className="form-field"><span>Tanggal mulai</span><input type="date" value={cycleDraft.startedAt} onChange={(event) => setCycleDraft((current) => ({ ...current, startedAt: event.target.value }))} required /></label>
            <label className="form-field"><span>Hari mulai</span><select value={cycleDraft.startDay} onChange={(event) => setCycleDraft((current) => ({ ...current, startDay: Number(event.target.value) }))}>{DAYS.map((day, index) => <option value={index} key={day}>{day}</option>)}</select></label>
            <div className="form-divider"><span>DATA SIKLUS</span></div>
            <label className="form-field"><span>Total modal pembelian</span><div className="input-with-prefix"><span>Rp</span><input type="number" min="1" step="1000" value={cycleDraft.totalCapital} onChange={(event) => setCycleDraft((current) => ({ ...current, totalCapital: event.target.value }))} required /></div></label>
            <label className="form-field"><span>Jumlah ayam</span><div className="input-with-unit"><input type="number" min="1" step="1" value={cycleDraft.totalBirds} onChange={(event) => setCycleDraft((current) => ({ ...current, totalBirds: event.target.value }))} required /><span>ekor</span></div></label>
            <label className="form-field"><span>Total ayam yang dibeli</span><div className="input-with-unit"><input type="number" min="0.1" step="0.1" value={cycleDraft.totalKg} onChange={(event) => setCycleDraft((current) => ({ ...current, totalKg: event.target.value }))} required /><span>kg</span></div></label>
            <div className="modal-actions modal-actions-split">
              {cycleSales.length ? <button className="text-button danger-text" type="button" onClick={startNewCycle}><RotateCcw size={14} /> Mulai Siklus Baru</button> : <span />}
              <div><button className="button button-outline" type="button" onClick={() => setShowCycleModal(false)}>Batal</button><button className="button button-green" type="submit"><Check size={16} /> Simpan</button></div>
            </div>
          </form>
        </Modal>
      )}
      {predictionLoading && <div className="loading-indicator"><span className="spinner" />Memperbarui estimasi...</div>}
    </div>
  );
}

function LineChartPanel({ title, subtitle, data, valueKey, secondaryKey, label, secondaryLabel, format, accent }) {
  const width = 620;
  const height = 190;
  const max = data.length ? Math.max(...data.flatMap((item) => [Number(item[valueKey]) || 0, secondaryKey ? Number(item[secondaryKey]) || 0 : 0]), 1) * 1.15 : 1;
  const pointsFor = (key) => {
    const values = data.map((item) => Number(item[key]) || 0);
    return values.map((value, index) => ({
      x: data.length > 1 ? 36 + (index / (data.length - 1)) * (width - 56) : width / 2,
      y: height - 23 - (value / max) * (height - 43),
      value,
    }));
  };
  const primaryPoints = data.length ? pointsFor(valueKey) : [];
  const secondaryPoints = secondaryKey && data.length ? pointsFor(secondaryKey) : [];
  const makePath = (points) => points.map((point, index) => `${index ? "L" : "M"}${point.x},${point.y}`).join(" ");
  const dates = data.length ? [data[0], data[Math.floor((data.length - 1) / 2)], data[data.length - 1]] : [];

  return <section className="panel chart-panel">
    <div className="chart-heading"><div><h3>{title}</h3><p>{subtitle}</p></div><div className="chart-legend"><span><i className={`legend-dot ${accent}`} />{label}</span>{secondaryKey && <span><i className="legend-dot amber" />{secondaryLabel}</span>}</div></div>
    {data.length ? <div className="chart-canvas">
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${title}: ${data.length} titik data`}>
        {[0, 1, 2, 3].map((line) => <line key={line} className="chart-grid-line" x1="36" x2={width - 20} y1={18 + line * 43} y2={18 + line * 43} />)}
        {secondaryKey && <path d={makePath(secondaryPoints)} className="chart-line secondary-line" />}
        <path d={makePath(primaryPoints)} className={`chart-line ${accent}-line`} />
        {primaryPoints.map((point, index) => <circle key={data[index].date || data[index].week} className={`chart-point ${accent}-point`} cx={point.x} cy={point.y} r={data.length > 18 ? 2 : 3.2}><title>{data[index].date || data[index].week}: {format(point.value)}</title></circle>)}
        {secondaryKey && secondaryPoints.map((point, index) => <circle key={data[index].week} className="chart-point amber-point" cx={point.x} cy={point.y} r="3"><title>{data[index].week}: {format(point.value)}</title></circle>)}
        {dates.map((item, index) => <text key={item.date || item.week} className="chart-axis-label" x={[36, width / 2, width - 20][index]} y={height - 3} textAnchor={["start", "middle", "end"][index]}>{item.date?.slice(5).replace("-", "/") || item.week}</text>)}
      </svg>
    </div> : <ChartEmpty />}
    {data.length > 0 && <div className="chart-latest"><span>Data terbaru</span><strong>{format(Number(data[data.length - 1][valueKey]) || 0)}</strong></div>}
  </section>;
}

function BarChartPanel({ title, subtitle, data, firstKey, secondKey, firstLabel, secondLabel }) {
  const chartData = data.slice(-7);
  const max = Math.max(...chartData.flatMap((item) => [item[firstKey], item[secondKey]]), 1) * 1.15;
  return <section className="panel chart-panel">
    <div className="chart-heading"><div><h3>{title}</h3><p>{subtitle}</p></div><div className="chart-legend"><span><i className="legend-dot green" />{firstLabel}</span><span><i className="legend-dot amber" />{secondLabel}</span></div></div>
    {chartData.length ? <div className="bar-chart">
      {chartData.map((item) => <div className="bar-group" key={item.week} title={`${item.week}: pembelian ${formatKg(item[firstKey])}, penjualan ${formatKg(item[secondKey])}`}>
        <div className="bar-pair"><span className="chart-bar green-bar" style={{ height: `${Math.max((item[firstKey] / max) * 100, item[firstKey] ? 3 : 0)}%` }} /><span className="chart-bar amber-bar" style={{ height: `${Math.max((item[secondKey] / max) * 100, item[secondKey] ? 3 : 0)}%` }} /></div>
        <span className="bar-label">{item.week.slice(5)}</span>
      </div>)}
    </div> : <ChartEmpty />}
  </section>;
}

function StockChartPanel({ title, subtitle, data }) {
  const shown = data.slice(-14);
  const maxStock = Math.max(...shown.map((item) => item.stock_kg), 1);
  const maxLoss = Math.max(...shown.map((item) => item.shrinkage_kg + item.mortality_kg), 1);
  return <section className="panel chart-panel">
    <div className="chart-heading"><div><h3>{title}</h3><p>{subtitle}</p></div><div className="chart-legend"><span><i className="legend-dot blue" />Stok</span><span><i className="legend-dot amber" />Penyesuaian</span></div></div>
    {shown.length ? <div className="stock-chart">
      <div className="stock-bars">{shown.map((item) => {
        const loss = item.shrinkage_kg + item.mortality_kg;
        return <div className="stock-bar-column" key={item.date} title={`${item.date}: stok ${formatKg(item.stock_kg)}, susut/mati tercatat ${formatKg(loss)}`}>
          <span className="stock-bar-value" style={{ height: `${Math.max((item.stock_kg / maxStock) * 100, 2)}%` }} />
          <span className="loss-bar-value" style={{ height: `${Math.max((loss / maxLoss) * 35, loss ? 2 : 0)}%` }} />
        </div>;
      })}</div>
      <div className="stock-axis-labels"><span>{shown[0].date.slice(5)}</span><span>{shown[Math.floor((shown.length - 1) / 2)].date.slice(5)}</span><span>{shown[shown.length - 1].date.slice(5)}</span></div>
    </div> : <ChartEmpty />}
  </section>;
}

function ChartEmpty() {
  return <div className="chart-empty"><BarChart3 size={22} /><span>Data analisis belum tersedia.</span></div>;
}

function SummaryCard({ icon: Icon, tone, label, value, detail }) {
  return <div className="summary-card">
    <div className={`summary-icon ${tone}`}><Icon size={19} strokeWidth={1.8} /></div>
    <div className="summary-copy"><div className="summary-label">{label}</div><div className="summary-value">{value}</div><div className="summary-detail">{detail}</div></div>
  </div>;
}

function StatusCard({ label, value, detail }) {
  return <div className="status-card">
    <strong className="status-card-label">{label}</strong>
    <span className="status-card-value">{value}</span>
    <span className="status-card-detail">{detail}</span>
  </div>;
}

function StockStat({ icon: Icon, title, value }) {
  return <div className="stock-stat"><span className="stock-stat-icon"><Icon size={15} /></span><div><span>{title}</span><strong>{value}</strong></div></div>;
}

function HistoryPrediction({ predictions, sale }) {
  const result = predictions.find((item) => item.cycleName === sale.cycleName && item.hari_terisi === sale.day);
  return <span className={`history-status ${result?.status === "Rugi" ? "loss" : result ? "profit" : ""}`}>{result ? `${result.profit_pct > 0 ? "+" : ""}${result.profit_pct}% • ${result.status}` : "Menunggu data"}</span>;
}

function EmptyTable({ onAdd }) {
  return <div className="empty-state table-empty"><span className="empty-icon"><Clock3 size={21} /></span><strong>Belum ada riwayat</strong><span>Data pesanan dan hasil prediksi akan muncul di sini.</span><button className="button button-outline compact-button" type="button" onClick={onAdd}>Input Pesanan</button></div>;
}

function Modal({ title, subtitle, onClose, children }) {
  useEffect(() => {
    function onKeyDown(event) { if (event.key === "Escape") onClose(); }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);
  return <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
    <section className="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">
      <div className="modal-header"><div><h2 id="modal-title">{title}</h2><p>{subtitle}</p></div><IconButton label="Tutup" onClick={onClose}><X size={18} /></IconButton></div>
      <div className="modal-body">{children}</div>
    </section>
  </div>;
}

export default App;
