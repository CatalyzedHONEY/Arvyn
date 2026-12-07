import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity, ArrowDownRight, ArrowLeft, ArrowRight, ArrowUpRight, Bell,
  BookOpenCheck, Check, CheckCheck, ChevronDown, ChevronRight, CircleHelp,
  ClipboardCheck, Clock3, Command, FileCheck2, FileSearch, Fingerprint,
  LayoutDashboard, LoaderCircle, Menu, MoreHorizontal, Plus, Search,
  ShieldCheck, Sparkles, X,
} from "lucide-react";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";
const NAV_ITEMS = [
  { id: "dashboard", label: "Overview", icon: LayoutDashboard, section: "WORKSPACE" },
  { id: "requirements", label: "Requirements", icon: BookOpenCheck, section: "WORKSPACE", badgeKey: "requirements" },
  { id: "checks", label: "Evidence checks", icon: FileCheck2, section: "WORKSPACE" },
  { id: "matching", label: "Find a requirement", icon: FileSearch, section: "TOOLS" },
  { id: "review", label: "Human review", icon: ClipboardCheck, section: "TOOLS", badgeKey: "reviews" },
];

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof payload.detail === "string" ? payload.detail : `Request failed (${response.status})`;
    throw new Error(detail);
  }
  return payload;
}

const dateLabel = (value) => {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat("en", { month: "short", day: "numeric", year: "numeric" }).format(date);
};
const statusLabel = (value = "pending") => value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
const statusTone = (value = "") => value === "supported" ? "good" : value === "requires_manual_review" ? "warn" : value === "insufficient_evidence" ? "bad" : "neutral";

function Brand({ compact = false }) {
  return <div className={`brand ${compact ? "brand-compact" : ""}`}><span className="brand-mark"><ShieldCheck size={19} strokeWidth={2.2} /></span><span className="brand-word">arvyn<span className="brand-dot">.</span></span>{!compact && <span className="brand-caption">COMPLIANCE WORKSPACE</span>}</div>;
}

function Badge({ children, tone = "neutral", dot = false }) {
  return <span className={`badge badge-${tone}`}>{dot && <i />}{children}</span>;
}

function PageHeading({ eyebrow, title, detail, action }) {
  return <div className="page-heading"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1>{detail && <p>{detail}</p>}</div>{action && <div className="heading-action">{action}</div>}</div>;
}

function EmptyState({ icon: Icon = Activity, title, detail, action }) {
  return <div className="empty-state"><span className="empty-icon"><Icon size={23} /></span><h3>{title}</h3><p>{detail}</p>{action}</div>;
}

