import apmLogo from "./assets/logo-angga-putra-mandiri-sidebar.png";
import { createOrderId, requestApi } from "./api";
import Chatbot from "./Chatbot.jsx";
import HistoricalChart, { historicalTimeAxis } from "./HistoricalChart.jsx";
import ChartTooltip, { nearestChartPoint } from "./ChartTooltip.jsx";
import { chartHistory } from "./chartHistory";
import { predictionAppearance } from "./predictionAppearance";
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowDown,
  Banknote,
  Eye,
  Pencil,
  ShoppingCart,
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
  LogOut,
  Menu,
  Package,
  RotateCcw,
  Save,
  Settings2,
  Info,
  Sparkles,
  TrendingUp,
  Trash2,
  X,
} from "lucide-react";

const PRICE_PER_KG = 43000;
const shortDate = { day: "numeric", month: "short", year: "numeric" };
const EMPTY_STATE = {
  cycle: { name: "Belum ada siklus", startedAt: "", totalKg: 0, totalBirds: 0, totalCapital: 0 },
  cycles: [], currentDay: 0, sales: [], orders: [], predictions: [], losses: [], completedDays: [],
};

function dashboardState(data) {
  if (data.cycle) return data;

  const cycleNames = [
    ...(data.reservedCycleNames ?? []),
    ...data.cycles.map((cycle) => cycle.name),
    ...data.sales.filter((sale) => sale.cycleId == null).map((sale) => sale.cycleName),
  ];
  const lastNumber = cycleNames.reduce((highest, name) => {
    const number = name?.trim().match(/^Siklus\s+(\d+)$/i);
    return number ? Math.max(highest, Number(number[1])) : highest;
  }, 0);

  return {
    ...data,
    cycle: {
      ...EMPTY_STATE.cycle,
      name: `Siklus ${lastNumber + 1}`,
      startedAt: data.date,
    },
  };
}

function mostCompletePrediction(predictions, matches) {
  return predictions.filter(matches).reduce((best, item) => (
    !best
    || Number(item.hari_terisi || 0) > Number(best.hari_terisi || 0)
    || (Number(item.hari_terisi || 0) === Number(best.hari_terisi || 0)
      && Date.parse(item.createdAt || "") > Date.parse(best.createdAt || ""))
      ? item
      : best
  ), null);
}

