import { useState } from "react";
import "./Chatbot.css";

const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

function Chatbot() {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [msgs, setMsgs] = useState([]);
  const [busy, setBusy] = useState(false);

  async function send(event) {
    event.preventDefault();
    const text = q.trim();
    if (!text || busy) return;

    const token = localStorage.getItem("access_token");
    if (!token) {
      setMsgs((messages) => [
        ...messages,
        { role: "assistant", text: "Please login to use the Claims Assistant." },
      ]);
      return;
    }

    setMsgs((messages) => [...messages, { role: "user", text }]);
    setQ("");
    setBusy(true);

    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ message: text }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === "string"
            ? data.detail
            : data?.detail?.message || "Unable to process your question."
        );
      }

      setMsgs((messages) => [
        ...messages,
        {
          role: "assistant",
          text: data.answer,
          claim: data.claim || null,
          meta: `Intent: ${data.intent} · Confidence: ${data.confidence}`,
        },
      ]);
    } catch (error) {
      setMsgs((messages) => [
        ...messages,
        {
          role: "assistant",
          text: error.message || "Unable to connect to the Claims Assistant.",
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      {open && (
        <section className="claimflow-chat-window" aria-label="ClaimFlow Claims Assistant">
          <header className="claimflow-chat-header">
            <div>
              <span className="claimflow-chat-brand">CLAIMFLOW</span>
              <h2>Claims Assistant</h2>
              <p>Rule-based + NLP</p>
            </div>
            <button
              type="button"
              className="claimflow-chat-close"
              onClick={() => setOpen(false)}
              aria-label="Close chatbot"
            >
              ×
            </button>
          </header>

          <div className="claimflow-chat-messages">
            {msgs.length === 0 && (
              <div className="claimflow-chat-empty">
                <strong>Hi! 👋</strong>
                <p>
                  Ask about your claim status, required documents, eligibility,
                  payment, or next steps.
                </p>
              </div>
            )}

            {msgs.map((message, index) => (
              <div className={`claimflow-chat-msg ${message.role}`} key={index}>
                <div className="chat-message-text">
                  {String(message.text || '').split("\n").map((line, lineIndex) => (
                    <span key={lineIndex}>
                      {line.replace(/\*\*/g, '')}
                      {lineIndex < String(message.text || '').split("\n").length - 1 && <br />}
                    </span>
                  ))}
                </div>
                {message.claim && (
                  <div className="chat-claim-card">
                    <div className="chat-claim-card-title">Claim information</div>
                    <strong>{message.claim.claim_id}</strong>
                    <div className="chat-claim-grid">
                      <span>Status <b>{String(message.claim.status || '—').replaceAll('_', ' ')}</b></span>
                      <span>Type <b>{message.claim.claim_type || '—'}</b></span>
                      <span>Amount <b>₹{message.claim.claimed_amount ?? '—'}</b></span>
                      <span>Hospital <b>{message.claim.hospital_name || '—'}</b></span>
                    </div>
                  </div>
                )}
                {message.meta && <small>{message.meta}</small>}
              </div>
            ))}

            {busy && (
              <div className="claimflow-chat-msg assistant">
                Checking claim information...
              </div>
            )}
          </div>

          <form className="claimflow-chat-composer" onSubmit={send}>
            <input
              value={q}
              onChange={(event) => setQ(event.target.value)}
              placeholder="Ask about your claim..."
              aria-label="Ask about your claim"
              maxLength={1000}
            />
            <button type="submit" disabled={busy || !q.trim()}>
              Send
            </button>
          </form>
        </section>
      )}

      <button
        type="button"
        className={`claimflow-chat-fab ${open ? "open" : ""}`}
        onClick={() => setOpen((value) => !value)}
        aria-label={open ? "Close Claims Assistant" : "Open Claims Assistant"}
        title="Claims Assistant"
      >
        {open ? "×" : "💬"}
      </button>
    </>
  );
}

export default Chatbot;
