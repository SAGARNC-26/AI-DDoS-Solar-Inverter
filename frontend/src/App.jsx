import { useCallback, useEffect, useMemo, useState } from "react";

import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock3,
  Cpu,
  Gauge,
  Network,
  RefreshCw,
  Shield,
  ShieldAlert,
  Zap,
  Play,
  Terminal,
} from "lucide-react";

import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import "./App.css";
import IPBlockingCenter from "./IPBlockingCenter";
// The dashboard runs on Computer 1, where the FastAPI backend is running.

const API = "http://127.0.0.1:8000";

const number = (value, digits = 0) => {
  const n = Number(value);

  return Number.isFinite(n)
    ? n.toLocaleString(undefined, { maximumFractionDigits: digits })
    : "—";
};

const percent = (value) =>
  value == null || !Number.isFinite(Number(value))
    ? "—"
    : `${(Number(value) * 100).toFixed(1)}%`;

const timeLabel = (value) => {
  if (!value) return "—";

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? String(value)
    : date.toLocaleTimeString([], {
        hour: "2-digit",

        minute: "2-digit",
      });
};

function MetricCard({ icon: Icon, label, value, detail, tone = "cyan" }) {
  return (
    <article className="metric-card">
      <div className="metric-top">
        <span className={`metric-icon ${tone}`}>
          <Icon size={19} />
        </span>

        <span className="metric-label">{label}</span>
      </div>

      <div className="metric-value">{value}</div>

      <div className="metric-detail">{detail}</div>
    </article>
  );
}

function Panel({ title, subtitle, children, className = "" }) {
  return (
    <section className={`panel ${className}`}>
      <div className="panel-heading">
        <div>
          <h2>{title}</h2>

          {subtitle && <p>{subtitle}</p>}
        </div>
      </div>

      {children}
    </section>
  );
}

function EmptyChart({ message }) {
  return <div className="empty-chart">{message}</div>;
}

function MonitorCard({ monitor }) {
  const lastSeen = monitor.timestamp
    ? new Date(monitor.timestamp).getTime()
    : 0;

  const isRecent =
    lastSeen > 0 && Number.isFinite(lastSeen) && Date.now() - lastSeen < 60000;

  return (
    <article className="monitor-card">
      <div className="monitor-card-top">
        <div className="monitor-icon">
          <Network size={20} />
        </div>

        <span className={`monitor-status ${isRecent ? "recent" : "stale"}`}>
          {isRecent ? "RECENT DATA" : "NO RECENT DATA"}
        </span>
      </div>

      <h3>{monitor.monitor_id || "UNKNOWN MONITOR"}</h3>

      <div className="monitor-inverter">
        Inverter: {monitor.inverter_id || "—"}
      </div>

      <div className="monitor-stats">
        <div>
          <span>PACKETS / SEC</span>

          <strong>{number(monitor.pps, 2)}</strong>
        </div>

        <div>
          <span>BANDWIDTH</span>

          <strong>
            {monitor.bps == null
              ? "—"
              : `${number(Number(monitor.bps) / 1000, 2)} Kbps`}
          </strong>
        </div>

        <div>
          <span>UNIQUE IPs</span>

          <strong>{number(monitor.unique_source_ips)}</strong>
        </div>

        <div>
          <span>MAX REQUESTS / IP</span>

          <strong>{number(monitor.max_requests_per_ip)}</strong>
        </div>
      </div>

      <div className="monitor-last-seen">
        Last report: {timeLabel(monitor.timestamp)}
      </div>
    </article>
  );
}

