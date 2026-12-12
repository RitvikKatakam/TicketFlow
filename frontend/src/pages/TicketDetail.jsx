import { useCallback, useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { PriorityBadge } from "../components/Badges.jsx";
import { STATUSES, PRIORITIES, fmtDate } from "../constants.js";

function Stepper({ current }) {
  const idx = STATUSES.indexOf(current);
  return (
    <ol className="stepper" aria-label="Ticket progress">
      {STATUSES.map((s, i) => (
        <li key={s} className={i < idx ? "done" : i === idx ? "now" : ""} aria-current={i === idx ? "step" : undefined}>
          {s}
        </li>
      ))}
    </ol>
  );
}

export default function TicketDetail() {
  const { id } = useParams();
  const { isAgent } = useAuth();
  const [ticket, setTicket] = useState(null);
  const [agents, setAgents] = useState([]);
  const [comment, setComment] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const load = useCallback(() => api.getTicket(id).then(setTicket).catch((e) => setError(e.message)), [id]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { if (isAgent) api.agents().then(setAgents).catch(() => {}); }, [isAgent]);

  const update = async (fields) => {
    setSaving(true);
    setError("");
    try {
      await api.updateTicket(id, fields);
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const postComment = async (e) => {
    e.preventDefault();
    if (!comment.trim()) return;
    setSaving(true);
    try {
      await api.addComment(id, comment.trim());
      setComment("");
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (!ticket) return error ? <div className="error" role="alert">{error}</div> : <p className="muted">Loading ticket…</p>;

  const assigneeId = ticket.assignedTo?.id ?? ticket.assignedTo?._id ?? "";

  return (
    <>
      <p><Link to="/" className="back">Back to tickets</Link></p>
      <div className="page-head">
        <h1>{ticket.title}</h1>
        <PriorityBadge value={ticket.priority} />
      </div>

      <Stepper current={ticket.status} />
      {error && <div className="error" role="alert">{error}</div>}

      <div className="detail-grid">
        <section className="card">
          <h2>Description</h2>
          <p className="desc">{ticket.description}</p>

          <h2>Comments</h2>
          {(ticket.comments || []).length === 0 && <p className="muted">No comments yet.</p>}
          <ul className="feed">
            {(ticket.comments || []).map((c, i) => (
              <li key={c.id ?? c._id ?? i}>
                <div className="feed-meta"><b>{c.author?.name || c.authorName || "Unknown"}</b><span>{fmtDate(c.createdAt)}</span></div>
                <p>{c.body}</p>
              </li>
            ))}
          </ul>
          <form onSubmit={postComment} className="comment-form">
            <textarea rows={3} value={comment} onChange={(e) => setComment(e.target.value)} placeholder="Add a comment" />
            <button className="btn primary" disabled={saving || !comment.trim()}>Add comment</button>
          </form>
        </section>

        <aside className="side">
          <div className="card">
            <h2>Details</h2>
            <dl>
              <dt>Customer</dt><dd>{ticket.customerName}<div className="muted small">{ticket.customerEmail}</div></dd>
              <dt>Category</dt><dd>{ticket.category}</dd>
              <dt>Created</dt><dd>{fmtDate(ticket.createdAt)}</dd>
              <dt>Assigned to</dt><dd>{ticket.assignedTo?.name || <span className="muted">Unassigned</span>}</dd>
            </dl>
          </div>

          {isAgent && (
            <div className="card">
              <h2>Manage</h2>
              <label>
                Status
                <select value={ticket.status} disabled={saving} onChange={(e) => update({ status: e.target.value })}>
                  {STATUSES.map((s) => <option key={s}>{s}</option>)}
                </select>
              </label>
              <label>
                Priority
                <select value={ticket.priority} disabled={saving} onChange={(e) => update({ priority: e.target.value })}>
                  {PRIORITIES.map((s) => <option key={s}>{s}</option>)}
                </select>
              </label>
              <label>
                Assignee
                <select value={assigneeId} disabled={saving} onChange={(e) => update({ assignedTo: e.target.value || null })}>
                  <option value="">Unassigned</option>
                  {agents.map((a) => <option key={a.id ?? a._id} value={a.id ?? a._id}>{a.name}</option>)}
                </select>
              </label>
            </div>
          )}

          <div className="card">
            <h2>History</h2>
            {(ticket.history || []).length === 0 && <p className="muted">No changes yet.</p>}
            <ul className="feed compact">
              {(ticket.history || []).map((h, i) => (
                <li key={h.id ?? h._id ?? i}>
                  <div><b>{h.by?.name || h.byName || "Someone"}</b> changed {h.field || "status"} from {h.from || "none"} to {h.to || "none"}</div>
                  <span className="muted small">{fmtDate(h.at || h.createdAt)}</span>
                </li>
              ))}
            </ul>
          </div>
        </aside>
      </div>
    </>
  );
}