function completedLossEstimateForDay(predictions, cycleId, day) {
  if (!cycleId || day <= 1) return null;
  for (const item of predictions) {
    if (item.cycleId !== cycleId || !item.inputDayCompleted) continue;
    const match = item.estimasi_penyusutan?.find((estimate) => (
      estimate.hari === day && estimate.sumber_data === "Dummy_Harian"
    ));
    if (match) return match;
  }
  return null;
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

function formatProfitPct(value, { signed = false } = {}) {
  const num = Number(value);
  if (!Number.isFinite(num)) return "—";
  const rounded = Math.round(num * 100) / 100;
  const normalized = Object.is(rounded, -0) ? 0 : rounded;
  const prefix = signed && normalized > 0 ? "+" : "";
  return `${prefix}${normalized.toLocaleString("id-ID", {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  })}%`;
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

function GroupedNumberInput({ value, onChange, fractionDigits = 0, allowZero = false, inputRef, placeholder }) {
  const localInput = useRef(null);
  const input = inputRef ?? localInput;
  const nextCaret = useRef(null);
  const [whole, fraction] = String(value ?? "").split(".");
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const display = fraction === undefined ? grouped : `${grouped},${fraction}`;

  useLayoutEffect(() => {
    if (nextCaret.current === null) return;
    let offset = 0;
    let count = 0;
    while (offset < display.length && count < nextCaret.current) {
      if (display[offset] !== ".") count += 1;
      offset += 1;
    }
    input.current.setSelectionRange(offset, offset);
    nextCaret.current = null;
  });

  function changeValue(event) {
    const { value: text, selectionStart } = event.target;
    const ungrouped = text.replaceAll(".", "").replace(/\s/g, "");
    const [integer, decimal, extra] = ungrouped.split(",");
    if (!/^\d*$/.test(integer) || extra !== undefined ||
      (decimal !== undefined && (!fractionDigits || !/^\d*$/.test(decimal) || decimal.length > fractionDigits))) return;

    const normalized = integer.replace(/^0+(?=\d)/, "") || (decimal !== undefined ? "0" : "");
    const digitsBeforeCaret = text.slice(0, selectionStart).replace(/[.\s]/g, "").length;
    nextCaret.current = Math.max(0, digitsBeforeCaret + normalized.length - integer.length);
    onChange(decimal === undefined ? normalized : `${normalized}.${decimal}`);
  }

  const wholePattern = allowZero ? "[0-9][0-9.]*" : "[1-9][0-9.]*";
  const fractionPattern = fractionDigits ? `(,[0-9]{0,${fractionDigits}})?` : "";
  return <input ref={input} type="text" inputMode={fractionDigits ? "decimal" : "numeric"}
    pattern={wholePattern + fractionPattern}
    value={display} onChange={changeValue} placeholder={placeholder} required />;
}

function IconButton({ label, onClick, children, className = "", disabled = false, title = label, pressed, controls }) {
  return (
    <button className={`icon-button ${className}`} type="button" aria-label={label} aria-pressed={pressed} aria-controls={controls} title={title} onClick={onClick} disabled={disabled}>
      {children}
    </button>
  );
}

function App({ onLogout, loggingOut, logoutError }) {
  const [saved, setSaved] = useState(EMPTY_STATE);
  const [busy, setBusy] = useState(false);
  const mutation = useRef(false);
  const orderAttempt = useRef(null);
  const [orderError, setOrderError] = useState("");
  const [orderSaving, setOrderSaving] = useState(false);
  const [storageError, setStorageError] = useState("");
  const [storageLoading, setStorageLoading] = useState(true);
  const [priceList, setPriceList] = useState([]);
  const [page, setPage] = useState(() => {
    try {
      const previous = sessionStorage.getItem("apm:page");
      if (["dashboard", "history", "chatbot"].includes(previous)) return previous;
    } catch {
      // Navigation still works when browser storage is unavailable.
    }
    return "dashboard";
  });
  useEffect(() => {
    try {
      sessionStorage.setItem("apm:page", page);
    } catch {
      // Saving the current page is optional when browser storage is unavailable.
    }
  }, [page]);
  const [showCycleModal, setShowCycleModal] = useState(false);
  const [cycleMenuOpen, setCycleMenuOpen] = useState(false);
  const [showCloseCycle, setShowCloseCycle] = useState(false);
  const [closeCycleError, setCloseCycleError] = useState("");
  const cycleMenuRef = useRef(null);
  const cycleMenuButton = useRef(null);
  const [dateDraft, setDateDraft] = useState(null);
  const [pendingStartDate, setPendingStartDate] = useState(null);
  const editDateButton = useRef(null);
  const [showOrdersModal, setShowOrdersModal] = useState(false);
  const [showCompleteDay, setShowCompleteDay] = useState(false);
  const orderFormRef = useRef(null);
  const orderQuantityRef = useRef(null);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [notice, setNotice] = useState("");
  const [modelError, setModelError] = useState("");
  const [predictionLoading, setPredictionLoading] = useState(false);
  const [modelOnline, setModelOnline] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [analyticsError, setAnalyticsError] = useState("");
  const [historySearch, setHistorySearch] = useState("");
  const [historyStatus, setHistoryStatus] = useState("");
  const [historyDate, setHistoryDate] = useState("");
  const [historySelection, setHistorySelection] = useState(undefined);
  const historyDetailRef = useRef(null);
  const [historyTab, setHistoryTab] = useState("Ringkasan");
  const [renameDraft, setRenameDraft] = useState(null);
  const [archiveDraft, setArchiveDraft] = useState(null);
  const [historyActionError, setHistoryActionError] = useState("");
  const [showRecordingMenu, setShowRecordingMenu] = useState(false);
  const [showLossModal, setShowLossModal] = useState(false);
  const [lossDraft, setLossDraft] = useState({ shrinkage: "", mortality: "" });
  const [confirmedZeroLoss, setConfirmedZeroLoss] = useState(null);
  const [analyticsPeriod, setAnalyticsPeriod] = useState("all");
  const [analyticsSource, setAnalyticsSource] = useState("combined");
  const [cycleDraft, setCycleDraft] = useState(saved.cycle);
  const [orderDraft, setOrderDraft] = useState({
    quantity: "",
    weight: "",
    customerName: "",
  });

  useEffect(() => {
    if (!notice) return undefined;
    const timeout = window.setTimeout(() => setNotice(""), 3800);
    return () => window.clearTimeout(timeout);
  }, [notice]);

  useEffect(() => {
    if (!cycleMenuOpen) return;
    function onPointerDown(event) {
      if (!cycleMenuRef.current?.contains(event.target)) setCycleMenuOpen(false);
    }
    function onKeyDown(event) {
      if (event.key === "Escape") {
        setCycleMenuOpen(false);
        cycleMenuButton.current?.focus();
      }
    }
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [cycleMenuOpen]);

  async function loadDashboard() {
    setStorageLoading(true);
    try {
      const [data, { prices }] = await Promise.all([requestApi("/dashboard"), requestApi("/prices")]);
      let dashboard = data;
      if (data.cycle?.id && data.currentDay >= 2 && data.currentDay <= 3) {
        for (let targetDay = 2; targetDay <= data.currentDay; targetDay += 1) {
          const previousDay = targetDay - 1;
          const previousDayClosed = dashboard.completedDays?.includes(`${dashboard.cycle.name}:day:${previousDay}`);
          const hasTargetLossEstimate = Boolean(completedLossEstimateForDay(dashboard.predictions || [], data.cycle.id, targetDay));
          if (previousDayClosed && !hasTargetLossEstimate) {
            try {
              dashboard = await requestApi(`/cycles/${data.cycle.id}/predictions`, {
                method: "POST",
                body: { day: previousDay },
              });
            } catch (error) {
              setModelError(`Estimasi susut/mati belum dapat dimuat: ${error.message}`);
              break;
            }
          }
        }
      }
      const nextState = dashboardState(dashboard);
      setSaved(nextState);
      setPriceList(prices);
      setStorageError("");
      return nextState;
    } catch (error) {
      setStorageError(error.message);
      return null;
    } finally {
      setStorageLoading(false);
    }
  }

  useEffect(() => {
    void loadDashboard();
    requestApi("/health").then((data) => setModelOnline(data.model === "files_present"))
      .catch(() => setModelOnline(false));
    requestApi("/analytics?period=all").then(setAnalytics).catch((error) => setAnalyticsError(error.message));
  }, []);

  const cycleSales = saved.sales.filter((sale) => saved.cycle.id != null && sale.cycleId === saved.cycle.id);
  const saleKg = cycleSales.reduce((sum, sale) => sum + Number(sale.kg), 0);
  const prediction = mostCompletePrediction(saved.predictions, (item) => (
    saved.cycle.id != null && item.cycleId === saved.cycle.id
  ));
  const day2LossEstimate = saved.currentDay >= 2
    ? completedLossEstimateForDay(saved.predictions, saved.cycle.id, 2)
    : null;
  const day3LossEstimate = saved.currentDay >= 3
    ? completedLossEstimateForDay(saved.predictions, saved.cycle.id, 3)
    : null;
  const activeLossEstimates = [day2LossEstimate, day3LossEstimate].filter(Boolean);
  const lossEstimate = day3LossEstimate ?? day2LossEstimate;
  const cycleLosses = saved.losses.filter((loss) => loss.cycleId === saved.cycle.id);
  const shrinkageKg = cycleLosses.filter((loss) => loss.kind === "shrinkage").reduce((sum, loss) => sum + loss.kg, 0);
  const mortalityKg = cycleLosses.filter((loss) => loss.kind === "mortality").reduce((sum, loss) => sum + loss.kg, 0);
  const deadBirds = cycleLosses.reduce((sum, loss) => sum + loss.birds, 0);
  const actualLossKg = shrinkageKg + mortalityKg;
  const estimatedShrinkageKg = activeLossEstimates.reduce((sum, item) => sum + Number(item.susut_kg || 0), 0);
  const estimatedMortalityKg = activeLossEstimates.reduce((sum, item) => sum + Number(item.mati_kg || 0), 0);
  const displayedShrinkageKg = shrinkageKg > 0 ? shrinkageKg : estimatedShrinkageKg;
  const displayedMortalityKg = mortalityKg > 0 ? mortalityKg : estimatedMortalityKg;
  const displayedLossKg = displayedShrinkageKg + displayedMortalityKg;
  const lossEstimateDaysLabel = activeLossEstimates.length > 1
    ? `Hari ${activeLossEstimates[0].hari}–${activeLossEstimates.at(-1).hari}`
    : lossEstimate ? `Hari ${lossEstimate.hari}` : "";
  const confirmedZeroForDay = confirmedZeroLoss?.cycleId === saved.cycle.id && confirmedZeroLoss?.day === saved.currentDay;
  const shrinkageRecorded = cycleLosses.some((loss) => loss.kind === "shrinkage")
    || (confirmedZeroForDay && confirmedZeroLoss.shrinkage);
  const mortalityRecorded = cycleLosses.some((loss) => loss.kind === "mortality")
    || (confirmedZeroForDay && confirmedZeroLoss.mortality);
  const shrinkageAvailable = shrinkageRecorded || activeLossEstimates.some((item) => Number.isFinite(item.susut_kg));
  const mortalityAvailable = mortalityRecorded || activeLossEstimates.some((item) => Number.isFinite(item.mati_kg));
  const shrinkageCardKg = shrinkageRecorded ? shrinkageKg : displayedShrinkageKg;
  const mortalityCardKg = mortalityRecorded ? mortalityKg : displayedMortalityKg;
  const remainingKg = Math.max(Number(saved.cycle.totalKg || 0) - saleKg - actualLossKg, 0);
  const stockPct = saved.cycle.totalKg ? Math.min((saleKg / saved.cycle.totalKg) * 100, 100) : 0;
  const stockPctLabel = stockPct > 0 && stockPct < 0.01
    ? "<0,01%"
    : `${stockPct.toLocaleString("id-ID", { maximumFractionDigits: 2 })}%`;
  const todayOrders = (saved.orders || []).filter((order) => order.type === "customer" && order.cycleId === saved.cycle.id && order.date === saved.date && order.day === saved.currentDay);
  const todaySaleKg = todayOrders.reduce((sum, order) => sum + order.totalKg, 0);
  const todayRevenue = todayOrders.reduce((sum, order) => sum + order.totalPrice, 0);
  const kgPerEkor = analytics?.kg_per_ekor ?? 0.9104573938520935;
  const draftBirds = Number(cycleDraft.totalBirds);
  const keepRecordedWeight = Boolean(cycleDraft.id && draftBirds === cycleDraft.totalBirdsAtOpen);
  const draftStockKg = keepRecordedWeight
    ? Number(cycleDraft.totalKg)
    : Math.round(draftBirds * kgPerEkor * 1000) / 1000;
  const draftBuyPrice = draftStockKg > 0 ? Number(cycleDraft.totalCapital) / draftStockKg : 0;
  const cycleOrders = (saved.orders || []).filter((order) => order.type === "customer" && order.cycleId === saved.cycle.id);
  const soldBirdCount = cycleOrders.length
    ? cycleOrders.reduce((sum, order) => sum + order.quantity, 0)
    : Math.round(saleKg / kgPerEkor);
  const todayBirdCount = todayOrders.reduce((sum, order) => sum + order.quantity, 0);
  const orderWeight = Number(orderDraft.weight.replace(",", "."));
  const selectedOrderPrice = priceList.find((item) => item.weight === orderWeight);
  const orderTotalKg = (Number(orderDraft.quantity) || 0) * (orderWeight || 0);
  const orderTotalPrice = (Number(orderDraft.quantity) || 0) * (selectedOrderPrice?.price || 0);
  const totalRevenue = cycleSales.reduce((sum, sale) => sum + Number(sale.revenue ?? sale.kg * PRICE_PER_KG), 0);
  const legacyPurchaseOrders = (saved.orders || []).filter((order) => order.cycleId === saved.cycle.id && order.type !== "customer");
  const totalPurchaseCost = legacyPurchaseOrders.length
    ? legacyPurchaseOrders.reduce((sum, order) => sum + order.totalKg * order.buyPrice, 0)
    : Number(saved.cycle.totalCapital ?? Number(saved.cycle.totalKg || 0) * Number(saved.cycle.buyPrice || 0));
  const todayKey = `${saved.cycle.name}:day:${saved.currentDay}`;
  const todayComplete = saved.currentDay === 0 || saved.completedDays.includes(todayKey);
  const cycleReadyForOrders = Boolean(saved.cycle.id && saved.cycle.totalKg > 0
    && saved.cycle.totalBirds > 0 && saved.cycle.totalCapital > 0);
  const nextDay = saved.currentDay;

  const remainingBirds = Math.max(Number(saved.cycle.totalBirds || 0) - soldBirdCount - deadBirds, 0);
  const knownIds = new Set(saved.cycles.map((cycle) => cycle.id));
  const archivedNames = [...new Set(saved.sales.filter((sale) => !knownIds.has(sale.cycleId)).map((sale) => sale.cycleName))];
  const history = [...saved.cycles, ...archivedNames.map((name) => ({ name }))].map((cycle) => {
    const matches = (item) => cycle.id ? item.cycleId === cycle.id : !item.cycleId && item.cycleName === cycle.name;
    const sales = saved.sales.filter(matches).sort((a, b) => a.day - b.day);
    const orders = cycle.id ? saved.orders.filter(matches) : [];
    const losses = cycle.id ? saved.losses.filter(matches) : [];
    const maxEstimateDay = cycle.id === saved.cycle.id ? saved.currentDay : 3;
    const historyEstimates = cycle.id && maxEstimateDay >= 2
      ? [2, 3]
        .filter((day) => day <= maxEstimateDay)
        .map((day) => completedLossEstimateForDay(saved.predictions, cycle.id, day))
        .filter(Boolean)
      : [];
    const actualLoss = losses.reduce((sum, loss) => sum + loss.kg, 0);
    const estimatedLoss = historyEstimates.reduce((sum, item) => sum + Number(item.susut_kg || 0) + Number(item.mati_kg || 0), 0);
    return {
      ...cycle, key: cycle.id ?? cycle.name, sales, orders, losses,
      start: cycle.startedAt ?? sales[0]?.date,
      end: sales.at(-1)?.date,
      prediction: mostCompletePrediction(saved.predictions, matches),
      soldKg: sales.reduce((sum, sale) => sum + sale.kg, 0),
      revenue: sales.reduce((sum, sale) => sum + (sale.revenue ?? 0), 0),
      lossKg: actualLoss > 0 ? actualLoss : estimatedLoss,
      hasEstimatedLoss: actualLoss === 0 && historyEstimates.length > 0,
    };
  }).filter((cycle) => {
    const query = historySearch.trim().toLowerCase();
    const searchable = [cycle.name, cycle.start, formatDate(cycle.start), cycle.end, formatDate(cycle.end)].join(" ").toLowerCase();
    return searchable.includes(query)
      && (!historyStatus || cycle.prediction?.status === historyStatus)
      && (!historyDate || (historyDate >= cycle.start && historyDate <= (cycle.end ?? cycle.start)));
  });
  const selectedHistory = historySelection === undefined ? history[0] : history.find((cycle) => cycle.key === historySelection);
  const forecast = predictionAppearance(prediction?.status, prediction?.profit_pct, prediction?.profit_rp);
  const dashboardPredictionTone = forecast.tone === "loss" ? "loss" : "profit";
  const historyPrediction = selectedHistory?.prediction;
  const historyForecast = predictionAppearance(historyPrediction?.status, historyPrediction?.profit_pct, historyPrediction?.profit_rp);
  const filteredSales = history.flatMap((cycle) => cycle.sales);

  const activeAnalytics = analyticsPeriod === "active";
  const historyCharts = useMemo(() => activeAnalytics ? null : chartHistory(
    analytics?.daily ?? [], saved, analyticsSource, analyticsPeriod
  ), [activeAnalytics, analytics, saved, analyticsSource, analyticsPeriod]);
  const historyAxis = historyCharts && historicalTimeAxis(historyCharts.daily, analyticsPeriod);
  let stockKg = Number(saved.cycle.totalKg || 0);
  const activeDays = [1, 2, 3].map((day) => {
    const orders = saved.cycle.id ? cycleOrders.filter((order) => order.day === day) : [];
    const losses = saved.cycle.id ? cycleLosses.filter((loss) => loss.day === day) : [];
    const soldKg = orders.reduce((sum, order) => sum + order.totalKg, 0);
    const lossKg = losses.reduce((sum, loss) => sum + loss.kg, 0);
    stockKg -= soldKg + lossKg;
    return {
      day,
      sales_kg: orders.length ? soldKg : null,
      revenue: orders.length ? orders.reduce((sum, order) => sum + order.totalPrice, 0) : null,
      stock_kg: orders.length || losses.length ? Math.max(0, stockKg) : null,
      loss_kg: losses.length ? lossKg : null,
    };
  });

  async function updateOperations(task) {
    if (mutation.current || storageLoading || storageError) return;
    mutation.current = true;
    setBusy(true);
    try {
      await task();
    } catch (error) {
      setNotice(error.message);
    } finally {
      mutation.current = false;
      setBusy(false);
    }
  }

  async function refreshPrediction(cycleId, day) {
    if (!cycleId || !day) return;
    setPredictionLoading(true);
    setModelError("");
    try {
      const data = await requestApi(`/cycles/${cycleId}/predictions`, { method: "POST", body: { day } });
      setSaved(dashboardState(data));
      setModelOnline(true);
    } catch (error) {
      setModelError(error.message);
    } finally {
      setPredictionLoading(false);
    }
  }

  function requestPrediction() {
    const day = Math.max(0, ...cycleSales.map((sale) => sale.day));
    if (!day) {
      setModelError("Catat penjualan atau selesaikan input hari pertama untuk mendapatkan estimasi.");
      return;
    }
    void updateOperations(() => refreshPrediction(saved.cycle.id, day));
  }

  function saveOrder(event) {
    event.preventDefault();
    if (mutation.current || storageLoading || storageError) return;
    setOrderError("");
    if (!cycleReadyForOrders) {
      setOrderError("Atur stok awal, jumlah ayam, dan modal pembelian melalui Kelola Siklus sebelum menyimpan pesanan.");
      return;
    }
    if (todayComplete) {
      setOrderError("Pencatatan hari ini sudah ditutup.");
      return;
    }
    const quantity = Number(orderDraft.quantity);
    const weight = orderWeight;
    if (!Number.isSafeInteger(quantity) || quantity < 1) {
      setOrderError("Jumlah ayam harus berupa bilangan bulat minimal 1 ekor.");
      return;
    }
    if (!Number.isFinite(weight) || weight <= 0) {
      setOrderError("Masukkan berat ayam per ekor yang lebih dari 0 kg.");
      return;
    }
    if (!selectedOrderPrice) {
      setOrderError("Berat ayam belum tersedia di Price List. Gunakan salah satu berat yang tercantum.");
      return;
    }
    if (quantity > remainingBirds || orderTotalKg > remainingKg + 1e-9) {
      setOrderError("Pesanan melebihi sisa jumlah ayam atau berat stok yang tersedia.");
      return;
    }

    const cycleId = saved.cycle.id;
    const body = { day: nextDay, quantity, weight, customerName: orderDraft.customerName.trim() };
    const signature = JSON.stringify([cycleId, body]);
    void updateOperations(async () => {
      if (orderAttempt.current?.signature !== signature) {
        orderAttempt.current = { id: createOrderId(), signature };
      }
      const { id } = orderAttempt.current;
      setOrderSaving(true);
      try {
        const data = await requestApi(`/cycles/${cycleId}/orders`, {
          method: "POST", body: { ...body, id },
        });
        const storedOrder = data.orders.find((order) => order.id === id);
        orderAttempt.current = null;
        setSaved(dashboardState(data));
        setOrderDraft({ quantity: "", weight: "", customerName: "" });
        setNotice(storedOrder
          ? `Pesanan ${storedOrder.quantity} ekor berhasil dicatat untuk total ${formatRupiah(storedOrder.totalPrice)}.`
          : "Pesanan berhasil dicatat.");
      } catch (error) {
        setOrderError(error.message);
        return;
      } finally {
        setOrderSaving(false);
      }
    });
  }

  function completeToday() {
    if (busy) return;
    if (!saved.cycle.id) {
      setShowCompleteDay(false);
      setNotice("Atur stok awal melalui Kelola Siklus sebelum menyelesaikan pencatatan.");
      return;
    }
    if (todayComplete) return;
    void updateOperations(async () => {
      const data = await requestApi(`/cycles/${saved.cycle.id}/days/complete`, {
        method: "POST", body: { day: nextDay },
      });
      setSaved(dashboardState(data));
      setShowCompleteDay(false);
      setNotice(nextDay === 3 ? "Input hari ke-3 selesai. Siklus siap diselesaikan." : `Input hari ke-${nextDay} selesai.`);
      await refreshPrediction(saved.cycle.id, nextDay);
    });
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
    const body = {
      name: cycleDraft.name.trim(),
      startedAt: cycleDraft.startedAt,
      totalKg: draftStockKg,
      totalBirds: draftBirds,
      totalCapital: Number(cycleDraft.totalCapital),
    };
    const cycleId = saved.cycle.id;
    void updateOperations(async () => {
      await requestApi(cycleId ? `/cycles/${cycleId}` : "/cycles", {
        method: cycleId ? "PATCH" : "POST", body,
      });
      setShowCycleModal(false);
      setPendingStartDate(null);
      setOrderError("");
      setNotice(cycleId ? "Informasi siklus berhasil diperbarui." : "Siklus baru berhasil dibuat.");
      const updatedDashboard = await loadDashboard();
      if (cycleId && updatedDashboard?.cycle?.id) {
        const completedDays = [1, 2, 3].filter((day) => (
          updatedDashboard.completedDays?.includes(`${updatedDashboard.cycle.name}:day:${day}`)
        ));
        for (const day of completedDays) {
          await refreshPrediction(cycleId, day);
        }
      }
    });
  }

  function openCloseCycle() {
    setCycleMenuOpen(false);
    setCloseCycleError("");
    setShowCloseCycle(true);
  }

  function finishCycle() {
    if (!saved.cycle.id || nextDay !== 3 || !todayComplete || busy) return;
    void updateOperations(async () => {
      setCloseCycleError("");
      try {
        const data = await requestApi(`/cycles/${saved.cycle.id}/rollover`, { method: "POST" });
        setSaved(dashboardState(data));
        setShowCloseCycle(false);
        setPendingStartDate(null);
        setOrderDraft({ quantity: "", weight: "", customerName: "" });
        setOrderError("");
        setModelError("");
        setNotice("Siklus ditutup. Atur stok awal untuk memulai siklus baru.");
      } catch (error) {
        setCloseCycleError(error.message);
      }
    });
  }

  function saveLoss(event) {
    event.preventDefault();
    void updateOperations(async () => {
      const data = await requestApi(`/cycles/${saved.cycle.id}/losses`, {
        method: "PATCH",
        body: { day: nextDay, shrinkage_kg: Number(lossDraft.shrinkage), mortality_kg: Number(lossDraft.mortality) },
      });
      // The dashboard response omits zero totals. Retain explicit zeros confirmed by this save for the current day.
      setConfirmedZeroLoss({
        cycleId: saved.cycle.id,
        day: nextDay,
        shrinkage: lossDraft.shrinkage !== "" && Number(lossDraft.shrinkage) === 0,
        mortality: lossDraft.mortality !== "" && Number(lossDraft.mortality) === 0,
      });
      setSaved(dashboardState(data));
      setShowLossModal(false);
      setNotice("Pencatatan stok berhasil disimpan.");
    });
  }

  const cycleStartDate = saved.cycle.id ? saved.cycle.startedAt : pendingStartDate ?? saved.cycle.startedAt;

  function closeDateEditor() {
    setDateDraft(null);
    editDateButton.current?.focus();
  }

  function saveDate(event) {
    event.preventDefault();
    if (!dateDraft || busy) return;
    const cycle = saved.cycle;
    if (!cycle.id) {
      setPendingStartDate(dateDraft);
      closeDateEditor();
      return;
    }
    if (dateDraft === cycle.startedAt) {
      closeDateEditor();
      return;
    }
    void updateOperations(async () => {
      const updated = await requestApi(`/cycles/${cycle.id}`, {
        method: "PATCH",
        body: {
          startedAt: dateDraft,
          name: cycle.name,
          totalKg: cycle.totalKg,
          totalBirds: cycle.totalBirds,
          totalCapital: cycle.totalCapital,
        },
      });
      setSaved((current) => ({
        ...current,
        cycle: current.cycle.id === updated.id ? updated : current.cycle,
        cycles: current.cycles.map((item) => item.id === updated.id ? updated : item),
      }));
      closeDateEditor();
      setNotice("Tanggal pencatatan berhasil diperbarui.");
      const completedDays = [1, 2, 3].filter((day) => (
        saved.completedDays.includes(`${cycle.name}:day:${day}`)
      ));
      for (const day of completedDays) {
        await refreshPrediction(cycle.id, day);
      }
    });
  }

  function openCycleSettings() {
    const cycle = saved.cycle;
    setCycleDraft({
      ...cycle,
      startedAt: cycleStartDate,
      totalBirds: cycle.id ? cycle.totalBirds : "",
      totalCapital: cycle.id ? cycle.totalCapital : "",
      totalBirdsAtOpen: cycle.totalBirds,
    });
    setShowCycleModal(true);
  }

  function showHistoryDetail(cycleKey) {
    setHistorySelection(cycleKey);
    setHistoryTab("Ringkasan");
    requestAnimationFrame(() => {
      const panel = historyDetailRef.current;
      if (!panel) return;
      const stacked = panel.getBoundingClientRect().top >= panel.previousElementSibling.getBoundingClientRect().bottom;
      panel.focus({ preventScroll: true });
      panel.scrollIntoView({
        behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
        block: stacked ? "start" : "nearest",
        inline: "nearest",
      });
    });
  }

  function startHistoryAction(setDraft, cycle) {
    setHistoryActionError("");
    setDraft({ id: cycle.id, name: cycle.name });
  }

  function saveHistoryName(event) {
    event.preventDefault();
    void updateOperations(async () => {
      setHistoryActionError("");
      try {
        const data = await requestApi(`/cycles/${renameDraft.id}/name`, {
          method: "PATCH", body: { name: renameDraft.name.trim() },
        });
        setSaved(dashboardState(data));
        setRenameDraft(null);
        setNotice("Nama siklus diperbarui.");
      } catch (error) {
        setHistoryActionError(error.message);
      }
    });
  }

  function archiveHistoryCycle() {
    void updateOperations(async () => {
      setHistoryActionError("");
      try {
        const data = await requestApi(`/cycles/${archiveDraft.id}`, { method: "DELETE" });
        setSaved(dashboardState(data));
        setHistorySelection((current) => current === archiveDraft.id ? undefined : current);
        setArchiveDraft(null);
        setNotice("Siklus diarsipkan dan dikeluarkan dari riwayat.");
      } catch (error) {
        setHistoryActionError(error.message);
      }
    });
  }

  async function exportExcel(sales = filteredSales) {
    try {
      const file = await requestApi("/history/export/xlsx", {
        method: "POST",
        body: { sale_ids: sales.map((sale) => sale.id) },
        responseType: "blob",
      });
      const url = URL.createObjectURL(file);
      const link = document.createElement("a");
      link.href = url;
      link.download = "riwayat-penjualan-apm.xlsx";
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) {
      setNotice(error.message);
    }
  }

  const nav = [
    { key: "dashboard", label: "Dashboard Status", icon: Home },
    { key: "chatbot", label: "AI Business Advisor", icon: Sparkles },
    { key: "history", label: "Riwayat Prediksi", icon: Clock3 },
  ];

  return (
    <div className="app-shell">
      {mobileNavOpen && <button className="mobile-backdrop" aria-label="Tutup menu" onClick={() => setMobileNavOpen(false)} />}
      <aside className={`sidebar ${mobileNavOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <img className="brand-logo" src={apmLogo} alt="Logo Angga Putra Mandiri" />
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
          <div className="cycle-date">Mulai {formatDate(cycleStartDate, shortDate)}</div>
        </div>
        <div className="sidebar-bottom">
          <div className="sidebar-foot">Pencatatan tersimpan di database.</div>
          {onLogout && <button type="button" className="nav-item sidebar-logout" onClick={onLogout} disabled={loggingOut}>
            <LogOut size={16} aria-hidden="true" />{loggingOut ? "Mengakhiri sesi…" : "Keluar"}
          </button>}
          {logoutError && <p className="sidebar-foot" role="alert">{logoutError}</p>}
        </div>
      </aside>

      <main className={`main-area page-${page}`}>
        <div className="page-content">
          {page === "dashboard" && (
            <>
              <div className="page-heading">
                <IconButton label="Buka menu" className="menu-toggle" onClick={() => setMobileNavOpen(true)}><Menu size={20} /></IconButton>
                <div>
                  <h1>Dashboard Status</h1>
                  <p>Pantau penjualan, estimasi hasil siklus, dan kondisi stok.</p>
                </div>
                <div className="cycle-menu" ref={cycleMenuRef}>
                  <button ref={cycleMenuButton} className="button button-outline cycle-menu-trigger" type="button"
                    aria-expanded={cycleMenuOpen} aria-controls={cycleMenuOpen ? "cycle-menu-options" : undefined}
                    onClick={() => setCycleMenuOpen((open) => !open)}>
                    <Settings2 size={16} aria-hidden="true" /> Kelola Siklus <ChevronDown size={15} aria-hidden="true" />
                  </button>
                  {cycleMenuOpen && <div className="cycle-menu-options" id="cycle-menu-options">
                    <button type="button" onClick={() => { setCycleMenuOpen(false); openCycleSettings(); }}>Edit Pengaturan Siklus</button>
                    <button type="button" onClick={openCloseCycle}>Tutup Siklus</button>
                  </div>}
                </div>
              </div>

              <div className="cycle-banner">
                <div className="cycle-banner-info">
                  <span className="cycle-pill">
                    <small className="cycle-pill-name">{saved.cycle.name.toUpperCase()}</small>
                    <strong className="cycle-pill-day">HARI {nextDay || "—"}</strong>
                    <small>/ 3</small>
                    <i className="cycle-segments" aria-hidden="true">{[1, 2, 3].map((day) => <i key={day} className={day <= nextDay ? "filled" : ""} />)}</i>
                  </span>
                  <span className="banner-date"><CalendarDays size={15} />{formatDate(cycleStartDate, { weekday: "long", day: "numeric", month: "long", year: "numeric" })}</span>
                  <button ref={editDateButton} className="button button-outline compact-button" type="button"
                    disabled={storageLoading || busy || Boolean(storageError)} onClick={() => setDateDraft(cycleStartDate)}>Edit Tanggal</button>
                </div>
              </div>

              <section className="status-summary-grid" aria-label="Ringkasan status">
                <StatusCard icon={ShoppingCart} label="PENJUALAN HARI INI" value={formatRupiah(todayRevenue)} detail={`${todayBirdCount.toLocaleString("id-ID")} ekor • ${formatKg(todaySaleKg)} • ${todayOrders.length} pesanan`} />
                <StatusCard icon={TrendingUp} label="ESTIMASI HASIL SIKLUS" tone="estimate" predictionTone={dashboardPredictionTone}
                  badge={forecast.status} value={forecast.status ? formatProfitPct(prediction.profit_pct) : "—"}
                  detail={forecast.status
                    ? <><span className="prediction-amount">{formatRupiah(prediction.profit_rp)}</span>
                       {[1, 2, 3].includes(Number(prediction.hari_terisi)) && ` • Prediksi Hari ${Number(prediction.hari_terisi)}`}</>
                    : modelOnline === false ? "Model belum tersedia" : "Belum ada prediksi"} />
                <StatusCard icon={Package} label="SISA AYAM" value={`${remainingBirds.toLocaleString("id-ID")} ekor`} detail={`≈ ${formatKg(remainingKg, 3)} • dari ${Number(saved.cycle.totalBirds || 0).toLocaleString("id-ID")} ekor awal`} />
              </section>

              <section className="panel stock-panel">
                <div className="stock-heading"><h2>Pantau Stok &amp; Siklus</h2></div>
                <div className="stock-content">
                  <div className="stock-progress-wrap">
                    <div className="progress-ring" style={{ "--progress": `${stockPct}%` }}>
                      <div><strong>{stockPctLabel}</strong><span>terjual</span></div>
                    </div>
                    <div className="progress-copy">
                      <div className="progress-title">{stockPctLabel} stok awal tercatat terjual</div>
                      <p>Berdasarkan penjualan yang dicatat dalam siklus ini.</p>
                      <div className="stock-stats">
                        <StockStat icon={Egg} title="Ayam terjual" value={formatKg(saleKg)} />
                        <StockStat icon={Layers3} title="Sisa ayam" value={`${remainingBirds.toLocaleString("id-ID")} ekor`} />
                        <StockStat icon={AlertTriangle}
                          title={lossEstimateDaysLabel && actualLossKg === 0 ? `Susut & mati · estimasi ${lossEstimateDaysLabel}` : "Susut & mati"}
                          value={formatKg(displayedLossKg)} />
                      </div>
                    </div>
                  </div>
                </div>
                {prediction?.peringatan_risiko_rugi && (
                  <div className="model-warning"><AlertTriangle size={16} /><div><strong>Ada risiko siklus merugi</strong><span>Estimasi model berada di bawah ambang peringatan Hari {prediction.hari_terisi}.</span></div></div>
                )}
              </section>

              <section className="panel order-input-panel" ref={orderFormRef}>
                <div className="order-input-heading">
                  <span className="order-input-icon"><ShoppingCart size={25} aria-hidden="true" /></span>
                  <h2>Input Pesanan</h2>
                </div>
                <form className="order-input-form" onSubmit={saveOrder} noValidate aria-busy={orderSaving}>
                  <div className="order-input-fields">
                    <label className="order-field">
                      <span>Jumlah ayam (ekor)</span>
                      <GroupedNumberInput inputRef={orderQuantityRef} placeholder="contoh: 40" value={orderDraft.quantity}
                        onChange={(quantity) => setOrderDraft((current) => ({ ...current, quantity }))} />
                    </label>
                    <label className="order-field">
                      <span>Berat ayam per ekor (kg)</span>
                      <input type="text" inputMode="decimal" placeholder="contoh: 0,85" value={orderDraft.weight}
                        onChange={(event) => {
                          const weight = event.target.value.replace(".", ",").replace(/^0(?=\d+$)/, "0,");
                          if (/^\d*(,\d{0,3})?$/.test(weight)) setOrderDraft((current) => ({ ...current, weight }));
                        }} required />
                    </label>
                    <div className="order-estimate" aria-live="polite">
                      <span>Estimasi berat:</span>
                      <strong>{formatKg(orderTotalKg)}</strong>
                      <small>{selectedOrderPrice || !orderDraft.weight ? `≈ ${formatRupiah(orderTotalPrice)}` : "Berat tidak tersedia di Price List"}</small>
                    </div>
                    <label className="order-field">
                      <span>Nama pelanggan (opsional)</span>
                      <input type="text" maxLength="60" placeholder="contoh: pelanggan A" value={orderDraft.customerName} onChange={(event) => setOrderDraft((current) => ({ ...current, customerName: event.target.value }))} />
                    </label>
                    <button className="button button-green order-save-button" type="submit"
                      disabled={(Boolean(saved.cycle.id) && todayComplete) || busy || storageLoading || Boolean(storageError)}>
                      <Save size={14} aria-hidden="true" /> {orderSaving ? "Menyimpan…" : "Simpan Pesanan"}
                    </button>
                  </div>
                  <div className="order-input-note"><Info size={14} aria-hidden="true" /><span>{!storageLoading && !storageError && !cycleReadyForOrders
                    ? "Atur stok awal melalui Kelola Siklus sebelum menyimpan pesanan."
                    : saved.cycle.id && todayComplete ? "Input hari ini sudah selesai. Lanjutkan ke hari berikutnya."
                    : "Harga jual otomatis dari Price List sesuai berat ayam per ekor. Pesanan tersimpan akan muncul di ringkasan hari ini."}</span></div>
                  {orderError && <p className="order-input-note order-input-error" role="alert"><AlertTriangle size={14} aria-hidden="true" />{orderError}</p>}
                </form>
              </section>

              <section className="panel overall-recording-panel">
                <h2>Pencatatan Keseluruhan</h2>
                <p className="overall-subtitle">Rekap akumulasi pencatatan pada {saved.cycle.name}{nextDay ? ` (sampai Hari ${nextDay}).` : "."}</p>
                <div className="overall-layout">
                  <div className="overall-grid">
                    <StatusCard icon={ShoppingCart} label="Total Ayam Terjual" value={`${soldBirdCount.toLocaleString("id-ID")} ekor`} detail={formatKg(saleKg)} />
                    <StatusCard icon={ArrowDown} label="Susut Ayam" value={formatKg(shrinkageAvailable ? shrinkageCardKg : 0)}
                      tone={shrinkageAvailable && shrinkageCardKg > 0 ? "loss-shrinkage" : ""}
                      detail={shrinkageRecorded ? "Tercatat" : shrinkageAvailable ? `Estimasi ${lossEstimateDaysLabel}` : "Belum dicatat"} />
                    <StatusCard icon={X} label="Ayam Mati / Tidak Layak Jual" value={formatKg(mortalityAvailable ? mortalityCardKg : 0)}
                      tone={mortalityAvailable && mortalityCardKg > 0 ? "loss-mortality" : ""}
                      detail={mortalityRecorded ? deadBirds ? `${deadBirds} ekor tercatat` : "Berat tercatat" : mortalityAvailable ? `Estimasi ${lossEstimateDaysLabel}` : "Belum dicatat"} />
                    <StatusCard icon={Banknote} label="Total Pendapatan Penjualan" value={formatRupiah(totalRevenue)} fitCurrency />
                    <StatusCard icon={ClipboardList} label="Total Modal Pembelian Ayam" value={formatRupiah(totalPurchaseCost)} fitCurrency />
                  </div>
                  <div className="cycle-forecast prediction-card" data-prediction-tone={dashboardPredictionTone}>
                    <h3>Estimasi Hasil Siklus</h3>
                    <strong><BarChart3 size={16} /> Status: {forecast.status ?? "Belum tersedia"}</strong>
                    <p>Estimasi Profit: {forecast.status ? <span className="prediction-amount">{formatRupiah(prediction.profit_rp)}</span> : "—"}</p>
                    <small>{forecast.status
                      ? <><span className="prediction-figure">{formatProfitPct(prediction.profit_pct, { signed: true })}</span>
                        {[1, 2, 3].includes(Number(prediction.hari_terisi)) && ` • Prediksi Hari ${Number(prediction.hari_terisi)}`}</>
                      : "Akan dihitung setelah penjualan hari pertama dicatat."}</small>
                  </div>
                </div>
                <div className="recording-actions">
                  <button className="button button-outline" type="button" onClick={() => setShowRecordingMenu(true)} disabled={busy || storageLoading || Boolean(storageError)}><Pencil size={15} /> Edit Pencatatan</button>
                  <button className="button button-green" type="button" disabled={!saved.cycle.id} onClick={() => { setHistorySelection(saved.cycle.id); setHistorySearch(""); setHistoryStatus(""); setHistoryDate(""); setHistoryTab("Ringkasan"); setPage("history"); }}><ClipboardList size={15} /> Lihat di Riwayat</button>
                </div>
              </section>

              <section className="analytics-section">
                <div className="analytics-title-row"><div><h2>Grafik &amp; Analisis Siklus</h2></div>
                  <div className="analytics-filters">
                    {!activeAnalytics && <select className="analytics-period" aria-label="Sumber grafik historis" value={analyticsSource} onChange={(event) => setAnalyticsSource(event.target.value)}>
                      <option value="combined">Kedua sumber</option><option value="ds">Referensi historis</option><option value="app">Pencatatan aplikasi</option>
                    </select>}
                    <select className="analytics-period" aria-label="Periode grafik historis" value={analyticsPeriod} onChange={(event) => setAnalyticsPeriod(event.target.value)}><option value="all">Seluruh histori</option><option value="30">30 hari terakhir</option><option value="14">14 hari terakhir</option><option value="7">7 hari terakhir</option><option value="active">Siklus aktif</option></select>
                  </div>
                </div>
                {!activeAnalytics && analyticsError && <div className="analytics-error"><AlertTriangle size={15} />{analyticsError}</div>}
                {activeAnalytics ? <div className="analytics-grid" key={saved.cycle.id}>
                  <LineChartPanel title="Penjualan siklus aktif" subtitle="Volume per hari · kg" data={activeDays} valueKey="sales_kg" label="Penjualan" format={(value) => formatKg(value, 3)} />
                  <LineChartPanel title="Omzet siklus aktif" subtitle="Pendapatan per hari · rupiah" data={activeDays} valueKey="revenue" label="Omzet" format={formatRupiah} />
                  <StockChartPanel title="Stok aktual dan penyesuaian" subtitle="Stok tercatat dan susut/mati aktual · kg" data={activeDays} />
                </div> : <div className="analytics-grid" key={`${analyticsSource}:${analyticsPeriod}`}>
                  <HistoricalChart title="Pembelian vs penjualan per minggu (kg)" data={historyCharts.weekly} axis={historyAxis} series={[{ key: "purchases_kg", label: "Pembelian" }, { key: "sales_kg", label: "Penjualan" }]} format={(value) => formatKg(value, 3)} />
                  <HistoricalChart title="Harga jual vs harga beli (Rp/kg)" data={historyCharts.weekly} axis={historyAxis} series={[{ key: "sell_price", label: "Harga jual" }, { key: "buy_price", label: "Harga beli" }]} format={(value) => `${formatRupiah(value)}/kg`} />
                  <HistoricalChart wide title="Stok akhir dan kejadian susut/mati yang tercatat" data={historyCharts.daily} axis={historyAxis} series={[{ key: "stock_kg", label: "Stok akhir" }, { key: "losses", label: "Susut & mati" }]} format={(value) => formatKg(value, 3)} />
                </div>}
                <div className="analytics-disclaimer"><CircleHelp size={14} /><span>{activeAnalytics
                  ? "Grafik siklus aktif menggunakan transaksi yang tersimpan di PostgreSQL."
                  : <>
                    {analyticsSource === "combined" && historyCharts.cutoff && `Referensi historis hingga ${formatDate(historyCharts.cutoff)}. Pencatatan aplikasi pada tanggal yang sama atau lebih awal tersedia melalui filter Pencatatan aplikasi. `}
                    {analyticsSource !== "ds" && "Pembelian memakai berat dan modal awal siklus. Stok menunjukkan saldo siklus yang memiliki pencatatan pada tanggal tersebut. "}
                    Filter hari dihitung dari tanggal terakhir yang tersedia pada sumber terpilih.
                  </>}</span></div>
              </section>

            </>
          )}

          {page === "history" && (
            <div className="secondary-page cycle-history">
              <div className="page-heading">
                <IconButton label="Buka menu" className="menu-toggle" onClick={() => setMobileNavOpen(true)}><Menu size={20} /></IconButton>
                <div><h1><ClipboardList size={22} /> Riwayat Prediksi</h1><p>Kumpulan hasil pencatatan dan prediksi setiap siklus.</p></div>
                <button className="button button-green" type="button" onClick={() => exportExcel()}><Download size={16} /> Ekspor Excel</button>
              </div>
              <div className="history-filters">
                <input type="search" aria-label="Cari siklus atau tanggal" placeholder="Cari siklus atau tanggal" value={historySearch} onChange={(event) => setHistorySearch(event.target.value)} />
                <label className="history-status-filter"><Filter size={15} aria-hidden="true" /><select aria-label="Status prediksi" value={historyStatus} onChange={(event) => setHistoryStatus(event.target.value)}><option value="">Semua Status</option><option>Untung</option><option>Rugi</option><option>Impas</option></select><ChevronDown size={14} className="filter-chevron" aria-hidden="true" /></label>
                <label><CalendarDays size={15} /><input type="date" aria-label="Filter tanggal siklus" value={historyDate} onChange={(event) => setHistoryDate(event.target.value)} /></label>
              </div>
              <div className="history-layout">
                <section className="panel table-panel" aria-label="Daftar siklus">
                  {history.length ? <div className="table-scroll" role="region" aria-label="Tabel riwayat prediksi" tabIndex={0}><table>
                    <thead><tr><th>Siklus</th><th>Periode</th><th>Pesanan</th><th>Terjual</th><th>Pendapatan</th><th>Estimasi Profit</th><th>Status</th><th>Aksi</th></tr></thead>
                    <tbody>{history.map((cycle) => <tr key={cycle.key} className={cycle.key === selectedHistory?.key ? "selected-cycle" : ""}>
                      <td><strong>{cycle.name}</strong></td>
                      <td>{formatDate(cycle.start, shortDate)}{cycle.end && cycle.end !== cycle.start ? ` – ${formatDate(cycle.end, shortDate)}` : ""}</td>
                      <td>{cycle.id ? cycle.orders.length : "—"}</td><td>{formatKg(cycle.soldKg)}</td><td>{formatRupiah(cycle.revenue)}</td>
                      <td>{cycle.prediction ? formatProfitPct(cycle.prediction.profit_pct, { signed: true }) : "—"}</td>
                      <td><PredictionBadge prediction={cycle.prediction} /></td>
                      <td><div className="history-row-actions">
                        <IconButton label={`Lihat detail ${cycle.name}`} title="Lihat Detail"
                          pressed={cycle.key === selectedHistory?.key} controls={selectedHistory ? "history-cycle-detail" : undefined}
                          onClick={() => showHistoryDetail(cycle.key)}><Eye size={15} /></IconButton>
                        <IconButton label={`Edit ${cycle.name}`} disabled={!cycle.id || busy} onClick={() => startHistoryAction(setRenameDraft, cycle)}><Pencil size={15} /></IconButton>
                        <IconButton label={`Ekspor ${cycle.name}`} onClick={() => exportExcel(cycle.sales)}><Download size={15} /></IconButton>
                        <IconButton className="history-delete-button" label={`Hapus ${cycle.name}`}
                          title={cycle.status === "active" ? "Selesaikan siklus sebelum menghapusnya dari riwayat" : `Hapus ${cycle.name}`}
                          disabled={!cycle.id || cycle.status !== "completed" || busy} onClick={() => startHistoryAction(setArchiveDraft, cycle)}><Trash2 size={15} /></IconButton>
                      </div></td>
                    </tr>)}</tbody>
                  </table></div> : <EmptyTable onAdd={openOrderForm} />}
                  <div className="history-count"><span>Menampilkan {history.length} siklus.</span>{history.length > 0 && <span className="history-scroll-hint">Geser tabel untuk melihat semua kolom.</span>}</div>
                </section>
                {selectedHistory && <section ref={historyDetailRef} id="history-cycle-detail" tabIndex={-1} className="panel history-detail" aria-label="Detail siklus">
                  <div className="history-detail-head">
                    <span className="record-icon"><ClipboardList size={18} /></span>
                    <div className="history-detail-title"><div className="history-detail-heading"><h2>{selectedHistory.name}</h2><PredictionBadge prediction={selectedHistory.prediction} /></div><p>{formatDate(selectedHistory.start, shortDate)}{selectedHistory.end && selectedHistory.end !== selectedHistory.start ? ` – ${formatDate(selectedHistory.end, shortDate)}` : ""}</p></div>
                    <IconButton label="Tutup detail siklus" onClick={() => setHistorySelection(null)}><X size={16} /></IconButton>
                  </div>
                  <div className="history-detail-tabs" aria-label="Kategori detail">
                    {["Ringkasan", "Pemesanan", "Pencatatan Stok", "Hasil Prediksi"].map((tab) => <button key={tab} type="button" aria-pressed={historyTab === tab} onClick={() => setHistoryTab(tab)}>{tab}</button>)}
                  </div>
                  {historyTab === "Ringkasan" && <div className="history-metrics">
                    <StatusCard icon={ShoppingCart} label="Total Pesanan" value={selectedHistory.id ? `${selectedHistory.orders.length} pesanan` : "—"} />
                    <StatusCard icon={Banknote} label="Modal Pembelian" value={selectedHistory.totalCapital == null ? "—" : formatRupiah(selectedHistory.totalCapital)} />
                    <StatusCard icon={Package} label="Total Terjual" value={formatKg(selectedHistory.soldKg)} />
                    <StatusCard icon={AlertTriangle} label="Susut / Ayam Mati" value={selectedHistory.id ? formatKg(selectedHistory.lossKg) : "—"} detail={selectedHistory.hasEstimatedLoss ? "Estimasi harian" : undefined} />
                    <StatusCard icon={Banknote} label="Total Pendapatan" value={formatRupiah(selectedHistory.revenue)} />
                    <StatusCard icon={Layers3} label="Sisa Stok" value={selectedHistory.totalKg == null ? "—" : formatKg(Math.max(0, selectedHistory.totalKg - selectedHistory.soldKg - selectedHistory.lossKg))} />
                  </div>}
                  {historyTab === "Pemesanan" && <div className="today-orders-list">{selectedHistory.orders.length ? selectedHistory.orders.map((order) => <div className="today-order-row" key={order.id}><div><strong>{order.customerName || "Pesanan"}</strong><span>Hari {order.day} · {order.quantity} ekor · {formatKg(order.totalKg)}</span></div><strong>{formatRupiah(order.totalPrice)}</strong></div>) : <p className="orders-empty">Belum ada pesanan tercatat.</p>}</div>}
                  {historyTab === "Pencatatan Stok" && <div className="today-orders-list">{selectedHistory.losses.length ? selectedHistory.losses.map((loss) => <div className="today-order-row" key={loss.id}><strong>Hari {loss.day} · {loss.kind === "mortality" ? "Ayam Mati" : "Susut"}</strong><span>{formatKg(loss.kg)}</span></div>) : <p className="orders-empty">Belum ada susut atau kematian tercatat.</p>}</div>}
                  {(historyTab === "Ringkasan" || historyTab === "Hasil Prediksi") && <div
                    className="cycle-forecast prediction-card"
                    data-prediction-tone={historyForecast.tone}>
                    <h3>Estimasi Hasil Siklus</h3>
                    {historyForecast.status ? <>
                      <strong>{historyForecast.status}</strong>
                      <p>Estimasi Profit: {formatProfitPct(historyPrediction.profit_pct)}</p>
                      <p>Estimasi hasil: <span className="prediction-amount">{formatRupiah(historyPrediction.profit_rp)}</span></p>
                      {String(historyPrediction.id).startsWith("legacy:") && <small>Prediksi dari riwayat impor. Sumber input tidak tercatat.</small>}
                    </> : <p>Belum ada prediksi untuk siklus ini.</p>}
                    {historyTab === "Hasil Prediksi" && selectedHistory.id === saved.cycle.id && <button className="button button-outline compact-button" type="button" onClick={requestPrediction} disabled={busy}><RotateCcw size={14} /> Perbarui Prediksi</button>}
                  </div>}
                </section>}
              </div>
            </div>
          )}

          <Chatbot
            Modal={Modal}
            hidden={page !== "chatbot"}
            onOpenMenu={() => setMobileNavOpen(true)}
            cycleName={saved.cycle.name}
            cycleDay={nextDay}
            hasPrediction={Boolean(prediction)}
          />
        </div>
      </main>

      {page === "dashboard" && (
        <div className="daily-footer">
          <button className="button button-outline" type="button" onClick={() => setShowOrdersModal(true)}><ClipboardList size={15} /> Lihat Pesanan Hari Ini</button>
          <button className="button button-green" type="button" onClick={() => setShowCompleteDay(true)}
            disabled={(Boolean(saved.cycle.id) && todayComplete) || busy || storageLoading || Boolean(storageError)}>
            <Check size={15} aria-hidden="true" /> Selesai Input Hari Ini
          </button>
          {nextDay === 3 && <button className="button button-green" type="button" onClick={openCloseCycle} disabled={!todayComplete || busy || Boolean(storageError)}><RotateCcw size={15} /> Siklus Selesai</button>}
        </div>
      )}

      {storageError && <div className="model-error" role="alert"><AlertTriangle size={17} /><span>{storageError}</span><button type="button" onClick={loadDashboard}>Coba lagi</button></div>}
      {modelError && <div className="model-error" role="status"><AlertTriangle size={17} /><span>{modelError}</span><button type="button" aria-label="Tutup pesan" onClick={() => setModelError("")}><X size={15} /></button></div>}
      {notice && <div className="toast" role="status"><Check size={16} />{notice}<button type="button" aria-label="Tutup pesan" onClick={() => setNotice("")}><X size={14} /></button></div>}
      {showCloseCycle && (
        <Modal title="Tutup Siklus?" variant="cycle-settings" onClose={() => { if (!busy) setShowCloseCycle(false); }}>
          <p>Ringkasan akan disimpan ke riwayat. Isi stok awal dan total pembelian untuk memulai siklus berikutnya.</p>
          {(!saved.cycle.id || nextDay !== 3 || !todayComplete || closeCycleError) &&
            <p className="order-input-note order-input-error" role="alert">{closeCycleError ||
              (saved.cycle.id ? "Selesaikan pencatatan Hari 3 sebelum menutup siklus." : "Belum ada siklus aktif yang bisa ditutup.")}</p>}
          <div className="date-editor-actions">
            <button className="button date-editor-cancel" type="button" disabled={busy} onClick={() => setShowCloseCycle(false)} autoFocus>Batal</button>
            <button className="button button-green" type="button" onClick={finishCycle}
              disabled={!saved.cycle.id || nextDay !== 3 || !todayComplete || busy || storageLoading || Boolean(storageError)}>Konfirmasi</button>
          </div>
        </Modal>
      )}
      {renameDraft && (
        <Modal title="Edit Siklus" variant="cycle-settings" onClose={() => { if (!busy) setRenameDraft(null); }}>
          <form className="cycle-settings-form" onSubmit={saveHistoryName}>
            <label className="cycle-settings-field"><span>Nama siklus</span>
              <input type="text" value={renameDraft.name} maxLength={100} autoFocus required
                onChange={(event) => setRenameDraft({ ...renameDraft, name: event.target.value })} />
            </label>
            {historyActionError && <p className="order-input-note order-input-error" role="alert">{historyActionError}</p>}
            <div className="date-editor-actions">
              <button className="button date-editor-cancel" type="button" disabled={busy} onClick={() => setRenameDraft(null)}>Batal</button>
              <button className="button button-green" type="submit" disabled={busy}>Simpan</button>
            </div>
          </form>
        </Modal>
      )}
      {archiveDraft && (
        <Modal title="Hapus dari riwayat?" variant="cycle-settings" onClose={() => { if (!busy) setArchiveDraft(null); }}>
          <p><strong>{archiveDraft.name}</strong> akan diarsipkan. Pesanan, pencatatan stok, dan prediksinya tetap tersimpan di database.</p>
          {historyActionError && <p className="order-input-note order-input-error" role="alert">{historyActionError}</p>}
          <div className="date-editor-actions">
            <button className="button date-editor-cancel" type="button" disabled={busy} onClick={() => setArchiveDraft(null)} autoFocus>Batal</button>
            <button className="button button-green" type="button" disabled={busy} onClick={archiveHistoryCycle}>Hapus</button>
          </div>
        </Modal>
      )}
      {showCompleteDay && (
        <Modal title="Selesai Input Hari Ini?" variant="day-completion" onClose={() => { if (!busy) setShowCompleteDay(false); }}>
          <div className="day-completion-warning">
            <span className="day-completion-icon"><AlertTriangle size={22} aria-hidden="true" /></span>
            <div>
              <strong>Pastikan semua data Hari {nextDay || 1} sudah benar.</strong>
              <p>Setelah dikonfirmasi, pencatatan Hari {nextDay || 1} ditutup{nextDay === 3
                ? " dan siklus siap diselesaikan."
                : <> dan dashboard pindah ke <b>Hari {(nextDay || 1) + 1}</b>.</>}</p>
            </div>
          </div>
          <dl className="day-completion-summary">
            <div><dt>Pesanan</dt><dd>{todayOrders.length}</dd></div>
            <div><dt>Ayam terjual</dt><dd>{todayBirdCount.toLocaleString("id-ID")} ekor</dd></div>
            <div><dt>Berat</dt><dd>{formatKg(todaySaleKg)}</dd></div>
            <div><dt>Penjualan</dt><dd>{formatRupiah(todayRevenue)}</dd></div>
          </dl>
          {(todayOrders.length === 0 || (nextDay > 1 && !cycleLosses.some((loss) => loss.day === nextDay))) && (
            <ul className="day-completion-notes">
              {todayOrders.length === 0 && <li>Belum ada pesanan yang dicatat hari ini.</li>}
              {nextDay > 1 && !cycleLosses.some((loss) => loss.day === nextDay) && <li>Susut &amp; ayam mati belum dicatat (Edit Pencatatan).</li>}
            </ul>
          )}
          <div className="day-completion-actions">
            <button className="button date-editor-cancel" type="button" onClick={() => setShowCompleteDay(false)} disabled={busy} autoFocus>Periksa Lagi</button>
            <button className="button button-green" type="button" onClick={completeToday} disabled={busy}>Ya, Selesai Input</button>
          </div>
        </Modal>
      )}
      {showOrdersModal && (
        <Modal title="Pesanan Hari Ini" variant="today-orders"
          subtitle={`${saved.cycle.name} · ${nextDay ? `Hari ${nextDay}` : "Belum dimulai"}`}
          headerAside={<span className="today-orders-count">{todayOrders.length.toLocaleString("id-ID")} Pesanan</span>}
          onClose={() => setShowOrdersModal(false)}>
          <dl className="today-orders-summary">
            <div><dt>Total ayam terjual</dt><dd>{todayBirdCount.toLocaleString("id-ID")} ekor</dd></div>
            <div><dt>Total berat</dt><dd>{formatKg(todaySaleKg, 3)}</dd></div>
          </dl>
          <div className="today-orders-heading"><h3>Daftar Pesanan</h3><span>Terbaru</span></div>
          {todayOrders.length ? (
            <div className="today-orders-list">
              {todayOrders.map((order) => (
                <div className="today-order-row" key={order.id}>
                  <div>
                    <strong>{order.customerName || "Pesanan tanpa nama"}</strong>
                    <span>{order.quantity.toLocaleString("id-ID")} ekor · {formatWeight(order.weightPerBird)} · {formatRupiah(order.pricePerBird)}/ekor</span>
                  </div>
                  <strong>{formatRupiah(order.totalPrice)}</strong>
                </div>
              ))}
            </div>
          ) : <p className="today-orders-empty">Belum ada pesanan.</p>}
          <div className="date-editor-actions">
            <button className="button button-outline" type="button" onClick={() => setShowOrdersModal(false)} autoFocus>Tutup</button>
          </div>
        </Modal>
      )}
      {showRecordingMenu && (
        <Modal title="Edit Pencatatan" variant="recording-menu" onClose={() => setShowRecordingMenu(false)}>
          <p className="recording-menu-description">Pilih catatan {saved.cycle.name} yang ingin diperbarui.</p>
          <div className="recording-menu-options">
            <button className="button button-outline" type="button" onClick={() => {
              setShowRecordingMenu(false);
              openCycleSettings();
            }}>Stok awal dan total pembelian <span aria-hidden="true">›</span></button>
            <button className="button button-outline" type="button" disabled={todayComplete} onClick={() => {
              setShowRecordingMenu(false);
              setLossDraft({
                shrinkage: cycleLosses.some((loss) => loss.kind === "shrinkage") ? Number(shrinkageKg.toFixed(3)) : "",
                mortality: cycleLosses.some((loss) => loss.kind === "mortality") ? Number(mortalityKg.toFixed(3)) : "",
              });
              setShowLossModal(true);
            }}>Susut dan ayam mati <span aria-hidden="true">›</span></button>
          </div>
          {todayComplete && <p className="recording-menu-hint">{saved.cycle.id ? "Pencatatan hari ini sudah ditutup." : "Atur stok awal untuk mulai mencatat susut dan ayam mati."}</p>}
          <h3>Pesanan seluruh siklus</h3>
          {cycleOrders.length ? <div className="today-orders-list">
            {cycleOrders.map((order) => (
              <div className="today-order-row" key={order.id}>
                <div>
                  <strong>{order.customerName || "Pesanan tanpa nama"}</strong>
                  <span>Hari {order.day} · {order.quantity.toLocaleString("id-ID")} ekor · {formatKg(order.totalKg, 3)}</span>
                </div>
                <strong>{formatRupiah(order.totalPrice)}</strong>
              </div>
            ))}
          </div> : <p className="recording-menu-empty">Belum ada pesanan di hari ini.</p>}
          <div className="date-editor-actions">
            <button className="button button-outline" type="button" onClick={() => setShowRecordingMenu(false)}>Tutup</button>
          </div>
        </Modal>
      )}
      {showLossModal && (
        <Modal title="Catat Susut & Mati" variant="cycle-settings"
          onClose={() => { if (!busy) setShowLossModal(false); }}>
          <form className="cycle-settings-form loss-totals-form" onSubmit={saveLoss}>
            <label className="cycle-settings-field"><span>Total susut siklus (kg)</span>
              <GroupedNumberInput placeholder="Contoh: 100 kg" fractionDigits={3} allowZero value={lossDraft.shrinkage}
                onChange={(shrinkage) => setLossDraft((current) => ({ ...current, shrinkage }))} />
            </label>
            <label className="cycle-settings-field"><span>Total ayam mati / tidak layak jual (kg)</span>
              <GroupedNumberInput placeholder="Contoh: 100 kg" fractionDigits={3} allowZero value={lossDraft.mortality}
                onChange={(mortality) => setLossDraft((current) => ({ ...current, mortality }))} />
            </label>
            <div className="date-editor-actions">
              <button className="button date-editor-cancel" type="button" onClick={() => setShowLossModal(false)} disabled={busy}>Batal</button>
              <button className="button button-green" type="submit" disabled={busy || storageLoading || Boolean(storageError)}>Simpan</button>
            </div>
          </form>
        </Modal>
      )}
      {dateDraft !== null && (
        <Modal title="Edit Tanggal" variant="date-editor" onClose={() => { if (!busy) closeDateEditor(); }}>
          <form onSubmit={saveDate}>
            <label className="date-editor-field"><span>Tanggal pencatatan</span>
              <input type="date" value={dateDraft} onChange={(event) => setDateDraft(event.target.value)} autoFocus required />
            </label>
            <div className="date-editor-actions">
              <button className="button date-editor-cancel" type="button" onClick={closeDateEditor} disabled={busy}>Batal</button>
              <button className="button button-green" type="submit" disabled={busy}>Simpan</button>
            </div>
          </form>
        </Modal>
      )}
      {showCycleModal && (
        <Modal title="Pengaturan Siklus" variant="cycle-settings" onClose={() => { if (!busy) setShowCycleModal(false); }}>
          <form className="cycle-settings-form" onSubmit={saveCycle}>
            <label className="cycle-settings-field" htmlFor="cycle-start-date">Tanggal mulai siklus</label>
            <div className="cycle-settings-date">
              <input id="cycle-start-date" type="date" value={cycleDraft.startedAt}
                onChange={(event) => setCycleDraft((current) => ({ ...current, startedAt: event.target.value }))} autoFocus required />
            </div>

            <label className="cycle-settings-field"><span>Stok awal ayam (ekor)</span>
              <GroupedNumberInput placeholder="Contoh: 1.000" value={cycleDraft.totalBirds} onChange={(totalBirds) => setCycleDraft((current) => ({ ...current, totalBirds }))} />
            </label>
            <label className="cycle-settings-field"><span>Total pembelian ayam (Rp)</span>
              <GroupedNumberInput fractionDigits={2} placeholder="Contoh: 35.000.000" value={cycleDraft.totalCapital} onChange={(totalCapital) => setCycleDraft((current) => ({ ...current, totalCapital }))} />
            </label>

            <dl className="cycle-settings-summary" aria-live="polite">
              <div><dt>{keepRecordedWeight ? "Berat stok tersimpan" : `Konversi stok (1 ekor = ${kgPerEkor.toLocaleString("id-ID", { minimumFractionDigits: 3, maximumFractionDigits: 3 })} kg)`}</dt><dd>{formatKg(draftStockKg, 3)}</dd></div>
              <div><dt>Harga beli rata-rata (otomatis)</dt><dd>{formatRupiah(draftBuyPrice)}/kg</dd></div>
            </dl>
            <p className="cycle-settings-note"><Info size={15} aria-hidden="true" /><span>Harga jual tidak perlu diisi — otomatis mengikuti <strong>Price List</strong> sesuai berat ayam pada setiap pesanan.</span></p>

            <div className="date-editor-actions">
              <button className="button date-editor-cancel" type="button" disabled={busy} onClick={() => setShowCycleModal(false)}>Batal</button>
              <button className="button button-green" type="submit" disabled={busy || storageLoading || Boolean(storageError)}>Simpan</button>
            </div>
          </form>
        </Modal>
      )}
      {(storageLoading || busy) && <div className="loading-indicator" role="status"><span className="spinner" />{predictionLoading ? "Memperbarui estimasi..." : storageLoading ? "Memuat pencatatan..." : "Menyimpan pencatatan..."}</div>}
    </div>
  );
}

function LineChartPanel({ title, subtitle, data, valueKey, label, format }) {
  const plot = useRef(null);
  const [width, setWidth] = useState(320);
  const [selection, setSelection] = useState(null);
  const selectedDay = selection?.day;
  useLayoutEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(1, entry.contentRect.width)));
    observer.observe(plot.current);
    return () => observer.disconnect();
  }, []);

  const height = 142;
  const left = 58;
  const right = Math.max(left, width - 24);
  const top = 12;
  const bottom = height - 23;
  const points = data.filter((item) => item[valueKey] !== null);
  const max = Math.max(1, ...points.map((item) => item[valueKey])) * 1.15;
  const x = (day) => left + (day - 1) * (right - left) / 2;
  const y = (value) => bottom - value / max * (bottom - top);
  const path = points.map((item, index) =>
    `${item.day === points[index - 1]?.day + 1 ? "L" : "M"}${x(item.day)},${y(item[valueKey])}`
  ).join(" ");
  const current = points.find((item) => item.day === selectedDay);
  const latest = points.at(-1);
  const axisFormat = new Intl.NumberFormat("id-ID", { notation: "compact", maximumFractionDigits: 1 });

  function selectPoint(event) {
    const positions = points.map((point) => ({ day: point.day, x: x(point.day), y: y(point[valueKey]) }));
    const point = nearestChartPoint(event, positions);
    setSelection(point ? { day: point.day, pointer: { x: event.clientX, y: event.clientY } } : null);
  }

  return <section className="panel chart-panel">
    <div className="chart-heading"><div><h3>{title}</h3><p>{subtitle}</p></div><div className="chart-legend"><span><i className="legend-dot green" />{label}</span></div></div>
    <div className="chart-canvas active-chart-canvas" ref={plot}>
      <svg viewBox={`0 0 ${width} ${height}`} role="group" aria-label={title}
        onPointerMove={(event) => { if (event.pointerType === "mouse") selectPoint(event); }}
        onPointerLeave={(event) => { if (event.pointerType === "mouse") setSelection(null); }}
        onClick={selectPoint} onKeyDown={(event) => { if (event.key === "Escape") setSelection(null); }}>
        {[0, 1, 2, 3].map((index) => {
          const tick = max * index / 3;
          return <g key={index}>
            <line className="chart-grid-line" x1={left} x2={right} y1={y(tick)} y2={y(tick)} />
            {latest && <text className="chart-axis-label" x="0" y={y(tick)} dy=".35em">{valueKey === "revenue" ? `Rp ${axisFormat.format(tick)}` : `${axisFormat.format(tick)} kg`}</text>}
          </g>;
        })}
        {latest && <path d={path} className="chart-line green-line" />}
        {points.map((item) => {
          const description = `Hari ${item.day}: ${format(item[valueKey])}`;
          return <circle key={item.day} className="chart-point green-point" cx={x(item.day)} cy={y(item[valueKey])} r={selectedDay === item.day ? 6 : 4}
            tabIndex={0} aria-label={description} onFocus={() => setSelection({ day: item.day })}
            onBlur={() => setSelection(null)} />;
        })}
        {data.map(({ day }) => <text key={day} className="chart-axis-label" x={x(day)} y={height - 4} textAnchor="middle">Hari {day}</text>)}
      </svg>
      {current && <ChartTooltip heading={`Hari ${current.day}`} source="Pencatatan aplikasi"
        label={label} value={current[valueKey]} format={format}
        x={x(current.day)} y={y(current[valueKey])} pointer={selection.pointer} />}
      {!latest && <div className="active-chart-empty"><ChartEmpty /></div>}
    </div>
    {latest && <div className="chart-latest"><span>{current ? `Hari ${current.day}` : "Data terbaru"}</span><strong>{format((current ?? latest)[valueKey])}</strong></div>}
  </section>;
}

function StockChartPanel({ title, subtitle, data }) {
  const [selection, setSelection] = useState(null);
  const selectedDay = selection?.day;
  const hasData = data.some((item) => item.stock_kg !== null);
  const current = data.find((item) => item.day === selectedDay && item.stock_kg !== null);
  const max = Math.max(1, ...data.flatMap((item) => [item.stock_kg ?? 0, item.loss_kg ?? 0]));
  const describe = (item) => `Hari ${item.day}: stok ${formatKg(item.stock_kg, 3)}, ${item.loss_kg === null ? "susut/mati belum dicatat" : `susut/mati ${formatKg(item.loss_kg, 3)}`}`;
  function selectBar(event, day) {
    const pointer = event.type === "focus" || (event.type === "click" && event.detail === 0)
      ? undefined : { x: event.clientX, y: event.clientY };
    let anchorElement = event.currentTarget.firstElementChild;
    if (pointer) {
      let nearest = Infinity;
      for (const bar of event.currentTarget.children) {
        const rect = bar.getBoundingClientRect();
        const distance = Math.hypot(
          Math.max(rect.left - pointer.x, pointer.x - rect.right, 0),
          Math.max(rect.top - pointer.y, pointer.y - rect.bottom, 0),
        );
        if (distance < nearest) {
          nearest = distance;
          anchorElement = bar;
        }
      }
    }
    setSelection({ day, key: anchorElement.dataset.indicator, anchorElement, pointer });
  }
  return <section className="panel chart-panel">
    <div className="chart-heading"><div><h3>{title}</h3><p>{subtitle}</p></div><div className="chart-legend"><span><i className="legend-dot blue" />Stok</span><span><i className="legend-dot amber" />Penyesuaian</span></div></div>
    <div className="stock-chart">
      <div className="stock-bars">{data.map((item) => item.stock_kg === null
        ? <div className="stock-bar-column" key={item.day} aria-hidden="true" />
        : <button type="button" className="stock-bar-column" key={item.day} aria-label={describe(item)}
            onPointerMove={(event) => { if (event.pointerType === "mouse") selectBar(event, item.day); }}
            onPointerLeave={(event) => { if (event.pointerType === "mouse") setSelection(null); }}
            onFocus={(event) => selectBar(event, item.day)} onBlur={() => setSelection(null)} onClick={(event) => selectBar(event, item.day)}
            onKeyDown={(event) => { if (event.key === "Escape") setSelection(null); }}>
            <span className="stock-bar-value" data-indicator="stock_kg" data-highlighted={selectedDay === item.day && selection.key === "stock_kg"}
              style={{ height: `${item.stock_kg / max * 100}%` }} />
            {item.loss_kg !== null && <span className="loss-bar-value" data-indicator="loss_kg" data-highlighted={selectedDay === item.day && selection.key === "loss_kg"}
              style={{ height: `${item.loss_kg / max * 100}%` }} />}
          </button>)}
        {!hasData && <div className="active-chart-empty"><ChartEmpty /></div>}
        {current && Number.isFinite(current[selection.key]) && <ChartTooltip heading={`Hari ${current.day}`} source="Pencatatan aplikasi"
          label={selection.key === "stock_kg" ? "Stok" : "Susut & mati"} value={current[selection.key]}
          format={(value) => formatKg(value, 3)}
          anchorElement={selection.anchorElement} pointer={selection.pointer} />}
      </div>
      <div className="stock-axis-labels">{data.map(({ day }) => <span key={day}>Hari {day}</span>)}</div>
    </div>
    {current && <div className="chart-latest"><span>{describe(current)}</span></div>}
  </section>;
}

function ChartEmpty() {
  return <div className="chart-empty"><BarChart3 size={22} /><span>Data analisis belum tersedia.</span></div>;
}

function StatusCard({ icon: Icon, label, value, detail, badge, tone = "", fitCurrency = false, predictionTone }) {
  const cardRef = useRef(null);
  const measureRef = useRef(null);
  const [fit, setFit] = useState({ wide: false, scale: 1 });
  const displayValue = fitCurrency ? value.replace(/^Rp /, "Rp\u00a0") : value;

  useLayoutEffect(() => {
    if (!fitCurrency) return;
    const card = cardRef.current;
    const measure = measureRef.current;
    const icon = card.querySelector(".record-icon");
    function resize() {
      const style = getComputedStyle(card);
      const innerWidth = card.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
      const columnWidth = innerWidth - icon.offsetWidth - parseFloat(style.columnGap);
      const textWidth = measure.getBoundingClientRect().width;
      if (innerWidth <= 0 || textWidth <= 0) return;
      const minimumScale = Math.min(1, 14 / parseFloat(getComputedStyle(measure).fontSize));
      const wide = columnWidth < textWidth * minimumScale + 1;
      const scale = Math.min(1, Math.max(0, ((wide ? innerWidth : columnWidth) - 1) / textWidth));
      setFit((current) => current.wide === wide && current.scale === scale ? current : { wide, scale });
    }
    const observer = new ResizeObserver(resize);
    observer.observe(card);
    observer.observe(measure);
    resize();
    return () => observer.disconnect();
  }, [displayValue, fitCurrency]);

  return <div ref={cardRef} className={`status-card ${tone}${fitCurrency ? " currency-card" : ""}${fitCurrency && fit.wide ? " currency-card-wide" : ""}`}
    data-prediction-tone={predictionTone}>
    <span className="record-icon"><Icon size={20} /></span>
    <div className="record-copy">
      <strong className="status-card-label">{label}</strong>
      <span className="status-card-value">
        {fitCurrency ? <>
          <span className="currency-card-amount" style={{ fontSize: `${fit.scale * 100}%` }}>{displayValue}</span>
          <span className="currency-card-probe" aria-hidden="true">
            <span className="currency-card-measure" ref={measureRef}>{displayValue}</span>
          </span>
        </> : displayValue}
      </span>
      {detail && <span className="status-card-detail">{detail}</span>}
    </div>
    {badge && <PredictionBadge prediction={{ status: badge }} />}
  </div>;
}

function StockStat({ icon: Icon, title, value }) {
  return <div className="stock-stat"><span className="stock-stat-icon"><Icon size={15} /></span><div><span>{title}</span><strong>{value}</strong></div></div>;
}

function PredictionBadge({ prediction }) {
  return <span className={`history-status ${prediction?.status === "Rugi" ? "loss" : prediction?.status === "Untung" ? "profit" : ""}`}>{prediction?.status ?? "Menunggu data"}</span>;
}

function EmptyTable({ onAdd }) {
  return <div className="empty-state table-empty"><span className="empty-icon"><Clock3 size={21} /></span><strong>Belum ada riwayat</strong><span>Data pesanan dan hasil prediksi akan muncul di sini.</span><button className="button button-outline compact-button" type="button" onClick={onAdd}>Input Pesanan</button></div>;
}

function Modal({ title, subtitle, onClose, children, headerAside, variant = "" }) {
  useEffect(() => {
    function onKeyDown(event) { if (event.key === "Escape") onClose(); }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);
  return <div className={`modal-backdrop ${variant ? `${variant}-backdrop` : ""}`} onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
    <section className={`modal ${variant}`} role="dialog" aria-modal="true" aria-labelledby="modal-title">
      <div className="modal-header"><div><h2 id="modal-title">{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{headerAside}{!variant && <IconButton label="Tutup" onClick={onClose}><X size={18} /></IconButton>}</div>
      <div className="modal-body">{children}</div>
    </section>
  </div>;
}

export default App;
