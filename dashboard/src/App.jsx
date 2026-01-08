
import { useState, useEffect, useRef } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { Play, Square, Activity, DollarSign, BarChart3, Settings } from 'lucide-react';

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042'];

const AuctionFunnel = ({ auction }) => {
  if (!auction) return <div className="card empty-funnel">Latest Auction Flow will appear here...</div>;

  const { bid_request, all_bids, floor, winner } = auction;
  const pub_id = bid_request.app.publisher.id;

  return (
    <div className="card funnel-card">
      <div className="card-header">
        <h3><Activity size={18} /> Deep-Dive: RTB Auction Flow</h3>
        <div className="badge">{pub_id}</div>
      </div>
      <div className="funnel-container">
        {/* Step 1: Publisher Request */}
        <div className="funnel-step publisher">
          <div className="step-label">1. Request</div>
          <div className="node publisher-node">
            <div className="node-title">Publisher</div>
            <div className="node-detail">${floor.toFixed(2)} Floor</div>
          </div>
        </div>

        <div className="funnel-arrow">→</div>

        {/* Step 2: Exchange Broadcast */}
        <div className="funnel-step exchange">
          <div className="step-label">2. Exchange</div>
          <div className="node exchange-node">
            <div className="node-title">Ad Exchange</div>
            <div className="node-detail">Broadcasting...</div>
          </div>
        </div>

        {/* Step 3: DSP Reactions */}
        <div className="funnel-step dsps">
          <div className="step-label">3. DSP Responses</div>
          <div className="dsp-grid">
            {all_bids.map((bid, i) => (
              <div key={i} className={`node dsp-node ${bid.status.toLowerCase()} ${winner && winner.price === bid.price ? 'winner-node' : ''}`}>
                <div className="node-title">{bid.dsp}</div>
                <div className="node-detail">
                  {bid.status === 'VALID' ? `$${bid.price.toFixed(2)}` : bid.status}
                </div>
                {bid.status === 'VALID' && <div className="node-sub">CTR: {(bid.prob * 100).toFixed(1)}%</div>}
              </div>
            ))}
          </div>
        </div>

        <div className="funnel-arrow">←</div>

        {/* Step 4: Win Result */}
        <div className="funnel-step result">
          <div className="step-label">4. Result</div>
          <div className="node result-node">
            {winner ? (
              <>
                <div className="node-title">{winner.dsp} : {winner.algo}</div>
                <div className="node-detail">${winner.price.toFixed(2)}</div>
              </>
            ) : (
              <div className="node-title">NO WINNER</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

const SettingsPanel = ({ dspConfig, onUpdate, onReset }) => {
  return (
    <div className="card settings-panel">
      <div className="card-header">
        <h3><Settings size={18} /> DSP Strategy Control</h3>
        <button className="reset-btn" onClick={onReset}>Reset Budgets</button>
      </div>
      <div className="settings-grid">
        {Object.entries(dspConfig).map(([id, config]) => (
          <div key={id} className="dsp-settings-card">
            <div className="dsp-id">{id}</div>
            <div className="setting-item">
              <label>Budget: ${config.budget.toFixed(1)}</label>
              <input
                type="range" min="1" max="100" step="1"
                value={config.budget}
                onChange={(e) => onUpdate(id, { budget: parseFloat(e.target.value) })}
              />
            </div>
            <div className="setting-item">
              <label>Bid Shading: {(config.shading * 100).toFixed(0)}%</label>
              <input
                type="range" min="0.1" max="1.0" step="0.05"
                value={config.shading}
                onChange={(e) => onUpdate(id, { shading: parseFloat(e.target.value) })}
              />
            </div>
            <div className="dsp-spend-bar">
              <div className="spend-label">Spend: ${config.spend.toFixed(2)}</div>
              <div className="bar-bg">
                <div className="bar-fill" style={{ width: `${Math.min(100, (config.spend / config.budget) * 100)}%` }}></div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

function App() {
  const [isRunning, setIsRunning] = useState(false);
  const [stats, setStats] = useState({
    requests: 0,
    filled: 0,
    revenue: 0.0,
    algoStats: {}
  });
  const [logs, setLogs] = useState([]);
  const [chartData, setChartData] = useState([]);
  const [latestAuction, setLatestAuction] = useState(null);
  const [dspConfig, setDspConfig] = useState({});
  const ws = useRef(null);

  useEffect(() => {
    // Connect WebSocket
    ws.current = new WebSocket("ws://localhost:8001/ws");

    ws.current.onopen = () => {
      console.log("Connected to WS");
      fetchConfig();
    };

    ws.current.onmessage = (event) => {
      const message = JSON.parse(event.data);
      handleEvent(message);
    };

    return () => {
      if (ws.current) ws.current.close();
    };
  }, []);

  const fetchConfig = async () => {
    try {
      const res = await fetch("http://localhost:8001/dsp/config");
      const data = await res.json();
      setDspConfig(data);
    } catch (e) {
      console.error("Failed to fetch config", e);
    }
  };

  const handleEvent = (message) => {
    const { type, data } = message;

    setStats(prev => {
      const newStats = { ...prev };
      if (type === 'FILLED' || type === 'UNFILLED') {
        newStats.requests += 1;
      }

      if (type === 'FILLED') {
        newStats.filled += 1;
        newStats.revenue += data.price;
        newStats.algoStats[data.algo] = (newStats.algoStats[data.algo] || 0) + 1;
      }
      return newStats;
    });

    // Update Latest Auction for Funnel
    if (data.auction_details) {
      setLatestAuction(data.auction_details);
      // Refresh config intermittently to see spend updates
      if (Math.random() > 0.8) fetchConfig();
    }

    // Add to Log
    const logEntry = {
      id: Date.now() + Math.random(),
      type,
      ...data
    };
    setLogs(prev => [logEntry, ...prev].slice(0, 50));

    // Update Chart Data (Rolling window)
    if (type === 'FILLED') {
      setChartData(prev => {
        const newData = [...prev, { time: new Date().toLocaleTimeString(), price: data.price }];
        return newData.slice(-20);
      });
    }
  };

  const updateDspConfig = async (dsp_id, updates) => {
    try {
      await fetch("http://localhost:8001/dsp/config", {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ dsp_id, ...updates })
      });
      setDspConfig(prev => ({
        ...prev,
        [dsp_id]: { ...prev[dsp_id], ...updates }
      }));
    } catch (e) {
      console.error("Failed to update config", e);
    }
  };

  const resetBudgets = async () => {
    try {
      await fetch("http://localhost:8001/dsp/reset", { method: 'POST' });
      fetchConfig();
    } catch (e) {
      console.error("Failed to reset budgets", e);
    }
  };

  const toggleSimulation = async () => {
    const endpoint = isRunning ? "/simulation/stop" : "/simulation/start";
    try {
      await fetch(`http://localhost:8001${endpoint}`, { method: 'POST' });
      setIsRunning(!isRunning);
    } catch (e) {
      console.error("Failed to toggle simulation", e);
    }
  };

  const getAlgoData = () => {
    return Object.entries(stats.algoStats).map(([name, value]) => ({ name, value }));
  };

  return (
    <div className="container">
      <div className="header">
        <h1>Mini AdTech Dashboard</h1>
        <div className="controls">
          <button className={isRunning ? "stop" : ""} onClick={toggleSimulation}>
            {isRunning ? <><Square size={16} /> Stop Simulation</> : <><Play size={16} /> Start Simulation</>}
          </button>
        </div>
      </div>

      <div className="dashboard-grid">
        {/* Row 1: Key Metrics */}
        <div className="card">
          <h3><Activity size={18} /> Requests</h3>
          <div className="stat-value">{stats.requests}</div>
          <div className="sub-stat">Fill Rate: {stats.requests ? ((stats.filled / stats.requests) * 100).toFixed(1) : 0}%</div>
        </div>

        <div className="card">
          <h3><DollarSign size={18} /> Revenue</h3>
          <div className="stat-value">${stats.revenue.toFixed(2)}</div>
          <div className="sub-stat">Avg CPM: {stats.filled ? (stats.revenue / stats.filled).toFixed(2) : 0}</div>
        </div>

        <div className="card">
          <h3><BarChart3 size={18} /> Algorithm Wins</h3>
          <ResponsiveContainer width="100%" height={100}>
            <PieChart>
              <Pie data={getAlgoData()} cx="50%" cy="50%" innerRadius={25} outerRadius={40} paddingAngle={5} dataKey="value">
                {getAlgoData().map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Row 2: Settings Panel */}
        <div style={{ gridColumn: "span 3" }}>
          <SettingsPanel dspConfig={dspConfig} onUpdate={updateDspConfig} onReset={resetBudgets} />
        </div>

        {/* Row 3: Scenario Visualizer (Full Width) */}
        <div style={{ gridColumn: "span 3" }}>
          <AuctionFunnel auction={latestAuction} />
        </div>

        {/* Row 4: Charts & Logs */}
        <div className="card" style={{ gridColumn: "span 2" }}>
          <h3>Winning Bid Prices (Real-time)</h3>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#30363d" />
              <XAxis dataKey="time" hide />
              <YAxis stroke="#8b949e" />
              <Tooltip contentStyle={{ backgroundColor: '#161b22', border: '1px solid #30363d' }} />
              <Line type="monotone" dataKey="price" stroke="#58a6ff" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="card" style={{ gridColumn: "span 1" }}>
          <h3>Live Event Log</h3>
          <div className="log-container">
            {logs.map(log => (
              <div key={log.id} className={`log-entry ${log.type.toLowerCase()}`}>
                <span style={{ opacity: 0.5 }}>[{new Date(log.timestamp * 1000).toLocaleTimeString()}]</span>{' '}
                {log.type === 'FILLED' ? (
                  <span>FILLED ${log.price.toFixed(2)} ({log.algo}) - {log.publisher_id}</span>
                ) : (
                  <span>UNFILLED - {log.publisher_id}</span>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default App
