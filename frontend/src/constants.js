export const STATUSES = ["Open", "In Progress", "Awaiting Customer", "Resolved", "Closed"];
export const PRIORITIES = ["Low", "Medium", "High", "Urgent"];
export const CATEGORIES = ["Billing", "Technical", "Account", "General"];

export const slug = (s) => String(s || "").toLowerCase().replace(/\s+/g, "-");
export const ticketId = (t) => t.id ?? t._id;
export const fmtDate = (d) =>
  d ? new Date(d).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "—";
