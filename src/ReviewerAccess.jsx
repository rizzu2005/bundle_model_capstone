import { useEffect, useState } from "react";
import apmLogo from "./assets/logo-angga-putra-mandiri-sidebar.png";
import { requestApi, setReviewerCode } from "./api";
import "./reviewer-access.css";

export default function ReviewerAccess({ children }) {
  const [status, setStatus] = useState("checking");
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    const lock = () => setStatus("locked");
    window.addEventListener("apm:reviewer-access-required", lock);
    requestApi("/access").then(
      () => { if (active) setStatus("ready"); },
      (failure) => {
        if (active) setStatus(failure.code === "demo_access_required" ? "locked" : "ready");
      },
    );
    return () => {
      active = false;
      window.removeEventListener("apm:reviewer-access-required", lock);
    };
  }, []);

  async function unlock(event) {
    event.preventDefault();
    if (busy || !code.trim()) return;
    setBusy(true);
    setError("");
    const submitted = code.trim();
    try {
      await requestApi("/access", { headers: { "X-APM-Demo-Key": submitted } });
      setReviewerCode(submitted);
      setCode("");
      setStatus("ready");
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  if (status === "ready") return children;
  if (status === "checking") return <p className="reviewer-access-status" role="status">Memuat aplikasi APM…</p>;

  return (
    <div className="modal-backdrop reviewer-access">
      <section className="reviewer-access-card" role="dialog" aria-modal="true" aria-labelledby="reviewer-access-title">
        <img src={apmLogo} alt="Logo Angga Putra Mandiri" width="72" />
        <h1 id="reviewer-access-title">Akses Demo APM</h1>
        <p>Masukkan kode reviewer untuk membuka aplikasi.</p>
        <form onSubmit={unlock}>
          <label htmlFor="reviewer-code">Kode reviewer</label>
          <input id="reviewer-code" type="password" autoComplete="off" autoFocus required
            value={code} onChange={(event) => setCode(event.target.value)}
            aria-describedby={error ? "reviewer-access-error" : undefined} />
          {error && <p id="reviewer-access-error" role="alert">{error}</p>}
          <button className="button button-green" type="submit" disabled={busy || !code.trim()}>
            {busy ? "Memeriksa…" : "Buka Demo"}
          </button>
        </form>
      </section>
    </div>
  );
}
