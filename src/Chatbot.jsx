import { useEffect, useRef, useState } from "react";
import { Bot, CalendarDays, ChevronRight, Info, Menu, RotateCcw, Send, Sparkles, Trash2, UserRound } from "lucide-react";
import { requestApi } from "./api";
import "./chatbot.css";

const MAX_MESSAGES = 8;
const SUGGESTIONS = [
  "Bagaimana kondisi usaha saya hari ini?",
  "Apakah saya diprediksi untung di akhir siklus?",
  "Apa yang harus saya lakukan jika stok menumpuk?",
  "Berapa rekomendasi pembelian untuk siklus berikutnya?",
  "Rangkum hasil siklus 01 untuk saya.",
];

function requestMessages(messages) {
  const recent = messages.slice(-MAX_MESSAGES);
  return recent[0]?.role === "user" ? recent : recent.slice(1);
}

function tableCells(line) {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());
}

function isTableSeparator(line) {
  const cells = tableCells(line);
  return cells.length > 0 && cells.every((cell) => /^:?-{3,}:?$/.test(cell));
}

function renderFormattedMessage(text) {
  const lines = String(text ?? "").split(/\r?\n/);
  const blocks = [];
  let paragraph = [];
  let index = 0;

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
      const items = [];
      while (index < lines.length) {
        const itemMatch = lines[index].match(/^\s*(?:([-*+])|(\d+)[.)])\s+(.+)$/);
        if (!itemMatch || (itemMatch[2] !== undefined) !== ordered) break;
        items.push(itemMatch[3]);
        index += 1;
      }
      blocks.push({ type: "list", ordered, items });
      continue;
    }

    const headingMatch = line.match(/^#{1,3}\s+(.+)$/);
    if (headingMatch) {
      flushParagraph();
      blocks.push({ type: "heading", text: headingMatch[1] });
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

  return blocks.map((block, blockIndex) => {
    if (block.type === "heading") {
      return <h4 key={blockIndex}>{block.text}</h4>;
    }
    if (block.type === "list") {
      const List = block.ordered ? "ol" : "ul";
      return (
        <List className="apm-chatbot__list" key={blockIndex}>
          {block.items.map((item, itemIndex) => <li key={itemIndex}>{item}</li>)}
        </List>
      );
    }
    if (block.type === "table") {
      return (
        <div className="apm-chatbot__table-wrap" key={blockIndex}>
          <table className="apm-chatbot__table">
            <thead>
              <tr>{block.headers.map((cell, cellIndex) => <th key={cellIndex}>{cell}</th>)}</tr>
            </thead>
            <tbody>
              {block.rows.map((row, rowIndex) => (
                <tr key={rowIndex}>
                  {block.headers.map((_header, cellIndex) => (
                    <td key={cellIndex}>{row[cellIndex] ?? ""}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    }
    return <p key={blockIndex}>{block.lines.join("\n")}</p>;
  });
}

export default function Chatbot({ hidden, onOpenMenu, cycleName, cycleDay }) {
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const messagesContainerRef = useRef(null);

  useEffect(() => {
    if (messagesContainerRef.current) {
      messagesContainerRef.current.scrollTop = messagesContainerRef.current.scrollHeight;
    }
  }, [messages, busy, error]);

  function startNewConversation() {
    setMessages([]);
    setDraft("");
    setError("");
  }

  async function sendMessage(event) {
    event.preventDefault();
    const text = draft.trim();
    if (!text || busy) return;

    const pending = requestMessages([...messages, { role: "user", text }]);
    setMessages(pending);
    setDraft("");
    setError("");
    setBusy(true);
    try {
      const result = await requestApi("/chat", {
        method: "POST",
        body: { messages: pending },
      });
      if (result?.success !== true || typeof result.reply !== "string") {
        throw new Error(result?.error?.message || "Chatbot tidak dapat memberikan jawaban. Coba lagi.");
      }
      setMessages((current) => [...current, { role: "model", text: result.reply }].slice(-MAX_MESSAGES));
    } catch (requestError) {
      setMessages((current) => current.slice(0, -1));
      setDraft(text);
      setError(requestError instanceof Error ? requestError.message : "Pesan gagal dikirim. Coba lagi.");
    } finally {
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
            <p>Asisten AI yang membantu menganalisis pencatatan dan menjawab pertanyaan usaha Anda.</p>
          </div>
        </div>
        <div className="apm-chatbot-page__cycle">
          <CalendarDays size={16} aria-hidden="true" />
          <span>{cycleName} · {cycleDay > 0 ? `Hari ${cycleDay}` : "Belum dimulai"}</span>
        </div>
      </header>

      <div className="apm-chatbot-page__layout">
        <aside className="apm-chatbot-page__suggestions" aria-label="Contoh pertanyaan">
          <div className="apm-chatbot-page__suggestion-heading">
            <Info size={19} aria-hidden="true" />
            <h2>Contoh Pertanyaan</h2>
          </div>
          <p>Pilih pertanyaan untuk mengisi kolom chat. Anda juga bisa menulis pertanyaan sendiri.</p>
          <div className="apm-chatbot-page__suggestion-list">
            {SUGGESTIONS.map((suggestion) => (
              <button
                type="button"
                className="apm-chatbot-page__suggestion"
                key={suggestion}
                onClick={() => setDraft(suggestion)}
                disabled={busy}
              >
                <span>{suggestion}</span>
                <ChevronRight size={17} aria-hidden="true" />
              </button>
            ))}
          </div>
        </aside>

        <section className="apm-chatbot-page__conversation" aria-label="Percakapan dengan AI Business Advisor">
          <header className="apm-chatbot-page__conversation-header">
            <div className="apm-chatbot-page__notice">
              <Info size={15} aria-hidden="true" />
              <span>Jawaban bergantung pada data yang tersedia. Prediksi bukan data aktual.</span>
            </div>
            <button
              type="button"
              className="apm-chatbot-page__clear"
              onClick={startNewConversation}
              disabled={busy || messages.length === 0}
            >
              <Trash2 size={14} aria-hidden="true" />
              <span>Hapus Percakapan</span>
            </button>
          </header>

          <div className="apm-chatbot-page__messages" aria-live="polite" ref={messagesContainerRef}>
            {messages.length === 0 && (
              <div className="apm-chatbot-page__empty">
                <span className="apm-chatbot-page__empty-icon"><Bot size={23} aria-hidden="true" /></span>
                <strong>Mulai percakapan</strong>
                <p>Pilih salah satu contoh atau tulis pertanyaan tentang usaha Anda.</p>
              </div>
            )}
            {messages.map((message, index) => (
              <div className={`apm-chatbot__message apm-chatbot__message--${message.role}`} key={`${index}-${message.role}`}>
                {message.role === "model" && <span className="apm-chatbot-page__avatar"><Bot size={16} aria-hidden="true" /></span>}
                <div className="apm-chatbot__message-content">{renderFormattedMessage(message.text)}</div>
                {message.role === "user" && <span className="apm-chatbot-page__avatar"><UserRound size={16} aria-hidden="true" /></span>}
              </div>
            ))}
            {busy && <p className="apm-chatbot-page__status" role="status">Menyiapkan jawaban…</p>}
            {error && <p className="apm-chatbot-page__error" role="alert">{error}</p>}
          </div>

          <form className="apm-chatbot-page__form" onSubmit={sendMessage}>
            <textarea
              aria-label="Pesan untuk chatbot"
              maxLength={2000}
              placeholder="Tanyakan sesuatu tentang usaha Anda…"
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              disabled={busy}
              rows={2}
            />
            <button type="submit" aria-label="Kirim pesan" disabled={busy || !draft.trim()}>
              <Send size={17} />
            </button>
          </form>
        </section>
      </div>
    </section>
  );
}
