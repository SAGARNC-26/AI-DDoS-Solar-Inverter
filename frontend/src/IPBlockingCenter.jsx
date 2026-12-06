import React, { useEffect, useState } from "react";

const API_BASE = "http://127.0.0.1:8000/api/ip-blocks";

function formatTime(seconds) {
  const safeSeconds = Math.max(0, seconds || 0);
  const minutes = Math.floor(safeSeconds / 60);
  const secs = safeSeconds % 60;

  return `${minutes}:${String(secs).padStart(2, "0")}`;
}

export default function IPBlockingCenter() {
  const [blocks, setBlocks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [unblockingId, setUnblockingId] = useState(null);
  const [currentTime, setCurrentTime] = useState(Date.now());

  const fetchBlocks = async () => {
    try {
      const response = await fetch(API_BASE);

      if (!response.ok) {
        throw new Error("Unable to fetch IP blocks");
      }

      const data = await response.json();

      setBlocks(
        (data.blocks || []).map((block) => ({
          ...block,
          fetchedAt: Date.now(),
        })),
      );

      setError("");
    } catch (err) {
      setError("Backend connection failed. Make sure FastAPI is running.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBlocks();

    const fetchInterval = setInterval(fetchBlocks, 3000);
    const clockInterval = setInterval(() => setCurrentTime(Date.now()), 1000);

    return () => {
      clearInterval(fetchInterval);
      clearInterval(clockInterval);
    };
  }, []);

  const getRemainingTime = (block) => {
    if (block.status !== "ACTIVE") return 0;

    const elapsed = Math.floor((currentTime - block.fetchedAt) / 1000);

    return Math.max(0, (block.remaining_seconds || 0) - elapsed);
  };

  const activeBlocks = blocks.filter(
    (block) => block.status === "ACTIVE" && getRemainingTime(block) > 0,
  );

  const expiredBlocks = blocks.filter(
    (block) => block.status !== "ACTIVE" || getRemainingTime(block) === 0,
  );

  const totalAttempts = activeBlocks.reduce(
    (sum, block) => sum + (block.attempts_during_block || 0),
    0,
  );

  const handleUnblock = async (blockId) => {
    try {
      setUnblockingId(blockId);

      const response = await fetch(`${API_BASE}/${blockId}/unblock`, {
        method: "POST",
      });

      if (!response.ok) {
        throw new Error("Unblock request failed");
      }

      await fetchBlocks();
    } catch (err) {
      setError("Failed to unblock IP. Please try again.");
    } finally {
      setUnblockingId(null);
    }
  };

  return (
    <div className="ipbc-container">
      <div className="ipbc-header">
        <div>
          <h2>IP Blocking & Defense Center</h2>
          <p>Monitor temporary blocks and repeat attack attempts.</p>
        </div>

        <button className="ipbc-refresh" onClick={fetchBlocks}>
          ↻ Refresh
        </button>
      </div>

      {error && <div className="ipbc-error">{error}</div>}

      <div className="ipbc-stats">
        <div className="ipbc-stat-card">
          <span className="ipbc-stat-label">Active Blocks</span>
          <strong>{activeBlocks.length}</strong>
        </div>

        <div className="ipbc-stat-card">
          <span className="ipbc-stat-label">Blocked IPs</span>
          <strong>{new Set(activeBlocks.map((b) => b.ip_address)).size}</strong>
        </div>

        <div className="ipbc-stat-card">
          <span className="ipbc-stat-label">Repeat Attempts</span>
          <strong>{totalAttempts}</strong>
        </div>

        <div className="ipbc-stat-card">
          <span className="ipbc-stat-label">Expired Blocks</span>
          <strong>{expiredBlocks.length}</strong>
        </div>
      </div>

      <div className="ipbc-section">
        <h3>Currently Blocked IPs</h3>

        {loading ? (
          <p>Loading block records...</p>
        ) : activeBlocks.length === 0 ? (
          <div className="ipbc-empty">
            <div className="ipbc-empty-icon">🛡️</div>
            <p>No active IP blocks</p>
            <span>Detected high-risk IPs will appear here.</span>
          </div>
        ) : (
          <div className="ipbc-table-wrapper">
            <table className="ipbc-table">
              <thead>
                <tr>
                  <th>IP Address</th>
                  <th>Monitor</th>
                  <th>Risk</th>
                  <th>Attempts</th>
                  <th>Time Left</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {activeBlocks.map((block) => {
                  const remaining = getRemainingTime(block);

                  return (
                    <tr key={block.id}>
                      <td className="ipbc-ip">{block.ip_address}</td>

                      <td>{block.monitor_id}</td>

                      <td className="ipbc-risk">
                        {((block.risk_score || 0) * 100).toFixed(1)}%
                      </td>

                      <td className="ipbc-attempts">
                        {block.attempts_during_block || 0}
                      </td>

                      <td className="ipbc-timer">{formatTime(remaining)}</td>

                      <td>
                        <span className="ipbc-badge active">ACTIVE</span>
                      </td>

                      <td>
                        <button
                          className="ipbc-unblock"
                          onClick={() => handleUnblock(block.id)}
                          disabled={unblockingId === block.id}
                        >
                          {unblockingId === block.id
                            ? "Unblocking..."
                            : "Unblock"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="ipbc-section">
        <h3>Block History</h3>

        {expiredBlocks.length === 0 ? (
          <p className="ipbc-history-empty">
            No expired or manually unblocked records.
          </p>
        ) : (
          <div className="ipbc-history-list">
            {expiredBlocks.map((block) => (
              <div className="ipbc-history-item" key={block.id}>
                <div>
                  <strong>{block.ip_address}</strong>
                  <span>{block.monitor_id}</span>
                </div>

                <div>
                  <span className="ipbc-history-risk">
                    {((block.risk_score || 0) * 100).toFixed(1)}% risk
                  </span>
                  <span className={`ipbc-badge ${block.status.toLowerCase()}`}>
                    {block.status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="ipbc-note">
        <strong>Simulation notice:</strong> IP blocking is simulated at the
        application level. No real firewall rules or network traffic are
        modified.
      </div>
    </div>
  );
}
