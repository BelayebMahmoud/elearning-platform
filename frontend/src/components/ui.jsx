import { useEffect, useId, useRef } from "react";
import { Link } from "react-router-dom";

export function Spinner({ full }) {
  return <div className={`spinner${full ? " full" : ""}`} role="progressbar" aria-label="Loading" />;
}

export function PageHead({ title, intro, crumbs, actions }) {
  return (
    <header className="page-head">
      <div>
        {crumbs && (
          <nav className="crumbs" aria-label="Breadcrumb">
            {crumbs.map(([label, to], i) => (
              <span key={to || label}>
                {i > 0 && " / "}
                {to ? <Link to={to}>{label}</Link> : label}
              </span>
            ))}
          </nav>
        )}
        <h1>{title}</h1>
        {intro && <p>{intro}</p>}
      </div>
      {actions && <div className="row">{actions}</div>}
    </header>
  );
}

export function SectionHead({ title, link }) {
  return (
    <div className="section-head">
      <h2>{title}</h2>
      {link && <Link to={link[1]}>{link[0]}</Link>}
    </div>
  );
}

export function Stats({ items }) {
  return (
    <dl className="stats">
      {items.map(([label, value]) => (
        <div className="stat" key={label}>
          <dd className="stat-value" style={{ margin: 0 }}>
            {value ?? "—"}
          </dd>
          <dt className="stat-label">{label}</dt>
        </div>
      ))}
    </dl>
  );
}

/** Highlighter stroke behind text, length = progress. */
export function Highlight({ progress = 0, children }) {
  return (
    <span className="hl" style={{ "--p": `${Math.min(100, Math.max(0, progress))}%` }}>
      {children}
    </span>
  );
}

export function Meter({ value = 0, label }) {
  const v = Math.round(Math.min(100, Math.max(0, Number(value) || 0)));
  return (
    <div className="meter">
      <div className="meter-track" role="progressbar" aria-valuenow={v} aria-valuemin={0} aria-valuemax={100}
        aria-label={label || "Progress"}>
        <div className={`meter-fill${v >= 100 ? " done" : ""}`} style={{ width: `${v}%` }} />
      </div>
      <span>{v}%</span>
    </div>
  );
}

const BADGE_KIND = {
  PRESENT: "ok", RESOLVED: "ok", COMPLETE: "ok", ACTIVE: "warn", OPEN: "warn", IN_PROGRESS: "pen",
  ABSENT: "bad", REJECTED: "bad", PENDING: "", ENDED: "", HIGH: "bad", READ: "pen", DOWNLOAD: "pen",
};

export function Badge({ children, kind }) {
  const k = kind ?? BADGE_KIND[children] ?? "";
  return <span className={`badge ${k}`}>{typeof children === "string" ? pretty(children) : children}</span>;
}

const ACRONYMS = { PDF: "PDF" };
export const pretty = (s) => (s ? ACRONYMS[s] ?? s.charAt(0) + s.slice(1).toLowerCase().replaceAll("_", " ") : s);

export function Empty({ children, action }) {
  return (
    <div className="empty">
      <p>{children}</p>
      {action}
    </div>
  );
}

export function Field({ label, hint, children }) {
  const id = useId();
  const child = typeof children === "function" ? children(id) : children;
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {typeof children === "function" ? child : <div id={id}>{child}</div>}
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

export function Tabs({ tabs, value, onChange }) {
  return (
    <div className="tabs" role="tablist">
      {tabs.map(([key, label]) => (
        <button key={key} role="tab" aria-selected={value === key} onClick={() => onChange(key)} type="button">
          {label}
        </button>
      ))}
    </div>
  );
}

export function Modal({ title, onClose, children }) {
  const ref = useRef(null);
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    ref.current?.querySelector("input, textarea, select, button")?.focus();
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title} ref={ref}>
        <h2>{title}</h2>
        {children}
      </div>
    </div>
  );
}

const dateFmt = new Intl.DateTimeFormat(undefined, { day: "numeric", month: "short", year: "numeric" });
const dateTimeFmt = new Intl.DateTimeFormat(undefined, {
  day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
});
const rtf = new Intl.RelativeTimeFormat(undefined, { numeric: "auto" });

export const fmtDate = (d) => (d ? dateFmt.format(new Date(d)) : "—");
export const fmtDateTime = (d) => (d ? dateTimeFmt.format(new Date(d)) : "—");

export function fromNow(d) {
  const diff = (new Date(d) - Date.now()) / 1000;
  const units = [["day", 86400], ["hour", 3600], ["minute", 60]];
  for (const [unit, secs] of units) {
    if (Math.abs(diff) >= secs) return rtf.format(Math.round(diff / secs), unit);
  }
  return "just now";
}

export const score = (grade, max) => `${Number(grade).toFixed(Number(grade) % 1 ? 1 : 0)} / ${Number(max)}`;