export default function App() {
  const [telemetry, setTelemetry] = useState([]);

  const [events, setEvents] = useState([]);

  const [apiState, setApiState] = useState("connecting");

  const [lastUpdated, setLastUpdated] = useState(null);

  const [refreshing, setRefreshing] = useState(false);

  // Attacker simulation controls (runs the local Computer 1 simulator).

  const [simulationMode, setSimulationMode] = useState("normal");

  const [simulationDuration, setSimulationDuration] = useState(5);

  const [simulationLoading, setSimulationLoading] = useState(false);

  const [simulationResult, setSimulationResult] = useState(null);

  const [simulationError, setSimulationError] = useState("");

  const refresh = useCallback(async () => {
    setRefreshing(true);

    try {
      const [telemetryResponse, eventsResponse] = await Promise.all([
        fetch(`${API}/api/telemetry?limit=100`),

        fetch(`${API}/api/events?limit=100`),
      ]);

      if (!telemetryResponse.ok || !eventsResponse.ok) {
        throw new Error("Backend returned an unsuccessful response.");
      }

      const [telemetryData, eventsData] = await Promise.all([
        telemetryResponse.json(),

        eventsResponse.json(),
      ]);

      setTelemetry(Array.isArray(telemetryData) ? telemetryData : []);

      setEvents(Array.isArray(eventsData) ? eventsData : []);

      setApiState("online");

      setLastUpdated(new Date());
    } catch (error) {
      console.error("Dashboard API error:", error);

      setApiState("offline");
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    refresh();

    const timer = window.setInterval(refresh, 5000);

    return () => window.clearInterval(timer);
  }, [refresh]);

  const startSimulation = async () => {
    if (simulationLoading) return;

    setSimulationLoading(true);

    setSimulationError("");

    setSimulationResult(null);

    try {
      const response = await fetch(`${API}/api/simulation/run`, {
        method: "POST",

        headers: { "Content-Type": "application/json" },

        body: JSON.stringify({
          mode: simulationMode,

          duration: simulationDuration,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string" ? data.detail : "Simulation failed",
        );
      }

      setSimulationResult(data);

      await refresh();
    } catch (error) {
      console.error("Simulation error:", error);

      setSimulationError(error.message || "Simulation failed.");
    } finally {
      setSimulationLoading(false);
    }
  };

  const latest = telemetry[0] ?? {};

  const latestEvent = events[0] ?? {};

  const risk = Number(latestEvent.ddos_probability);

  const riskKnown =
    latestEvent.ddos_probability != null && Number.isFinite(risk);

  const riskLevel = latestEvent.risk_level || "UNKNOWN";

  // API returns newest telemetry first. Keep the first record for each monitor.

  const monitorSummary = useMemo(() => {
    const latestByMonitor = new Map();

    telemetry.forEach((item) => {
      const monitorId = item.monitor_id || "UNKNOWN";

      if (!latestByMonitor.has(monitorId)) {
        latestByMonitor.set(monitorId, item);
      }
    });

    return Array.from(latestByMonitor.values());
  }, [telemetry]);

  const knownMonitorCount = monitorSummary.filter(
    (monitor) => monitor.monitor_id && monitor.monitor_id !== "UNKNOWN",
  ).length;

  // Latest ML assessment and event counts for each monitor.

  // The events API returns records newest first.

  const monitorRiskSummary = useMemo(() => {
    return monitorSummary.map((monitor) => {
      const monitorEvents = events.filter(
        (event) => event.monitor_id === monitor.monitor_id,
      );

      const latestMonitorEvent = monitorEvents[0] ?? null;

      return {
        monitor_id: monitor.monitor_id,

        latestEvent: latestMonitorEvent,

        risk: latestMonitorEvent?.ddos_probability ?? null,

        risk_level: latestMonitorEvent?.risk_level ?? "UNKNOWN",

        low: monitorEvents.filter((event) => event.risk_level === "LOW").length,

        medium: monitorEvents.filter((event) => event.risk_level === "MEDIUM")
          .length,

        high: monitorEvents.filter((event) => event.risk_level === "HIGH")
          .length,

        total: monitorEvents.length,
      };
    });
  }, [monitorSummary, events]);

  // Overall status is the highest latest risk level, not an averaged ML score.

  const riskRank = { LOW: 1, MEDIUM: 2, HIGH: 3, UNKNOWN: 0 };

  const overallRisk = monitorRiskSummary.reduce((highest, monitor) => {
    return (riskRank[monitor.risk_level] ?? 0) > (riskRank[highest] ?? 0)
      ? monitor.risk_level
      : highest;
  }, "UNKNOWN");

  const overallRiskColor = eventColor(overallRisk);

  const chartData = [...telemetry].reverse().map((item) => ({
    time: timeLabel(item.timestamp),

    pps: Number(item.pps) || 0,

    bps: Number(item.bps) || 0,

    voltage: Number(item.pv_voltage) || 0,

    frequency: Number(item.frequency) || 0,

    current: Number(item.pv_current) || 0,

    thd: Number(item.thd) || 0,
  }));

  const highRiskCount = events.filter(
    (event) => event.risk_level === "HIGH",
  ).length;

  function eventColor(level) {
    if (level === "HIGH") return "high";

    if (level === "MEDIUM") return "medium";

    if (level === "LOW") return "low";

    return "neutral";
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <Shield size={25} />
          </div>

          <div>
            <div className="brand-name">
              SOLAR<span>GUARD</span>
            </div>

            <div className="brand-subtitle">CYBER DEFENSE PLATFORM</div>
          </div>
        </div>

        <div className="nav-caption">MONITORING</div>

        <a className="nav-item active" href="#overview">
          <Gauge size={18} />

          <span>Overview</span>
        </a>

        <a className="nav-item" href="#monitors">
          <Network size={18} />

          <span>Distributed Monitors</span>
        </a>

        <a className="nav-item" href="#attacker">
          <Play size={18} />

          <span>Attacker Control</span>
        </a>

        <a className="nav-item" href="#network">
          <Network size={18} />

          <span>Network Traffic</span>
        </a>

        <a className="nav-item" href="#sensors">
          <Zap size={18} />

          <span>Inverter Sensors</span>
        </a>

        <a className="nav-item" href="#events">
          <ShieldAlert size={18} />

          <span>Security Events</span>

          {events.length > 0 && (
            <span className="nav-count">{events.length}</span>
          )}
        </a>
        <a className="nav-item" href="#ip-blocking">
          <Shield size={18} />
          <span>IP Blocking & Defense</span>
        </a>

        <div className="sidebar-bottom">
          <div className="system-mini">
            <span className={`status-dot ${apiState}`} />

            <div>
              <strong>API Connection</strong>

              <p>
                {apiState === "online"
                  ? "Connected"
                  : apiState === "offline"
                    ? "Disconnected"
                    : "Connecting..."}
              </p>
            </div>
          </div>

          <div className="sidebar-version">
            AI-POWERED INVERTER SECURITY
            <br />
            REAL-TIME MONITORING
          </div>
        </div>
      </aside>

      <main className="main-content" id="overview">
        <header className="topbar">
          <div className="breadcrumb">
            Security Center <span>/</span> <strong>Overview</strong>
          </div>

          <div className="topbar-right">
            <span className={`connection-pill ${apiState}`}>
              <span className="status-dot" />

              {apiState === "online"
                ? "SYSTEM CONNECTED"
                : apiState === "offline"
                  ? "API OFFLINE"
                  : "CONNECTING"}
            </span>

            <button
              className="refresh-button"
              onClick={refresh}
              disabled={refreshing}
            >
              <RefreshCw size={15} className={refreshing ? "spin" : ""} />
              Refresh
            </button>
          </div>
        </header>

        <div className="page-heading">
          <div>
            <div className="eyebrow">
              <span className="live-dot" />
              SECURITY OPERATIONS
            </div>

            <h1>
              Solar Inverter <span>Security Dashboard</span>
            </h1>

            <p>
              AI-powered network threat detection and inverter telemetry
              monitoring.
            </p>
          </div>

          <div className="updated-box">
            <Clock3 size={15} />

            <div>
              <small>LAST UPDATED</small>

              <strong>
                {lastUpdated
                  ? lastUpdated.toLocaleTimeString()
                  : "Waiting for data"}
              </strong>
            </div>
          </div>
        </div>

        {apiState === "offline" && (
          <div className="error-banner">
            <AlertTriangle size={19} />

            <div>
              <strong>Unable to connect to the backend</strong>

              <p>
                Check that FastAPI is running at {API} and that the dashboard is
                being opened on Computer 1.
              </p>
            </div>

            <button onClick={refresh}>Try again</button>
          </div>
        )}

        {/* DISTRIBUTED MONITOR OVERVIEW */}

        <div className="section-label" id="monitors">
          DISTRIBUTED MONITORING
          <span>• Multi-computer telemetry</span>
        </div>

        <section className="panel distributed-panel">
          <div className="panel-heading">
            <div>
              <h2>Connected Monitor Overview</h2>

              <p>Latest telemetry received from each monitoring computer.</p>
            </div>

            <span className="simulation-tag">
              {knownMonitorCount} MONITOR
              {knownMonitorCount === 1 ? "" : "S"} SEEN
            </span>
          </div>

          {monitorSummary.length > 0 ? (
            <div className="monitor-grid">
              {monitorSummary.map((monitor) => (
                <MonitorCard
                  key={monitor.monitor_id || "UNKNOWN"}
                  monitor={monitor}
                />
              ))}
            </div>
          ) : (
            <EmptyChart message="Waiting for monitor telemetry..." />
          )}
        </section>

        {/* MONITOR-WISE SECURITY ASSESSMENT */}

        <div className="section-label">
          SECURITY INTELLIGENCE
          <span>• Individual monitor risk analysis</span>
        </div>

        <section className="panel monitor-risk-panel">
          <div className="panel-heading">
            <div>
              <h2>Monitor-wise Security Assessment</h2>

              <p>
                Latest ML assessment and stored event distribution for each
                monitoring computer.
              </p>
            </div>

            <span className={`risk-badge ${overallRiskColor}`}>
              OVERALL: {overallRisk}
            </span>
          </div>

          {monitorRiskSummary.length > 0 ? (
            <div className="monitor-risk-grid">
              {monitorRiskSummary.map((monitor) => (
                <article className="monitor-risk-card" key={monitor.monitor_id}>
                  <div className="monitor-risk-heading">
                    <h3>{monitor.monitor_id}</h3>

                    <span
                      className={`risk-badge ${eventColor(monitor.risk_level)}`}
                    >
                      {monitor.risk_level}
                    </span>
                  </div>

                  <div className="monitor-risk-score">
                    {monitor.risk == null ? "—" : percent(monitor.risk)}
                  </div>

                  <div className="monitor-risk-caption">
                    Latest DDoS probability
                  </div>

                  <div className="monitor-event-counts">
                    <div>
                      <strong>{monitor.low}</strong>

                      <span>LOW</span>
                    </div>

                    <div>
                      <strong>{monitor.medium}</strong>

                      <span>MEDIUM</span>
                    </div>

                    <div>
                      <strong>{monitor.high}</strong>

                      <span>HIGH</span>
                    </div>
                  </div>

                  <div className="monitor-total-events">
                    Total stored events in current API results: {monitor.total}
                  </div>

                  <div className="monitor-last-seen">
                    Latest assessment:{" "}
                    {monitor.latestEvent
                      ? timeLabel(monitor.latestEvent.timestamp)
                      : "No ML assessment"}
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <EmptyChart message="Waiting for monitor assessments..." />
          )}
        </section>

        {/* MITIGATION RESPONSE CENTER */}
        <div className="section-label" id="mitigation">
          DEFENSIVE RESPONSE
          <span>• Risk-based simulated mitigation</span>
        </div>

        <section className="panel mitigation-panel">
          <div className="panel-heading">
            <div>
              <h2>Mitigation Response Center</h2>
              <p>
                Response decisions generated by the backend from each monitor's
                latest ML risk assessment. Actions are simulated; no network
                traffic is blocked.
              </p>
            </div>
            <span className="simulation-tag">SIMULATION ONLY</span>
          </div>

          {monitorRiskSummary.length > 0 ? (
            <div className="mitigation-grid">
              {monitorRiskSummary.map((monitor) => {
                const action = monitor.latestEvent?.action || "NO_ACTION";
                const actionClass =
                  action === "SIMULATED_MITIGATION"
                    ? "mitigation-high"
                    : action === "ALERT"
                      ? "mitigation-medium"
                      : action === "MONITOR"
                        ? "mitigation-low"
                        : "mitigation-neutral";

                return (
                  <article
                    className="mitigation-card"
                    key={`mitigation-${monitor.monitor_id}`}
                  >
                    <div className="mitigation-card-heading">
                      <h3>{monitor.monitor_id}</h3>
                      <span className={`action-badge ${actionClass}`}>
                        {action.replaceAll("_", " ")}
                      </span>
                    </div>
                    <div className="mitigation-meta">
                      <span>Risk level</span>
                      <strong
                        className={`risk-text ${eventColor(monitor.risk_level)}`}
                      >
                        {monitor.risk_level}
                      </strong>
                    </div>
                    <p className="mitigation-message">
                      {monitor.latestEvent?.description ||
                        "No mitigation response has been recorded for this monitor yet."}
                    </p>
                    <div className="mitigation-time">
                      Latest response:{" "}
                      {monitor.latestEvent
                        ? timeLabel(monitor.latestEvent.timestamp)
                        : "—"}
                    </div>
                  </article>
                );
              })}
            </div>
          ) : (
            <EmptyChart message="Waiting for ML assessments and mitigation responses..." />
          )}
        </section>

        {/* ATTACKER CONTROL PANEL */}

        <div className="section-label" id="attacker">
          ATTACKER SIMULATION
          <span>• Controlled local testing</span>
        </div>

        <section className="panel simulation-panel">
          <div className="panel-heading">
            <div>
              <h2>
                <Terminal
                  size={17}
                  style={{ verticalAlign: "middle", marginRight: 8 }}
                />
                Attacker Simulation Control
              </h2>

              <p>
                Generate synthetic traffic and evaluate it using the
                machine-learning detection engine.
              </p>
            </div>

            <span className="simulation-tag">LOCAL TEST MODE</span>
          </div>

          <div className="simulation-controls">
            <div className="simulation-field">
              <label>SIMULATION MODE</label>

              <select
                value={simulationMode}
                onChange={(event) => setSimulationMode(event.target.value)}
                disabled={simulationLoading}
              >
                <option value="normal">Normal Traffic</option>

                <option value="attack">Attack-like Traffic</option>
              </select>
            </div>

            <div className="simulation-field">
              <label>DURATION</label>

              <select
                value={simulationDuration}
                onChange={(event) =>
                  setSimulationDuration(Number(event.target.value))
                }
                disabled={simulationLoading}
              >
                <option value={1}>1 second</option>

                <option value={3}>3 seconds</option>

                <option value={5}>5 seconds</option>

                <option value={7}>7 seconds</option>

                <option value={10}>10 seconds</option>
              </select>
            </div>

            <button
              className="simulation-start"
              onClick={startSimulation}
              disabled={simulationLoading || apiState !== "online"}
            >
              {simulationLoading ? (
                <>
                  <RefreshCw size={15} className="spin" />
                  Running...
                </>
              ) : (
                <>
                  <Play size={15} />
                  Start Simulation
                </>
              )}
            </button>
          </div>

          {simulationLoading && (
            <div className="simulation-loading">
              <span className="live-dot" />
              Generating synthetic traffic and waiting for ML assessment...
            </div>
          )}

          {simulationError && (
            <div className="simulation-error">
              <AlertTriangle size={16} />

              {simulationError}
            </div>
          )}

          {simulationResult && (
            <div className="simulation-result">
              <div>
                <span>SIMULATION STATUS</span>

                <strong>{simulationResult.status}</strong>
              </div>

              <div>
                <span>MODE</span>

                <strong>{simulationResult.mode}</strong>
              </div>

              <div>
                <span>DURATION</span>

                <strong>{simulationResult.duration} seconds</strong>
              </div>

              <pre>{simulationResult.output}</pre>

              <p className="simulation-note">
                The output above is from the local Python simulation controller.
                Check the updated risk score and event table below for the
                backend assessment.
              </p>
            </div>
          )}
        </section>

        {/* LIVE SYSTEM METRICS */}

        <div className="section-label">
          LIVE SYSTEM METRICS
          <span>• Auto-refresh every 5 seconds</span>
        </div>

        <div className="metrics-grid">
          <MetricCard
            icon={Activity}
            label="PACKETS PER SECOND"
            value={number(latest.pps)}
            detail="Latest telemetry sample"
            tone="cyan"
          />

          <MetricCard
            icon={Network}
            label="BANDWIDTH"
            value={
              latest.bps == null
                ? "—"
                : `${number(Number(latest.bps) / 1000, 1)} Kbps`
            }
            detail="Reported network throughput"
            tone="blue"
          />

          <MetricCard
            icon={ShieldAlert}
            label="DDoS PROBABILITY"
            value={riskKnown ? percent(risk) : "—"}
            detail={
              riskKnown
                ? `Latest event · ${riskLevel} risk`
                : "Awaiting ML assessment"
            }
            tone={riskKnown && risk >= 0.7 ? "red" : "purple"}
          />

          <MetricCard
            icon={AlertTriangle}
            label="HIGH-RISK EVENTS"
            value={number(highRiskCount)}
            detail="Stored events marked HIGH"
            tone="orange"
          />
        </div>

        {/* NETWORK INTELLIGENCE */}

        <div className="section-label">NETWORK INTELLIGENCE</div>

        <div className="charts-grid" id="network">
          <Panel
            title="Network Traffic"
            subtitle="Packets per second across stored telemetry"
          >
            {chartData.length ? (
              <div className="chart-wrap">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chartData}>
                    <defs>
                      <linearGradient
                        id="trafficGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop
                          offset="0%"
                          stopColor="#22d3ee"
                          stopOpacity={0.27}
                        />

                        <stop
                          offset="100%"
                          stopColor="#22d3ee"
                          stopOpacity={0.01}
                        />
                      </linearGradient>
                    </defs>

                    <CartesianGrid
                      stroke="#202c3c"
                      strokeDasharray="3 5"
                      vertical={false}
                    />

                    <XAxis
                      dataKey="time"
                      stroke="#738198"
                      tickLine={false}
                      axisLine={false}
                      tick={{ fontSize: 11 }}
                    />

                    <YAxis
                      stroke="#738198"
                      tickLine={false}
                      axisLine={false}
                      tick={{ fontSize: 11 }}
                    />

                    <Tooltip
                      contentStyle={{
                        background: "#101a29",

                        border: "1px solid #2b3b50",

                        borderRadius: 8,
                      }}
                    />

                    <Area
                      type="monotone"
                      dataKey="pps"
                      name="Packets/sec"
                      stroke="#22d3ee"
                      strokeWidth={2}
                      fill="url(#trafficGradient)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <EmptyChart message="No telemetry data yet." />
            )}
          </Panel>

          <Panel
            title="Network Risk Assessment"
            subtitle="Latest recorded machine-learning event"
          >
            <div className="risk-center">
              <div
                className={`risk-ring ${
                  riskKnown && risk >= 0.7 ? "danger" : ""
                }`}
              >
                <div className="risk-ring-inner">
                  <span>{riskKnown ? `${(risk * 100).toFixed(1)}%` : "—"}</span>

                  <small>DDoS RISK</small>
                </div>
              </div>

              <div className={`risk-badge ${eventColor(riskLevel)}`}>
                <span className="status-dot" />
                {riskLevel} RISK
              </div>

              <p>
                {riskKnown
                  ? "Based on the latest stored security event."
                  : "Risk appears after the first ML assessment."}
              </p>
            </div>

            <div className="risk-stats">
              <div>
                <span>Source IPs observed</span>

                <strong>{number(latest.unique_source_ips)}</strong>
              </div>

              <div>
                <span>Max requests / IP</span>

                <strong>{number(latest.max_requests_per_ip)}</strong>
              </div>

              <div>
                <span>IP entropy</span>

                <strong>{number(latest.ip_entropy, 2)}</strong>
              </div>
            </div>
          </Panel>
        </div>

        {/* INVERTER HEALTH */}

        <div className="section-label" id="sensors">
          INVERTER HEALTH
        </div>

        <div className="sensor-grid">
          <MetricCard
            icon={Zap}
            label="PV VOLTAGE"
            value={
              latest.pv_voltage == null
                ? "—"
                : `${number(latest.pv_voltage, 1)} V`
            }
            detail="Latest sensor reading"
            tone="yellow"
          />

          <MetricCard
            icon={Activity}
            label="PV CURRENT"
            value={
              latest.pv_current == null
                ? "—"
                : `${number(latest.pv_current, 2)} A`
            }
            detail="Latest sensor reading"
            tone="cyan"
          />

          <MetricCard
            icon={Gauge}
            label="FREQUENCY"
            value={
              latest.frequency == null
                ? "—"
                : `${number(latest.frequency, 2)} Hz`
            }
            detail="Grid frequency"
            tone="purple"
          />

          <MetricCard
            icon={Cpu}
            label="TOTAL HARMONIC DISTORTION"
            value={latest.thd == null ? "—" : `${number(latest.thd, 2)}%`}
            detail="Latest sensor reading"
            tone="orange"
          />
        </div>

        <Panel
          title="Sensor Telemetry"
          subtitle="Voltage and frequency over stored samples"
          className="sensor-chart-panel"
        >
          {chartData.length ? (
            <div className="chart-wrap sensor-chart">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid
                    stroke="#202c3c"
                    strokeDasharray="3 5"
                    vertical={false}
                  />

                  <XAxis
                    dataKey="time"
                    stroke="#738198"
                    tickLine={false}
                    axisLine={false}
                    tick={{ fontSize: 11 }}
                  />

                  <YAxis
                    yAxisId="voltage"
                    stroke="#738198"
                    tickLine={false}
                    axisLine={false}
                    tick={{ fontSize: 11 }}
                  />

                  <YAxis
                    yAxisId="frequency"
                    orientation="right"
                    stroke="#738198"
                    tickLine={false}
                    axisLine={false}
                    tick={{ fontSize: 11 }}
                  />

                  <Tooltip
                    contentStyle={{
                      background: "#101a29",

                      border: "1px solid #2b3b50",

                      borderRadius: 8,
                    }}
                  />

                  <Legend />

                  <Line
                    yAxisId="voltage"
                    type="monotone"
                    dataKey="voltage"
                    name="Voltage (V)"
                    stroke="#fbbf24"
                    strokeWidth={2}
                    dot={false}
                  />

                  <Line
                    yAxisId="frequency"
                    type="monotone"
                    dataKey="frequency"
                    name="Frequency (Hz)"
                    stroke="#a78bfa"
                    strokeWidth={2}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyChart message="Sensor charts will appear when telemetry arrives." />
          )}
        </Panel>

        {/* SECURITY EVENTS */}

        <div className="section-label" id="events">
          THREAT ACTIVITY
        </div>

        <Panel
          title="Recent Security Events"
          subtitle={`${events.length} stored event${
            events.length === 1 ? "" : "s"
          }`}
          className="events-panel"
        >
          {events.length ? (
            <div className="table-scroll">
              <table className="events-table">
                <thead>
                  <tr>
                    <th>EVENT</th>

                    <th>INVERTER</th>

                    <th>TYPE</th>

                    <th>RISK</th>

                    <th>DDoS PROB.</th>

                    <th>ACTION</th>

                    <th>TIMESTAMP</th>
                  </tr>
                </thead>

                <tbody>
                  {events.slice(0, 12).map((event) => (
                    <tr key={event.id}>
                      <td>
                        <span className="event-id">
                          EVT-{String(event.id).padStart(4, "0")}
                        </span>
                      </td>

                      <td>{event.inverter_id || "—"}</td>

                      <td>{event.attack_type || event.event_type || "—"}</td>

                      <td>
                        <span
                          className={`risk-badge compact ${eventColor(
                            event.risk_level,
                          )}`}
                        >
                          {event.risk_level || "UNKNOWN"}
                        </span>
                      </td>

                      <td>{percent(event.ddos_probability)}</td>

                      <td>
                        <span className="action-label">
                          {event.action || "—"}
                        </span>
                      </td>

                      <td>{timeLabel(event.timestamp)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="empty-events">
              <div className="empty-icon">
                <CheckCircle2 size={24} />
              </div>

              <strong>No security events recorded</strong>

              <p>
                Events will appear here when telemetry is processed by the
                backend.
              </p>
            </div>
          )}
        </Panel>
        {/* IP BLOCKING & DEFENSE CENTER */}
        <div className="section-label" id="ip-blocking">
          ACTIVE DEFENSE
          <span>• Temporary IP blocking and attack tracking</span>
        </div>

        <section className="panel">
          <IPBlockingCenter />
        </section>
        <footer className="footer">
          <span>
            <Shield size={14} />
            SOLARGUARD · AI SECURITY MONITORING
          </span>

          <span>Data source: FastAPI · ML risk assessment</span>
        </footer>
      </main>
    </div>
  );
}
