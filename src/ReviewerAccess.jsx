import { useEffect, useRef, useState } from "react";
import { Eye, EyeOff, LoaderCircle } from "lucide-react";
import apmLogo from "./assets/logo-angga-putra-mandiri-sidebar.png";
import { requestApi } from "./api";
import "./reviewer-access.css";

const ACTIVITY_INTERVAL = 15_000;
const ACTIVITY_EVENTS = ["pointerdown", "keydown", "wheel", "touchmove"];

function withSessionLock(task) {
  return navigator.locks ? navigator.locks.request("apm-access-cookie", task) : task();
}

export default function ReviewerAccess({ children }) {
  const [status, setStatus] = useState("checking");
  const [codeFocused, setCodeFocused] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [showCode, setShowCode] = useState(false);
  const [expiresAt, setExpiresAt] = useState(null);
  const [checkAttempt, setCheckAttempt] = useState(0);
  const [checkError, setCheckError] = useState("");
  const [logoutError, setLogoutError] = useState("");
  const [loggingOut, setLoggingOut] = useState(false);
  const lastRenewal = useRef(0);
  const activityRequest = useRef(null);

  useEffect(() => {
    let active = true;
    const lock = () => setStatus("locked");
    window.addEventListener("apm:reviewer-access-required", lock);
    requestApi("/access").then(
      ({ expiresIn }) => {
        if (!active) return;
        setExpiresAt(expiresIn == null ? null : Date.now() + expiresIn * 1000);
        setStatus("ready");
      },
      (failure) => {
        if (!active) return;
        if (failure.code === "demo_access_required") {
          setStatus("locked");
        } else {
          setCheckError(failure.message);
          setStatus("check-failed");
        }
      },
    );
    return () => {
      active = false;
      window.removeEventListener("apm:reviewer-access-required", lock);
    };
  }, [checkAttempt]);

  useEffect(() => {
    if (status !== "ready" || expiresAt === null || loggingOut) return;
    let active = true;
    let verifying = false;
    function updateSession({ expiresIn }) {
      if (active) setExpiresAt(expiresIn == null ? null : Date.now() + expiresIn * 1000);
    }
    function handleFailure(failure) {
      if (active && failure.code === "demo_access_required") setStatus("locked");
    }
    async function verifyExpired() {
      if (Date.now() < expiresAt || verifying || activityRequest.current) return;
      verifying = true;
      try {
        updateSession(await requestApi("/access"));
      } catch (failure) {
        handleFailure(failure);
      } finally {
        verifying = false;
      }
    }
    function recordActivity(event) {
      if (!event.isTrusted || document.visibilityState !== "visible" || verifying || activityRequest.current
        || Date.now() - lastRenewal.current < ACTIVITY_INTERVAL) return;
      lastRenewal.current = Date.now();
      activityRequest.current = withSessionLock(() => requestApi("/access/activity", { method: "POST" }));
      activityRequest.current.then(updateSession, handleFailure).finally(() => { activityRequest.current = null; });
    }
    const timer = window.setTimeout(verifyExpired, Math.max(0, expiresAt - Date.now()));
    window.addEventListener("focus", verifyExpired);
    window.addEventListener("online", verifyExpired);
    ACTIVITY_EVENTS.forEach((event) => window.addEventListener(event, recordActivity, { passive: true }));
    return () => {
      active = false;
      window.clearTimeout(timer);
      window.removeEventListener("focus", verifyExpired);
      window.removeEventListener("online", verifyExpired);
      ACTIVITY_EVENTS.forEach((event) => window.removeEventListener(event, recordActivity));
    };
  }, [status, expiresAt, loggingOut]);

  async function logout() {
    setLoggingOut(true);
    setLogoutError("");
    try {
      await activityRequest.current?.catch(() => {});
      await withSessionLock(() => requestApi("/access", { method: "DELETE" }));
      setExpiresAt(null);
      setStatus("locked");
    } catch (failure) {
      setLogoutError(failure.message);
    } finally {
      setLoggingOut(false);
    }
  }

  async function unlock(event) {
    event.preventDefault();
    const submitted = String(new FormData(event.currentTarget).get("access-code") ?? "").trim();
    if (busy || !submitted) return;
    setBusy(true);
    setError("");
    try {
      await requestApi("/access", { method: "POST", headers: { "X-APM-Demo-Key": submitted } });
      const { expiresIn } = await requestApi("/access");
      setExpiresAt(expiresIn == null ? null : Date.now() + expiresIn * 1000);
      lastRenewal.current = 0;
      setCodeFocused(false);
      setShowCode(false);
      setStatus("ready");
    } catch (failure) {
      if (failure.code === "demo_access_required") {
        setError("Kode akses tidak valid. Periksa kembali dan coba lagi.");
      } else if (failure.status === 429) {
        setError("Terlalu banyak percobaan kode akses. Coba lagi sebentar.");
      } else {
        setError(failure.message);
      }
    } finally {
      setBusy(false);
    }
  }

  if (status === "ready") return children({ onLogout: expiresAt === null ? undefined : logout, loggingOut, logoutError });
  if (status === "checking") return <p className="reviewer-access-status" role="status">Memuat aplikasi APM…</p>;
  if (status === "check-failed") return <div className="reviewer-access-status">
    <p role="alert">{checkError}</p>
    <button className="button button-outline" type="button" onClick={() => {
      setStatus("checking");
      setCheckAttempt((attempt) => attempt + 1);
    }}>Coba Lagi</button>
  </div>;

  return (
    <div className="reviewer-access">
      <main className="reviewer-access-card" aria-labelledby="reviewer-access-title">
        <img src={apmLogo} alt="Logo Angga Putra Mandiri" width="72" />
        <h1 id="reviewer-access-title">Selamat Datang</h1>
        <p>Masukkan kode akses untuk membuka aplikasi Angga Putra Mandiri.</p>
        <form onSubmit={unlock}>
          <input type="text" name="username" autoComplete="username" defaultValue="Kode Reviewer" style={{ display: "none" }} />
          <label htmlFor="reviewer-code">Kode Akses</label>
          <div className="reviewer-access-field">
            <input id="reviewer-code" name="access-code" type={showCode ? "text" : "password"}
              placeholder="Masukkan kode akses" autoComplete="current-password" required
              readOnly={!codeFocused} onFocus={() => setCodeFocused(true)}
              aria-describedby={error ? "reviewer-access-error" : undefined} />
            <button className="reviewer-access-visibility" type="button"
              aria-label={showCode ? "Sembunyikan kode akses" : "Tampilkan kode akses"}
              aria-controls="reviewer-code" onClick={() => setShowCode(!showCode)}>
              {showCode ? <EyeOff size={20} aria-hidden="true" /> : <Eye size={20} aria-hidden="true" />}
            </button>
          </div>
          <button className="reviewer-access-submit button button-green" type="submit"
            aria-busy={busy} disabled={busy}>
            Buka
            {busy && <LoaderCircle className="reviewer-access-spinner" size={18} aria-hidden="true" />}
          </button>
          <div className="reviewer-access-feedback">
            {error && <p id="reviewer-access-error" role="alert">{error}</p>}
          </div>
        </form>
      </main>
      <footer>© 2026 Angga Putra Mandiri</footer>
    </div>
  );
}