function App() {
  const [page, setPage] = useState("dashboard");
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [requirements, setRequirements] = useState([]);
  const [checks, setChecks] = useState([]);
  const [reviews, setReviews] = useState({});
  const [apiState, setApiState] = useState("loading");
  const [loading, setLoading] = useState(true);
  const [globalError, setGlobalError] = useState("");
  const [toast, setToast] = useState("");
  const [showNewCheck, setShowNewCheck] = useState(false);

  const refresh = useCallback(async () => {
    setLoading(true);
    setGlobalError("");
    try {
      const [requirementData, checkData] = await Promise.all([
        request("/requirements"), request("/compliance-checks"),
      ]);
      setRequirements(requirementData.requirements || []);
      const nextChecks = checkData.compliance_checks || [];
      setChecks(nextChecks);
      setApiState("online");
      // Render the workspace once its primary data is ready; review-history
      // lookups are supplementary and should not hold the dashboard skeletons.
      setLoading(false);
      const histories = await Promise.all(nextChecks.map(async (check) => {
        try {
          const data = await request(`/compliance-checks/${check.id}/human-reviews`);
          return [check.id, data.human_reviews || []];
        } catch { return [check.id, []]; }
      }));
      setReviews(Object.fromEntries(histories));
    } catch (error) {
      setApiState("offline");
      setGlobalError(error.message || "The API is unavailable.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);
  useEffect(() => {
    if (!toast) return undefined;
    const timer = window.setTimeout(() => setToast(""), 3600);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const pendingChecks = useMemo(() => checks.filter((check) =>
    check.assessment_status === "requires_manual_review" && !(reviews[check.id] || []).length,
  ), [checks, reviews]);
  const navBadges = { requirements: requirements.length, reviews: pendingChecks.length };

  const navigate = (nextPage) => {
    setPage(nextPage);
    setMobileNavOpen(false);
  };

  async function createCheck(form) {
    const body = Object.fromEntries(new FormData(form));
    body.requirement_id = Number(body.requirement_id);
    try {
      await request("/compliance-checks", { method: "POST", body: JSON.stringify(body) });
      setShowNewCheck(false);
      setToast("Evidence check created");
      await refresh();
    } catch (error) { setToast(error.message); }
  }

  const selectedNav = NAV_ITEMS.find((item) => item.id === page);

  return <div className="app-shell">
    <aside className={`sidebar ${mobileNavOpen ? "sidebar-open" : ""}`}>
      <div className="sidebar-top"><Brand /><button className="icon-button mobile-close" onClick={() => setMobileNavOpen(false)} aria-label="Close menu"><X size={18} /></button></div>
      <button className="workspace-switcher"><span className="workspace-avatar">C</span><span className="workspace-text"><strong>Compli Graph</strong><small>Personal workspace</small></span><ChevronDown size={15} /></button>
      <div className="sidebar-nav">
        {NAV_ITEMS.map((item, index) => {
          const Icon = item.icon;
          const sectionChanged = index === 0 || NAV_ITEMS[index - 1].section !== item.section;
          return <div key={item.id}>
            {sectionChanged && <div className="nav-label">{item.section}</div>}
            <button className={`nav-item ${page === item.id ? "active" : ""}`} onClick={() => navigate(item.id)}>
              <Icon size={18} strokeWidth={1.8} /><span>{item.label}</span>
              {item.badgeKey && navBadges[item.badgeKey] > 0 && <b className="nav-count">{navBadges[item.badgeKey]}</b>}
            </button>
          </div>;
        })}
      </div>
      <div className="sidebar-bottom">
        <div className="sidebar-prompt"><div className="prompt-icon"><Sparkles size={15} /></div><strong>Human-led by design</strong><p>Arvyn keeps every decision with your review team.</p></div>
        <div className="profile-row"><span className="profile-avatar">A</span><span><strong>Arvyn workspace</strong><small>MVP · RBI KYC</small></span><MoreHorizontal size={18} /></div>
      </div>
    </aside>
    {mobileNavOpen && <button className="nav-scrim" aria-label="Close navigation" onClick={() => setMobileNavOpen(false)} />}

    <main className="main-area">
      <header className="topbar">
        <div className="topbar-left"><button className="icon-button mobile-menu" onClick={() => setMobileNavOpen(true)} aria-label="Open menu"><Menu size={19} /></button><div className="breadcrumb"><span>Workspace</span><ChevronRight size={14} /><strong>{selectedNav?.label}</strong></div></div>
        <div className="topbar-right"><div className="connection-pill"><i className={`connection-dot ${apiState}`} />{apiState === "loading" ? "Connecting" : apiState === "online" ? "API connected" : "API offline"}</div><button className="icon-button" aria-label="Help"><CircleHelp size={18} /></button><button className="icon-button notification-button" aria-label="Notifications"><Bell size={18} /><i /></button><span className="top-avatar">A</span></div>
      </header>

      <div className="content-wrap">
        {globalError && <div className="alert alert-error"><div><strong>Couldn’t reach Arvyn’s API</strong><span>{globalError}</span></div><button className="button button-subtle button-sm" onClick={refresh}><Activity size={15} /> Retry</button></div>}
        {page === "dashboard" && <Dashboard requirements={requirements} checks={checks} pending={pendingChecks} reviews={reviews} loading={loading} apiState={apiState} onNavigate={navigate} onNewCheck={() => setShowNewCheck(true)} />}
        {page === "requirements" && <RequirementsPage requirements={requirements} loading={loading} onCreate={() => setShowNewCheck(true)} />}
        {page === "checks" && <ChecksPage checks={checks} loading={loading} onCreate={() => setShowNewCheck(true)} />}
        {page === "matching" && <MatchingPage />}
        {page === "review" && <ReviewPage checks={checks} reviews={reviews} loading={loading} onRefresh={refresh} onToast={setToast} />}
        <footer className="app-footer"><span>Arvyn <b>·</b> Evidence-driven compliance</span><span><Fingerprint size={14} /> Human oversight is always required</span></footer>
      </div>
    </main>

    {showNewCheck && <NewCheckModal requirements={requirements} onClose={() => setShowNewCheck(false)} onSubmit={createCheck} />}
    {toast && <div className="toast"><Check size={16} />{toast}</div>}
  </div>;
}

function Dashboard({ requirements, checks, pending, reviews, loading, apiState, onNavigate, onNewCheck }) {
  const supported = checks.filter((check) => check.assessment_status === "supported").length;
  const reviewedCount = Object.values(reviews).filter((history) => history.length).length;
  const coverageRate = checks.length ? Math.round((reviewedCount / checks.length) * 100) : 0;
  const recentChecks = [...checks].sort((a, b) => new Date(b.created_at || 0) - new Date(a.created_at || 0)).slice(0, 5);

  return <>
    <div className="overview-top"><PageHeading eyebrow="Monday, your workspace at a glance" title="Good to see you." detail="Here’s what’s happening across your regulatory compliance workspace." action={<button className="button button-primary" onClick={onNewCheck}><Plus size={17} /> New evidence check</button>} /></div>

    <section className="stats-grid">
      <StatCard label="Regulatory requirements" value={loading ? "—" : requirements.length} note="Source-linked candidates" icon={BookOpenCheck} accent="mint" />
      <StatCard label="Evidence checks" value={loading ? "—" : checks.length} note="Across your workspace" icon={FileCheck2} accent="blue" />
      <StatCard label="Need human review" value={loading ? "—" : pending.length} note={pending.length ? "Waiting for a reviewer" : "Queue is clear"} icon={ClipboardCheck} accent="amber" emphasis={pending.length > 0} />
      <StatCard label="API connection" value={apiState === "loading" ? "Checking" : apiState === "online" ? "Healthy" : "Offline"} note={apiState === "online" ? "FastAPI is responding" : "Check service availability"} icon={Activity} accent="violet" />
    </section>

    <section className="dashboard-grid">
      <div className="panel review-panel">
        <div className="panel-heading"><div><div className="eyebrow">REVIEW QUEUE</div><h2>Needs your attention <span className="inline-count">{pending.length}</span></h2></div><button className="text-button" onClick={() => onNavigate("review")}>Open review queue <ArrowRight size={15} /></button></div>
        {loading ? <div className="skeleton-list"><i /><i /><i /></div> : pending.length ? <div className="queue-list">{pending.slice(0, 4).map((check) => <div className="queue-item" key={check.id}><span className="queue-mark"><Clock3 size={16} /></span><div className="queue-copy"><strong>{check.requirement_identifier || `Requirement #${check.requirement_id}`}</strong><p>{check.evidence_description || "Evidence description unavailable."}</p><small>Check #{check.id} <span>·</span> {dateLabel(check.created_at)}</small></div><button className="icon-button queue-open" aria-label={`Review check ${check.id}`} onClick={() => onNavigate("review")}><ArrowUpRight size={17} /></button></div>)}</div> : <EmptyState icon={CheckCheck} title="You’re all caught up" detail="There are no assessments waiting for a human review." />}
      </div>

      <div className="panel posture-panel">
        <div className="panel-heading"><div><div className="eyebrow">WORKSPACE PULSE</div><h2>Review coverage</h2></div><button className="icon-button" aria-label="More options"><MoreHorizontal size={18} /></button></div>
        <div className="coverage-content"><div className="ring-wrap"><div className="coverage-ring" style={{ "--coverage": `${coverageRate}%` }}><div><strong>{checks.length ? `${coverageRate}%` : "—"}</strong><small>reviewed</small></div></div></div><div className="coverage-legend"><div><i className="legend-green" /><span>Completed reviews</span><b>{reviewedCount}</b></div><div><i className="legend-amber" /><span>Awaiting review</span><b>{pending.length}</b></div><div><i className="legend-gray" /><span>Evidence checks</span><b>{checks.length}</b></div></div></div>
        <div className="panel-footnote"><ShieldCheck size={15} /> Review coverage reflects recorded human reviews, not legal compliance.</div>
      </div>
    </section>

    <section className="dashboard-grid lower-grid">
      <div className="panel activity-panel"><div className="panel-heading"><div><div className="eyebrow">LATEST ACTIVITY</div><h2>Evidence checks</h2></div><button className="text-button" onClick={() => onNavigate("checks")}>View all <ArrowRight size={15} /></button></div>
        {loading ? <div className="skeleton-list"><i /><i /><i /></div> : recentChecks.length ? <div className="table-scroll"><table><thead><tr><th>REQUIREMENT</th><th>EVIDENCE</th><th>STATUS</th><th>CREATED</th></tr></thead><tbody>{recentChecks.map((check) => <tr key={check.id}><td><strong>{check.requirement_identifier || `#${check.requirement_id}`}</strong><small>Check #{check.id}</small></td><td className="evidence-cell">{check.evidence_description}</td><td><Badge tone={statusTone(check.assessment_status)} dot>{statusLabel(check.assessment_status)}</Badge></td><td className="date-cell">{dateLabel(check.created_at)}</td></tr>)}</tbody></table></div> : <EmptyState icon={FileCheck2} title="No evidence checks yet" detail="Create a check to connect an evidence description to a requirement." action={<button className="button button-secondary button-sm" onClick={onNewCheck}><Plus size={15} /> Create check</button>} />}
      </div>
      <div className="panel source-panel"><div className="panel-heading"><div><div className="eyebrow">SOURCE REGISTER</div><h2>Active source</h2></div><Badge tone="good" dot>Loaded</Badge></div><div className="source-card"><span className="source-icon"><BookOpenCheck size={21} /></span><div><strong>RBI KYC Master Direction</strong><p>Reserve Bank of India · 2016</p></div><ArrowUpRight size={17} /></div><div className="source-meta"><span>Tracked requirements</span><strong>{requirements.length}</strong></div><div className="source-meta"><span>Candidate status</span><Badge tone="warn">Unverified</Badge></div><div className="source-note"><Fingerprint size={16} /><p>Clause candidates are traceable to source pages and remain subject to verification.</p></div></div>
    </section>

    <section className="workflow-strip"><div className="workflow-intro"><span className="workflow-icon"><Sparkles size={17} /></span><div><strong>A careful workflow, by design</strong><p>Trace the source. Add evidence. Leave the decision to a person.</p></div></div><div className="workflow-steps"><button onClick={() => onNavigate("requirements")}><span>01</span> Browse requirements <ArrowRight size={14} /></button><button onClick={() => onNavigate("matching")}><span>02</span> Find a candidate <ArrowRight size={14} /></button><button onClick={() => onNavigate("review")}><span>03</span> Record review <ArrowRight size={14} /></button></div></section>
  </>;
}

function StatCard({ label, value, note, icon: Icon, accent, emphasis }) {
  return <article className={`stat-card stat-${accent} ${emphasis ? "stat-emphasis" : ""}`}><div className="stat-top"><span>{label}</span><i><Icon size={18} /></i></div><div className="stat-value">{value}</div><div className="stat-note">{note}</div></article>;
}

function RequirementsPage({ requirements, loading, onCreate }) {
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState(null);
  const filtered = useMemo(() => requirements.filter((item) => Object.values(item).join(" ").toLowerCase().includes(query.toLowerCase())), [requirements, query]);
  return <>
    <PageHeading eyebrow="REGULATORY LIBRARY" title="Requirements" detail="Browse source-linked candidate obligations and trace each one to its origin." action={<button className="button button-primary" onClick={onCreate}><Plus size={17} /> Add evidence check</button>} />
    <div className="panel library-panel"><div className="library-toolbar"><div className="search-field"><Search size={17} /><input aria-label="Search requirements" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search clause, identifier, text…" /><kbd>⌘ K</kbd></div><div className="toolbar-meta"><span className="live-dot" />{requirements.length} requirements <span className="toolbar-separator">·</span><Badge tone="warn">Unverified candidates</Badge></div></div>
      {loading ? <div className="skeleton-list"><i /><i /><i /><i /></div> : filtered.length ? <div className="requirement-list">{filtered.map((item) => <button className="requirement-row" key={item.id} onClick={() => setSelected(item)}><span className="req-file"><BookOpenCheck size={18} /></span><span className="req-main"><strong>{item.requirement_identifier || "Unidentified requirement"}</strong><span>{item.original_text || "No requirement text available."}</span><small>{item.category || "Regulatory requirement"}</small></span><span className="req-source"><b>{item.clause_reference || "Clause not specified"}</b><small>Page {item.source_page || "—"}{item.source_line ? ` · Line ${item.source_line}` : ""}</small></span><ChevronRight size={17} className="req-chevron" /></button>)}</div> : <EmptyState icon={FileSearch} title="No requirements found" detail={query ? "Try another search term or clear your filter." : "Requirements will appear here when the API is available."} />}
      <div className="list-footer">Showing <strong>{filtered.length}</strong> of <strong>{requirements.length}</strong> candidate requirements</div>
    </div>
    {selected && <RequirementModal item={selected} onClose={() => setSelected(null)} />}
  </>;
}

function RequirementModal({ item, onClose }) {
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { request(`/requirements/${item.id}`).then((data) => setDetail(data)).catch((e) => setError(e.message)); }, [item.id]);
  const requirement = detail?.requirement || item;
  return <div className="modal-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}><section className="modal modal-detail" role="dialog" aria-modal="true" aria-label="Requirement detail"><div className="modal-header"><div><div className="eyebrow">REQUIREMENT DETAIL</div><h2>{requirement.requirement_identifier}</h2></div><button className="icon-button" onClick={onClose} aria-label="Close"><X size={19} /></button></div><div className="detail-badges"><Badge tone="warn">Candidate · unverified</Badge><Badge>{requirement.category || "Regulatory requirement"}</Badge></div><div className="detail-block"><label>Requirement text</label><p>{requirement.original_text || "No requirement text available."}</p></div><div className="detail-facts"><div><label>Clause reference</label><strong>{requirement.clause_reference || "—"}</strong></div><div><label>Source page</label><strong>{requirement.source_page || "—"}</strong></div><div><label>Source line</label><strong>{requirement.source_line || "—"}</strong></div><div><label>Linked checks</label><strong>{detail?.compliance_checks_count ?? "—"}</strong></div></div>{error && <p className="inline-error">Could not load linked checks: {error}</p>}<div className="modal-footer"><span>Always verify candidate text against the original source.</span><button className="button button-secondary" onClick={onClose}>Done</button></div></section></div>;
}

function ChecksPage({ checks, loading, onCreate }) {
  const [query, setQuery] = useState("");
  const filtered = checks.filter((check) => `${check.requirement_identifier} ${check.evidence_description} ${check.assessment_status}`.toLowerCase().includes(query.toLowerCase()));
  return <>
    <PageHeading eyebrow="EVIDENCE REGISTER" title="Evidence checks" detail="Keep evidence descriptions connected to the requirements they may support." action={<button className="button button-primary" onClick={onCreate}><Plus size={17} /> New evidence check</button>} />
    <div className="panel library-panel"><div className="library-toolbar"><div className="search-field"><Search size={17} /><input aria-label="Search evidence checks" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search evidence or requirement…" /></div><span className="toolbar-meta">{checks.length} total checks</span></div>
      {loading ? <div className="skeleton-list"><i /><i /><i /></div> : filtered.length ? <div className="table-scroll"><table className="full-table"><thead><tr><th>REQUIREMENT</th><th>EVIDENCE DESCRIPTION</th><th>ASSESSMENT</th><th>CREATED</th></tr></thead><tbody>{filtered.map((check) => <tr key={check.id}><td><strong>{check.requirement_identifier || `Requirement #${check.requirement_id}`}</strong><small>Check #{check.id} · {check.requirement_clause || "Clause not specified"}</small></td><td className="evidence-cell">{check.evidence_description}</td><td><Badge tone={statusTone(check.assessment_status)} dot>{statusLabel(check.assessment_status)}</Badge></td><td className="date-cell">{dateLabel(check.created_at)}</td></tr>)}</tbody></table></div> : <EmptyState icon={FileCheck2} title="No evidence checks yet" detail="Create a check to record evidence against a regulatory requirement." action={<button className="button button-secondary button-sm" onClick={onCreate}><Plus size={15} /> Create first check</button>} />}
      <div className="list-footer">Showing <strong>{filtered.length}</strong> of <strong>{checks.length}</strong> evidence checks</div>
    </div>
  </>;
}

function NewCheckModal({ requirements, onClose, onSubmit }) {
  return <div className="modal-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}><section className="modal" role="dialog" aria-modal="true" aria-labelledby="new-check-title"><div className="modal-header"><div><div className="eyebrow">EVIDENCE REGISTER</div><h2 id="new-check-title">Create evidence check</h2></div><button className="icon-button" onClick={onClose} aria-label="Close"><X size={19} /></button></div><p className="modal-intro">Record an evidence description and connect it to a candidate requirement. This does not determine compliance.</p><form onSubmit={(event) => { event.preventDefault(); onSubmit(event.currentTarget); }}><label className="form-label" htmlFor="requirement-select">Linked requirement</label><select id="requirement-select" name="requirement_id" required defaultValue=""><option value="" disabled>Select a requirement…</option>{requirements.map((item) => <option key={item.id} value={item.id}>{item.requirement_identifier} · {item.clause_reference || "Clause"}</option>)}</select><label className="form-label" htmlFor="evidence-description">Evidence description</label><textarea id="evidence-description" name="evidence_description" required minLength="1" maxLength="5000" rows="5" placeholder="Describe the evidence available for review…" /><div className="form-hint">Describe what exists. Avoid including sensitive customer data.</div><div className="modal-footer"><span>Human review remains required.</span><div><button type="button" className="button button-secondary" onClick={onClose}>Cancel</button><button className="button button-primary" type="submit"><Plus size={16} /> Create check</button></div></div></form></section></div>;
}

function MatchingPage() {
  const [evidence, setEvidence] = useState("");
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [searched, setSearched] = useState(false);
  async function findMatches(event) {
    event.preventDefault();
    if (!evidence.trim()) return;
    setLoading(true); setError(""); setSearched(false);
    try {
      const data = await request("/requirements/match", { method: "POST", body: JSON.stringify({ evidence_description: evidence.trim() }) });
      setMatches(data.matches || []); setSearched(true);
    } catch (e) { setError(e.message); }
    finally { setLoading(false); }
  }
  return <>
    <PageHeading eyebrow="DISCOVERY TOOL" title="Find a requirement" detail="Explore possible connections between evidence and source-linked requirements." />
    <div className="matching-layout"><section className="panel matcher-form-panel"><div className="matcher-title"><span className="matcher-icon"><Sparkles size={18} /></span><div><h2>Describe your evidence</h2><p>Arvyn surfaces text-overlap candidates for a person to verify.</p></div></div><form onSubmit={findMatches}><label className="form-label" htmlFor="match-evidence">Evidence description</label><textarea id="match-evidence" rows="8" maxLength="5000" value={evidence} onChange={(event) => setEvidence(event.target.value)} placeholder="For example: Customer identity verification records are maintained, reviewed periodically, and retained in a secure repository." /><div className="textarea-meta"><span>Use a clear, factual description. Don’t include customer personal data.</span><span>{evidence.length}/5000</span></div>{error && <p className="inline-error">{error}</p>}<button className="button button-primary match-button" type="submit" disabled={loading || !evidence.trim()}>{loading ? <LoaderCircle className="spin" size={17} /> : <Search size={17} />}{loading ? "Finding candidates…" : "Find candidate requirements"}<ArrowRight size={16} /></button></form><div className="matcher-disclaimer"><ShieldCheck size={16} /><p><strong>Decision boundary</strong> Similarity is a preliminary text signal. It does not establish applicability or compliance.</p></div></section>
      <section className="panel results-panel"><div className="panel-heading"><div><div className="eyebrow">MATCH RESULTS</div><h2>Candidate requirements</h2></div>{searched && <Badge>{matches.length} found</Badge>}</div>{!searched ? <EmptyState icon={FileSearch} title="Results appear here" detail="Add an evidence description to explore potential requirement matches." /> : matches.length ? <div className="match-list">{matches.map((match, index) => <article className="match-card" key={match.requirement_id}><div className="match-card-top"><span className="match-number">{String(index + 1).padStart(2, "0")}</span><Badge tone="warn">Verify source</Badge></div><strong>{match.requirement_identifier || `Requirement #${match.requirement_id}`}</strong><p>{match.requirement_text || "Requirement text unavailable."}</p><div className="match-score"><span>Text overlap signal</span><div className="score-track"><i style={{ width: `${Math.max(5, Math.min(100, (match.similarity_score || 0) * 100))}%` }} /></div><b>{Math.round((match.similarity_score || 0) * 100)}%</b></div><div className="match-foot"><Fingerprint size={14} /> Human verification required</div></article>)}</div> : <EmptyState icon={FileSearch} title="No candidates surfaced" detail="No text-overlap candidates were found. This does not establish that no requirement applies." />}</section></div>
  </>;
}

function ReviewPage({ checks, reviews, loading, onRefresh, onToast }) {
  const [activeId, setActiveId] = useState(null);
  const [filter, setFilter] = useState("pending");
  const pending = checks.filter((check) => check.assessment_status === "requires_manual_review" && !(reviews[check.id] || []).length);
  const reviewed = checks.filter((check) => (reviews[check.id] || []).length > 0);
  const items = filter === "pending" ? pending : reviewed;
  async function submitReview(event, check) {
    event.preventDefault();
    const form = event.currentTarget;
    const body = Object.fromEntries(new FormData(form));
    try {
      await request(`/compliance-checks/${check.id}/human-review`, { method: "POST", body: JSON.stringify(body) });
      setActiveId(null); onToast("Human review recorded"); await onRefresh();
    } catch (error) { onToast(error.message); }
  }
  return <>
    <PageHeading eyebrow="HUMAN OVERSIGHT" title="Human review" detail="Review preliminary assessments and record accountable decisions." action={<button className="button button-secondary" onClick={onRefresh}><Activity size={16} /> Refresh records</button>} />
    <section className="review-summary"><div><span className="review-summary-icon"><Clock3 size={19} /></span><span><strong>{pending.length} awaiting review</strong><small>Manual attention required</small></span></div><div><span className="review-summary-icon done"><CheckCheck size={19} /></span><span><strong>{reviewed.length} reviewed assessments</strong><small>Latest human decisions recorded</small></span></div><div className="review-summary-note"><Fingerprint size={17} /><span>Decisions are recorded with the reviewer’s name and notes.</span></div></section>
    <div className="panel review-list-panel"><div className="review-tabs"><button className={filter === "pending" ? "selected" : ""} onClick={() => setFilter("pending")}>Waiting for review <b>{pending.length}</b></button><button className={filter === "reviewed" ? "selected" : ""} onClick={() => setFilter("reviewed")}>Reviewed <b>{reviewed.length}</b></button></div>
      {loading ? <div className="skeleton-list"><i /><i /><i /></div> : items.length ? <div className="review-cards">{items.map((check) => {
        const history = reviews[check.id] || [];
        const isOpen = activeId === check.id;
        return <article className="review-card" key={check.id}><div className="review-card-head"><span className={`review-status-icon ${history.length ? "is-done" : ""}`}>{history.length ? <Check size={17} /> : <Clock3 size={17} />}</span><div className="review-card-title"><strong>{check.requirement_identifier || `Requirement #${check.requirement_id}`}</strong><small>Check #{check.id} <span>·</span> {dateLabel(check.created_at)}</small></div><Badge tone={statusTone(check.assessment_status)} dot>{statusLabel(check.assessment_status)}</Badge><button className="icon-button" onClick={() => setActiveId(isOpen ? null : check.id)} aria-label={isOpen ? "Collapse review" : "Open review"}>{isOpen ? <ChevronDown size={18} /> : <ChevronRight size={18} />}</button></div><div className="review-card-body"><div className="review-detail"><label>REQUIREMENT</label><p>{check.requirement_text || "Requirement text unavailable."}</p><small>{check.requirement_clause || "Clause not specified"} <span>·</span> Source page {check.requirement_source_page || "—"}</small></div><div className="review-detail"><label>EVIDENCE DESCRIPTION</label><p>{check.evidence_description || "Evidence description unavailable."}</p></div>{check.assessment_notes && <div className="review-detail"><label>ASSESSMENT NOTES</label><p>{check.assessment_notes}</p></div>}
          {history.length > 0 && <div className="history-box"><label><Clock3 size={14} /> REVIEW HISTORY</label>{history.map((review) => <div className="history-entry" key={review.id}><Badge tone={review.decision === "supported" ? "good" : review.decision === "not_supported" ? "bad" : "warn"}>{statusLabel(review.decision)}</Badge><strong>{review.reviewer_name}</strong><span>{dateLabel(review.created_at)}</span><p>{review.reviewer_notes}</p></div>)}</div>}
          {!history.length && isOpen && <form className="human-review-form" onSubmit={(event) => submitReview(event, check)}><div className="form-two-col"><div><label className="form-label" htmlFor={`decision-${check.id}`}>Review decision</label><select name="decision" id={`decision-${check.id}`} defaultValue="supported"><option value="supported">Evidence supports requirement</option><option value="not_supported">Evidence does not support requirement</option><option value="additional_evidence_required">More evidence required</option></select></div><div><label className="form-label" htmlFor={`reviewer-${check.id}`}>Reviewer name</label><input id={`reviewer-${check.id}`} name="reviewer_name" required maxLength="200" placeholder="Your name" /></div></div><label className="form-label" htmlFor={`notes-${check.id}`}>Reviewer notes</label><textarea id={`notes-${check.id}`} name="reviewer_notes" required maxLength="5000" rows="3" placeholder="Explain your reasoning and any source references…" /><div className="form-actions"><span>Decision will be saved to the review history.</span><button className="button button-primary" type="submit"><Check size={16} /> Record decision</button></div></form>}
        </div></article>;
      })}</div> : <EmptyState icon={filter === "pending" ? CheckCheck : ClipboardCheck} title={filter === "pending" ? "Review queue is clear" : "No reviews recorded yet"} detail={filter === "pending" ? "New assessments requiring manual review will appear here." : "Completed human reviews will appear in this tab."} />}
    </div>
    <div className="review-caution"><ShieldCheck size={16} /><span>Extracted clauses and assessments are preliminary. This workspace is not a substitute for professional legal or compliance review.</span></div>
  </>;
}

export default App;
