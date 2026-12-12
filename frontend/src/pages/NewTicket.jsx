import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { PRIORITIES, CATEGORIES, ticketId } from "../constants.js";

export default function NewTicket() {
  const { user, isAgent } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    title: "",
    description: "",
    customerName: isAgent ? "" : user.name,
    customerEmail: isAgent ? "" : user.email,
    priority: "Medium",
    category: "General",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const t = await api.createTicket(form);
      navigate(`/tickets/${ticketId(t)}`);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <>
      <div className="page-head"><h1>New ticket</h1></div>
      <form className="card form" onSubmit={submit}>
        <label>
          Title
          <input value={form.title} onChange={set("title")} maxLength={120} required placeholder="Short summary of the problem" />
        </label>
        <label>
          Description
          <textarea rows={6} value={form.description} onChange={set("description")} required placeholder="What happened, and what did you expect?" />
        </label>
        <div className="grid2">
          <label>
            Customer name
            <input value={form.customerName} onChange={set("customerName")} required readOnly={!isAgent} />
          </label>
          <label>
            Customer email
            <input type="email" value={form.customerEmail} onChange={set("customerEmail")} required readOnly={!isAgent} />
          </label>
          <label>
            Priority
            <select value={form.priority} onChange={set("priority")}>
              {PRIORITIES.map((p) => <option key={p}>{p}</option>)}
            </select>
          </label>
          <label>
            Category
            <select value={form.category} onChange={set("category")}>
              {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
            </select>
          </label>
        </div>
        {error && <div className="error" role="alert">{error}</div>}
        <div className="actions">
          <Link to="/" className="btn ghost">Cancel</Link>
          <button className="btn primary" disabled={busy}>{busy ? "Creating…" : "Create ticket"}</button>
        </div>
      </form>
    </>
  );
}
