import React, { useState, useEffect, useRef } from "react";
import { api } from "../api";
import CandlestickChart from "./CandlestickChart";
import { 
  LogOut, Wallet, TrendingUp, Briefcase, Activity, 
  RefreshCw, CheckCircle, XCircle, ArrowUpRight, ArrowDownRight, Info,
  Search, BarChart2, ShieldCheck, Layers, ShoppingBag, ArrowLeft
} from "lucide-react";

export default function Dashboard({ onLogout }) {
  // Navigation State
  const [activeTab, setActiveTab] = useState("market"); // "market" | "portfolio" | "chart"
  const [selectedStockSymbol, setSelectedStockSymbol] = useState("RELIANCE");
  
  // Stock Directory State
  const [stockCatalog, setStockCatalog] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedSector, setSelectedSector] = useState("ALL");
  const [catalogLoading, setCatalogLoading] = useState(false);

  // Portfolio & History State
  const [balance, setBalance] = useState(0);
  const [holdings, setHoldings] = useState([]);
  const [history, setHistory] = useState([]);
  const [healthStatus, setHealthStatus] = useState("checking");

  // Trading Desk State
  const [activePrice, setActivePrice] = useState(0);
  const [tradeSide, setTradeSide] = useState("BUY");
  const [quantity, setQuantity] = useState(1);
  const [tradeLoading, setTradeLoading] = useState(false);
  const [tradeError, setTradeError] = useState("");
  const [tradeSuccess, setTradeSuccess] = useState("");

  const pollIntervalRef = useRef(null);

  // Fetch initial data and stock catalog on mount
  useEffect(() => {
    fetchPortfolioData();
    checkSystemHealth();
    loadStockCatalog("");

    pollIntervalRef.current = setInterval(() => {
      fetchPortfolioData();
      checkSystemHealth();
    }, 4000);

    return () => {
      if (pollIntervalRef.current) clearInterval(pollIntervalRef.current);
    };
  }, []);

  // Fetch stock catalog with debounced search
  useEffect(() => {
    const timer = setTimeout(() => {
      loadStockCatalog(searchQuery);
    }, 250);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  // Update active price when selected stock changes
  useEffect(() => {
    if (selectedStockSymbol) {
      fetchStockPrice(selectedStockSymbol);
    }
  }, [selectedStockSymbol]);

  const loadStockCatalog = async (query = "") => {
    setCatalogLoading(true);
    try {
      const stocks = await api.searchStocks(query);
      setStockCatalog(stocks || []);
    } catch (e) {
      console.error("Failed to search stock catalog:", e);
    } finally {
      setCatalogLoading(false);
    }
  };

  const fetchPortfolioData = async () => {
    try {
      const balData = await api.getBalance();
      setBalance(parseFloat(balData.balance) || 0.0);

      const holdData = await api.getHoldings();
      setHoldings(holdData || []);

      const histData = await api.getHistory();
      setHistory(histData || []);
    } catch (e) {
      console.error("Failed to load portfolio details:", e.message);
    }
  };

  const checkSystemHealth = async () => {
    try {
      const health = await fetch("http://localhost:8000/health").then(res => res.json());
      setHealthStatus(health.status === "healthy" ? "online" : "degraded");
    } catch (e) {
      setHealthStatus("offline");
    }
  };

  const fetchStockPrice = async (symbol) => {
    try {
      const res = await api.getPrice(symbol);
      if (res && res.price) {
        setActivePrice(parseFloat(res.price));
      }
    } catch (e) {
      console.warn("Failed to fetch price for", symbol);
    }
  };

  const handleOpenStockChart = (symbol) => {
    setSelectedStockSymbol(symbol);
    fetchStockPrice(symbol);
    setActiveTab("chart");
    setTradeError("");
    setTradeSuccess("");
  };

  const handlePlaceOrder = async (e) => {
    e.preventDefault();
    setTradeError("");
    setTradeSuccess("");
    setTradeLoading(true);

    try {
      const response = await api.placeOrder(selectedStockSymbol, tradeSide, quantity);
      setTradeSuccess(`Order executed! ID: ${response.id.substring(0, 8)}`);
      
      // Refresh portfolio details
      await fetchPortfolioData();
      setQuantity(1);
    } catch (err) {
      setTradeError(err.message || "Order placement failed.");
    } finally {
      setTradeLoading(false);
    }
  };

  const handleLogoutClick = async () => {
    try {
      await api.logout();
      onLogout();
    } catch (e) {
      onLogout();
    }
  };

  // Check if current user holds shares of selected stock
  const currentHolding = holdings.find(h => h.symbol === selectedStockSymbol);
  const sharesOwned = currentHolding ? currentHolding.quantity : 0;

  // Compute portfolio valuations
  const holdingsValuation = holdings.reduce((total, item) => {
    const estPrice = item.symbol === selectedStockSymbol ? activePrice : (activePrice > 0 ? activePrice * 0.95 : 1000);
    return total + item.quantity * estPrice;
  }, 0);

  const totalPortfolioValue = balance + holdingsValuation;

  // Transaction charges calculation
  const transactionValue = (activePrice > 0 ? activePrice : 1000) * quantity;
  const rawBrokerage = transactionValue * 0.0003;
  const brokerage = rawBrokerage > 20.0 ? 20.0 : rawBrokerage;
  const stt = transactionValue * 0.001;
  const exchangeCharges = transactionValue * 0.0000345;
  const gst = (brokerage + exchangeCharges) * 0.18;
  const sebiFees = transactionValue * 0.000001;
  const stampDuty = tradeSide === "BUY" ? transactionValue * 0.00015 : 0.0;
  const estimatedCharges = brokerage + stt + exchangeCharges + gst + sebiFees + stampDuty;
  const estimatedTotal = tradeSide === "BUY" ? (transactionValue + estimatedCharges) : (transactionValue - estimatedCharges);

  // Sector filtering
  const filteredStocks = stockCatalog.filter(stock => {
    if (selectedSector === "ALL") return true;
    if (selectedSector === "NIFTY_50") return stock.symbol.startsWith("NIFTY") || ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "BHARTIARTL", "ITC", "TATAMOTORS"].includes(stock.symbol);
    return (stock.sector || "").toUpperCase().includes(selectedSector.toUpperCase());
  });

  return (
    <div style={styles.appContainer}>
      
      {/* Navbar Header */}
      <header style={styles.navbar}>
        <div style={styles.navLeft}>
          {/* Logo */}
          <div style={styles.logoWrapper} onClick={() => setActiveTab("market")}>
            <div style={styles.logoIcon}>
              <TrendingUp size={20} color="#ffffff" />
            </div>
            <span style={styles.logoText}>QuickTrade</span>
          </div>

          {/* Tab Navigation Pill Buttons */}
          <nav style={styles.navTabs}>
            <button
              onClick={() => setActiveTab("market")}
              className={`nav-tab-btn ${activeTab === "market" ? "active" : ""}`}
            >
              <BarChart2 size={16} /> Stocks & Market Watch
            </button>
            <button
              onClick={() => setActiveTab("chart")}
              className={`nav-tab-btn ${activeTab === "chart" ? "active" : ""}`}
            >
              <Activity size={16} /> Live Chart & Desk ({selectedStockSymbol})
            </button>
            <button
              onClick={() => setActiveTab("portfolio")}
              className={`nav-tab-btn ${activeTab === "portfolio" ? "active" : ""}`}
            >
              <Briefcase size={16} /> Portfolio ({holdings.length})
            </button>
          </nav>
        </div>

        {/* Right side: Balance badge & Account menu */}
        <div style={styles.navRight}>
          {/* Cash Balance Display */}
          <div style={styles.balanceBadge}>
            <Wallet size={16} />
            <span>₹{balance.toLocaleString("en-IN", { minimumFractionDigits: 2 })} Cash</span>
          </div>

          {/* Gateway Status Badge */}
          <div style={styles.statusContainer}>
            <span style={{
              ...styles.statusDot,
              backgroundColor: healthStatus === "online" ? "var(--color-success)" : "var(--color-danger)"
            }} />
            <span style={styles.statusLabel}>{healthStatus}</span>
          </div>

          <button onClick={handleLogoutClick} className="btn btn-secondary" style={{ padding: "0.4rem 0.85rem", fontSize: "0.8rem" }}>
            <LogOut size={14} /> Sign Out
          </button>
        </div>
      </header>

      {/* Main Content View */}
      <main style={styles.mainContent}>

        {/* TAB 1: MARKET WATCH & ALL STOCKS DIRECTORY */}
        {activeTab === "market" && (
          <div className="animate-fade-in" style={styles.tabSection}>
            
            {/* Market Header Banner */}
            <div className="glass-card" style={styles.heroBanner}>
              <div>
                <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", flexWrap: "wrap" }}>
                  <h1 style={styles.heroTitle}>NSE & BSE Equities Directory</h1>
                  <span className="badge badge-brand">2,500+ Listed Equities</span>
                </div>
                <p style={styles.heroSubtitle}>
                  Select any stock symbol to launch its interactive TradingView Candlestick Chart & Order Execution Desk.
                </p>
              </div>

              {/* Search Bar */}
              <div style={styles.searchWrapper}>
                <Search size={16} style={styles.searchIcon} />
                <input
                  type="text"
                  placeholder="Search symbol or company (e.g. RELIANCE, TCS)..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="form-input"
                  style={{ paddingLeft: "2.5rem" }}
                />
              </div>
            </div>

            {/* Category Filter Pills */}
            <div style={styles.filterRow}>
              {[
                { id: "ALL", label: "All Equities" },
                { id: "NIFTY_50", label: "🔥 Nifty 50 Bluechips" },
                { id: "INFORMATION TECHNOLOGY", label: "💻 IT & Tech" },
                { id: "BANKING", label: "🏦 Banking & Finance" },
                { id: "AUTOMOBILES", label: "🚗 Automobiles" },
                { id: "ENERGY", label: "⚡ Energy & Oil" },
                { id: "PHARMACEUTICALS", label: "💊 Pharmaceuticals" },
              ].map((cat) => (
                <button
                  key={cat.id}
                  onClick={() => setSelectedSector(cat.id)}
                  className={`filter-pill ${selectedSector === cat.id ? "active" : ""}`}
                >
                  {cat.label}
                </button>
              ))}
            </div>

            {/* Stocks Grid Table */}
            <div className="glass-card" style={{ padding: 0, overflow: "hidden" }}>
              <div style={{ overflowX: "auto" }}>
                <table className="custom-table">
                  <thead>
                    <tr>
                      <th>Symbol & Exchange</th>
                      <th>Company Name</th>
                      <th>Sector</th>
                      <th>Portfolio Status</th>
                      <th style={{ textAlign: "right" }}>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredStocks.map((stock) => {
                      const owned = holdings.find((h) => h.symbol === stock.symbol);
                      return (
                        <tr
                          key={stock.symbol}
                          className="table-row-hover"
                          onClick={() => handleOpenStockChart(stock.symbol)}
                        >
                          <td style={{ fontWeight: 700, fontFamily: "monospace" }}>
                            <span style={{ fontSize: "0.95rem" }}>{stock.symbol}</span>
                            <span className="badge badge-brand" style={{ marginLeft: "0.5rem" }}>
                              {stock.exchange || "NSE"}
                            </span>
                          </td>
                          <td style={{ fontWeight: 500 }}>{stock.name}</td>
                          <td style={{ color: "var(--text-secondary)", fontSize: "0.8rem" }}>{stock.sector || "Equity"}</td>
                          <td>
                            {owned ? (
                              <span className="badge badge-success">
                                <ShieldCheck size={14} /> {owned.quantity} Shares Owned
                              </span>
                            ) : (
                              <span style={{ color: "var(--text-muted)" }}>—</span>
                            )}
                          </td>
                          <td style={{ textAlign: "right" }}>
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                handleOpenStockChart(stock.symbol);
                              }}
                              className="btn btn-primary"
                              style={{ padding: "0.4rem 0.85rem", fontSize: "0.75rem" }}
                            >
                              <BarChart2 size={14} /> View Chart & Trade ↗
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {filteredStocks.length === 0 && (
                <div style={styles.emptyState}>
                  <Info size={24} />
                  <span>No stocks found matching "{searchQuery}". Try searching another symbol or sector.</span>
                </div>
              )}
            </div>

          </div>
        )}

        {/* TAB 2: LIVE CANDLESTICK CHART & EMBEDDED ORDER DESK */}
        {activeTab === "chart" && (
          <div className="animate-fade-in" style={styles.tabSection}>
            {/* Top Back Navigation Bar */}
            <div style={styles.chartHeaderNav}>
              <button
                onClick={() => setActiveTab("market")}
                className="btn btn-secondary"
                style={{ padding: "0.45rem 0.9rem", fontSize: "0.8rem" }}
              >
                <ArrowLeft size={16} /> Back to Stocks Directory
              </button>

              {sharesOwned > 0 && (
                <span className="badge badge-success" style={{ padding: "0.45rem 0.9rem", fontSize: "0.8rem" }}>
                  <ShieldCheck size={16} /> You own {sharesOwned} shares of {selectedStockSymbol} in your portfolio
                </span>
              )}
            </div>

            {/* Split Screen Grid: Left = Chart, Right = Embedded Trading Desk */}
            <div style={styles.chartGrid}>
              
              {/* Left Column: TradingView Lightweight Chart (Spans 3/4 Width & Full Screen Height) */}
              <div style={{ flex: 3, minWidth: "600px", minHeight: "650px", height: "calc(100vh - 180px)" }}>
                <CandlestickChart
                  currentSymbol={selectedStockSymbol}
                  onSelectSymbol={(sym) => {
                    setSelectedStockSymbol(sym);
                    fetchStockPrice(sym);
                  }}
                />
              </div>

              {/* Right Column: Embedded Order Desk */}
              <div className="glass-card" style={styles.orderDesk}>
                <div>
                  <div style={styles.deskHeader}>
                    <div>
                      <h2 style={{ fontSize: "1.1rem", fontWeight: 700, display: "flex", alignItems: "center", gap: "0.5rem" }}>
                        <ShoppingBag size={18} color="var(--color-brand)" /> Order Execution Desk
                      </h2>
                      <div style={{ fontSize: "0.8rem", color: "var(--text-secondary)", marginTop: "0.2rem" }}>
                        Asset: <strong style={{ color: "var(--text-primary)" }}>{selectedStockSymbol}</strong>
                      </div>
                    </div>
                    {activePrice > 0 && (
                      <div style={{ textAlign: "right" }}>
                        <div style={{ fontFamily: "monospace", fontSize: "1.1rem", fontWeight: 700, color: "var(--color-success)" }}>
                          ₹{activePrice.toFixed(2)}
                        </div>
                        <div style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>Live Price</div>
                      </div>
                    )}
                  </div>

                  {/* BUY / SELL Switch */}
                  <div style={styles.sideToggleGrid}>
                    <button
                      type="button"
                      onClick={() => setTradeSide("BUY")}
                      className={`btn ${tradeSide === "BUY" ? "btn-success" : "btn-secondary"}`}
                      style={{ width: "100%", padding: "0.65rem 0" }}
                    >
                      BUY / LONG
                    </button>
                    <button
                      type="button"
                      onClick={() => setTradeSide("SELL")}
                      className={`btn ${tradeSide === "SELL" ? "btn-danger" : "btn-secondary"}`}
                      style={{ width: "100%", padding: "0.65rem 0" }}
                    >
                      SELL / SHORT
                    </button>
                  </div>

                  {/* Notifications */}
                  {tradeError && (
                    <div style={styles.errorAlert}>
                      <XCircle size={16} />
                      <span>{tradeError}</span>
                    </div>
                  )}
                  {tradeSuccess && (
                    <div style={styles.successAlert}>
                      <CheckCircle size={16} />
                      <span>{tradeSuccess}</span>
                    </div>
                  )}

                  <form onSubmit={handlePlaceOrder} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                    <div>
                      <label style={styles.inputLabel}>Quantity (Lots)</label>
                      <input
                        type="number"
                        min="1"
                        step="1"
                        value={quantity}
                        onChange={(e) => setQuantity(Math.max(1, parseInt(e.target.value) || 1))}
                        className="form-input"
                        required
                      />
                    </div>

                    {/* Transaction Cost Breakdown */}
                    <div style={styles.costBox}>
                      <div style={styles.costRow}>
                        <span style={{ color: "var(--text-secondary)" }}>Transaction Value</span>
                        <span style={{ fontFamily: "monospace", color: "var(--text-primary)" }}>₹{transactionValue.toFixed(2)}</span>
                      </div>
                      <div style={styles.costRow}>
                        <span style={{ color: "var(--text-secondary)" }}>Est. Brokerage & Taxes</span>
                        <span style={{ fontFamily: "monospace", color: "var(--text-primary)" }}>+₹{estimatedCharges.toFixed(2)}</span>
                      </div>
                      <div style={{ height: "1px", backgroundColor: "var(--border-light)", margin: "0.25rem 0" }} />
                      <div style={{ ...styles.costRow, fontWeight: 700 }}>
                        <span>{tradeSide === "BUY" ? "Total Cost" : "Net Payout"}</span>
                        <span style={{ fontFamily: "monospace", color: "var(--color-brand)", fontSize: "0.95rem" }}>
                          ₹{estimatedTotal.toFixed(2)}
                        </span>
                      </div>
                    </div>

                    <button
                      type="submit"
                      disabled={tradeLoading || activePrice === 0}
                      className={`btn ${tradeSide === "BUY" ? "btn-success" : "btn-danger"}`}
                      style={{ width: "100%", padding: "0.85rem 0", fontSize: "0.9rem" }}
                    >
                      {tradeLoading ? (
                        <RefreshCw size={18} className="animate-spin" />
                      ) : (
                        `Execute ${tradeSide} Order for ${selectedStockSymbol}`
                      )}
                    </button>
                  </form>
                </div>

                {/* Sell All Quick Action */}
                {sharesOwned > 0 && (
                  <div style={{ marginTop: "1.5rem", paddingTop: "1rem", borderTop: "1px solid var(--border-light)" }}>
                    <button
                      onClick={() => {
                        setTradeSide("SELL");
                        setQuantity(sharesOwned);
                      }}
                      className="btn btn-secondary"
                      style={{ width: "100%", fontSize: "0.75rem", color: "var(--color-danger)" }}
                    >
                      Quick Select All {sharesOwned} Shares to Sell
                    </button>
                  </div>
                )}
              </div>

            </div>
          </div>
        )}

        {/* TAB 3: PORTFOLIO & HOLDINGS */}
        {activeTab === "portfolio" && (
          <div className="animate-fade-in" style={styles.tabSection}>
            
            {/* Portfolio Summary Metrics */}
            <div style={styles.metricsGrid}>
              <div className="glass-card">
                <div style={styles.metricHeader}>
                  <span>Available Cash Balance</span>
                  <Wallet size={18} color="var(--color-brand)" />
                </div>
                <div style={styles.metricValue}>
                  ₹{balance.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                </div>
              </div>

              <div className="glass-card">
                <div style={styles.metricHeader}>
                  <span>Holdings Valuation</span>
                  <Briefcase size={18} color="var(--color-success)" />
                </div>
                <div style={{ ...styles.metricValue, color: "var(--color-success)" }}>
                  ₹{holdingsValuation.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                </div>
              </div>

              <div className="glass-card">
                <div style={styles.metricHeader}>
                  <span>Total Net Asset Value</span>
                  <TrendingUp size={18} color="#a855f7" />
                </div>
                <div style={{ ...styles.metricValue, color: "#c084fc" }}>
                  ₹{totalPortfolioValue.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                </div>
              </div>
            </div>

            {/* Holdings Table */}
            <div className="glass-card" style={{ padding: "1.5rem" }}>
              <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "1rem", display: "flex", itemsCenter: "center", gap: "0.5rem" }}>
                <Briefcase size={18} color="var(--color-brand)" /> Portfolio Holdings ({holdings.length})
              </h2>

              {holdings.length > 0 ? (
                <div style={{ overflowX: "auto" }}>
                  <table className="custom-table">
                    <thead>
                      <tr>
                        <th>Symbol</th>
                        <th>Shares Owned</th>
                        <th>Unit Price (Est)</th>
                        <th>Total Value</th>
                        <th style={{ textAlign: "right" }}>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {holdings.map((hold) => {
                        const unitPrice = hold.symbol === selectedStockSymbol ? activePrice : 1000;
                        const totalVal = hold.quantity * unitPrice;
                        return (
                          <tr key={hold.symbol}>
                            <td style={{ fontWeight: 700, fontFamily: "monospace", fontSize: "0.95rem" }}>{hold.symbol}</td>
                            <td style={{ fontWeight: 600 }}>{hold.quantity} Lots</td>
                            <td style={{ fontFamily: "monospace" }}>₹{unitPrice.toFixed(2)}</td>
                            <td style={{ fontFamily: "monospace", fontWeight: 700, color: "var(--color-success)" }}>
                              ₹{totalVal.toFixed(2)}
                            </td>
                            <td style={{ textAlign: "right" }}>
                              <div style={{ display: "flex", gap: "0.5rem", justifyContent: "flex-end" }}>
                                <button
                                  onClick={() => handleOpenStockChart(hold.symbol)}
                                  className="btn btn-primary"
                                  style={{ padding: "0.35rem 0.75rem", fontSize: "0.75rem" }}
                                >
                                  <BarChart2 size={14} /> View Chart
                                </button>
                                <button
                                  onClick={() => {
                                    handleOpenStockChart(hold.symbol);
                                    setTradeSide("SELL");
                                    setQuantity(hold.quantity);
                                  }}
                                  className="btn btn-danger"
                                  style={{ padding: "0.35rem 0.75rem", fontSize: "0.75rem" }}
                                >
                                  Sell Position
                                </button>
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div style={styles.emptyState}>
                  <Info size={24} />
                  <span>You do not hold any active stock positions. Explore the Market tab to place your first order.</span>
                </div>
              )}
            </div>

            {/* Order History */}
            <div className="glass-card" style={{ padding: "1.5rem" }}>
              <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "1rem", display: "flex", itemsCenter: "center", gap: "0.5rem" }}>
                <Activity size={18} color="var(--color-brand)" /> Transaction History
              </h2>

              {history.length > 0 ? (
                <div style={{ overflowX: "auto" }}>
                  <table className="custom-table">
                    <thead>
                      <tr>
                        <th>Side</th>
                        <th>Symbol</th>
                        <th>Quantity</th>
                        <th>Execution Price</th>
                        <th>Status</th>
                        <th style={{ textAlign: "right" }}>Timestamp</th>
                      </tr>
                    </thead>
                    <tbody>
                      {history.slice(0, 15).map((order) => (
                        <tr key={order.id}>
                          <td>
                            <span className={order.side === "BUY" ? "badge badge-success" : "badge badge-danger"}>
                              {order.side}
                            </span>
                          </td>
                          <td style={{ fontWeight: 700, fontFamily: "monospace" }}>{order.symbol}</td>
                          <td>{order.quantity} Lots</td>
                          <td style={{ fontFamily: "monospace" }}>₹{parseFloat(order.price).toFixed(2)}</td>
                          <td>
                            <span style={{
                              fontWeight: 600,
                              fontSize: "0.8rem",
                              color: order.status === "COMPLETED" ? "var(--color-success)" : order.status === "PENDING" ? "var(--color-warning)" : "var(--color-danger)"
                            }}>
                              {order.status}
                            </span>
                          </td>
                          <td style={{ textAlign: "right", fontSize: "0.75rem", color: "var(--text-muted)" }}>
                            {new Date(order.created_at).toLocaleTimeString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div style={styles.emptyState}>No transaction history found.</div>
              )}
            </div>

          </div>
        )}

      </main>
    </div>
  );
}

// Inline CSS Styles for robust rendering across all browsers
const styles = {
  appContainer: {
    minHeight: "100vh",
    display: "flex",
    flexDirection: "column",
    backgroundColor: "var(--bg-main)",
  },
  navbar: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "0.75rem 1.5rem",
    backgroundColor: "rgba(15, 23, 42, 0.9)",
    borderBottom: "1px solid var(--border-light)",
    position: "sticky",
    top: 0,
    zIndex: 40,
    backdropFilter: "blur(12px)",
  },
  navLeft: {
    display: "flex",
    alignItems: "center",
    gap: "2rem",
  },
  logoWrapper: {
    display: "flex",
    alignItems: "center",
    gap: "0.65rem",
    cursor: "pointer",
  },
  logoIcon: {
    width: "36px",
    height: "36px",
    borderRadius: "10px",
    background: "linear-gradient(135deg, #6366f1 0%, #3b82f6 100%)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    boxShadow: "0 4px 14px rgba(99, 102, 241, 0.3)",
  },
  logoText: {
    fontFamily: "var(--font-display)",
    fontSize: "1.4rem",
    fontWeight: 800,
    background: "linear-gradient(90deg, #818cf8, #a5b4fc)",
    WebkitBackgroundClip: "text",
    WebkitTextFillColor: "transparent",
  },
  navTabs: {
    display: "flex",
    alignItems: "center",
    gap: "0.35rem",
    backgroundColor: "rgba(0, 0, 0, 0.3)",
    padding: "0.25rem",
    borderRadius: "10px",
    border: "1px solid var(--border-light)",
  },
  navRight: {
    display: "flex",
    alignItems: "center",
    gap: "1.25rem",
  },
  balanceBadge: {
    display: "flex",
    alignItems: "center",
    gap: "0.5rem",
    padding: "0.4rem 0.85rem",
    backgroundColor: "rgba(16, 185, 129, 0.12)",
    border: "1px solid rgba(16, 185, 129, 0.25)",
    borderRadius: "8px",
    color: "var(--color-success)",
    fontSize: "0.8rem",
    fontWeight: 600,
  },
  statusContainer: {
    display: "flex",
    alignItems: "center",
    gap: "0.4rem",
  },
  statusDot: {
    width: "7px",
    height: "7px",
    borderRadius: "50%",
    boxShadow: "0 0 8px currentColor",
  },
  statusLabel: {
    fontSize: "0.7rem",
    color: "var(--text-muted)",
    textTransform: "uppercase",
    fontWeight: 700,
    letterSpacing: "0.05em",
  },
  mainContent: {
    maxWidth: "1400px",
    width: "100%",
    margin: "0 auto",
    padding: "1.5rem",
    flex: 1,
  },
  tabSection: {
    display: "flex",
    flexDirection: "column",
    gap: "1.5rem",
  },
  heroBanner: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    gap: "1.5rem",
    flexWrap: "wrap",
  },
  heroTitle: {
    fontSize: "1.5rem",
    fontWeight: 800,
    fontFamily: "var(--font-display)",
    color: "var(--text-primary)",
  },
  heroSubtitle: {
    fontSize: "0.8rem",
    color: "var(--text-secondary)",
    marginTop: "0.25rem",
  },
  searchWrapper: {
    position: "relative",
    width: "100%",
    maxWidth: "380px",
  },
  searchIcon: {
    position: "absolute",
    left: "0.85rem",
    top: "50%",
    transform: "translateY(-50%)",
    color: "var(--text-muted)",
  },
  filterRow: {
    display: "flex",
    alignItems: "center",
    gap: "0.5rem",
    overflowX: "auto",
    paddingBottom: "0.25rem",
  },
  emptyState: {
    padding: "3rem",
    textAlign: "center",
    color: "var(--text-muted)",
    fontSize: "0.85rem",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    gap: "0.5rem",
  },
  chartHeaderNav: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
  },
  chartGrid: {
    display: "flex",
    gap: "1.5rem",
    flexWrap: "wrap",
  },
  orderDesk: {
    flex: 1,
    minWidth: "320px",
    display: "flex",
    flexDirection: "column",
    justifyContent: "space-between",
  },
  deskHeader: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    borderBottom: "1px solid var(--border-light)",
    paddingBottom: "1rem",
    marginBottom: "1.25rem",
  },
  sideToggleGrid: {
    display: "grid",
    gridTemplateColumns: "1fr 1fr",
    gap: "0.5rem",
    marginBottom: "1.25rem",
  },
  inputLabel: {
    fontSize: "0.75rem",
    fontWeight: 600,
    color: "var(--text-secondary)",
    marginBottom: "0.35rem",
    display: "block",
  },
  costBox: {
    backgroundColor: "rgba(0, 0, 0, 0.3)",
    border: "1px solid var(--border-light)",
    borderRadius: "10px",
    padding: "1rem",
    display: "flex",
    flexDirection: "column",
    gap: "0.5rem",
    fontSize: "0.8rem",
  },
  costRow: {
    display: "flex",
    justifyContent: "space-between",
  },
  errorAlert: {
    backgroundColor: "rgba(244, 63, 94, 0.12)",
    border: "1px solid rgba(244, 63, 94, 0.3)",
    color: "var(--color-danger)",
    padding: "0.75rem",
    borderRadius: "10px",
    fontSize: "0.8rem",
    display: "flex",
    alignItems: "center",
    gap: "0.5rem",
    marginBottom: "1rem",
  },
  successAlert: {
    backgroundColor: "rgba(16, 185, 129, 0.12)",
    border: "1px solid rgba(16, 185, 129, 0.3)",
    color: "var(--color-success)",
    padding: "0.75rem",
    borderRadius: "10px",
    fontSize: "0.8rem",
    display: "flex",
    alignItems: "center",
    gap: "0.5rem",
    marginBottom: "1rem",
  },
  metricsGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))",
    gap: "1.5rem",
  },
  metricHeader: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    fontSize: "0.8rem",
    fontWeight: 600,
    color: "var(--text-secondary)",
    marginBottom: "0.5rem",
  },
  metricValue: {
    fontFamily: "var(--font-display)",
    fontSize: "1.6rem",
    fontWeight: 700,
    letterSpacing: "-0.01em",
  },
};
