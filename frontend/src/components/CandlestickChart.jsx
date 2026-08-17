import React, { useEffect, useRef, useState } from "react";
import { createChart, ColorType, CandlestickSeries, HistogramSeries } from "lightweight-charts";
import { Search, TrendingUp, Clock, RefreshCw, BarChart2 } from "lucide-react";
import { api } from "../api";

export default function CandlestickChart({ currentSymbol, onSelectSymbol }) {
  const chartContainerRef = useRef(null);
  const chartRef = useRef(null);
  const candlestickSeriesRef = useRef(null);
  const volumeSeriesRef = useRef(null);

  const [selectedSymbol, setSelectedSymbol] = useState(currentSymbol || "RELIANCE");
  const [timeframe, setTimeframe] = useState("1m");
  const [stockInfo, setStockInfo] = useState({ symbol: "RELIANCE", name: "Reliance Industries Ltd", sector: "Energy" });
  
  // Stock Search & Autocomplete State
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [isSearching, setIsSearching] = useState(false);
  const [showDropdown, setShowDropdown] = useState(false);

  // Live Price State
  const [latestPrice, setLatestPrice] = useState(null);
  const [priceChange, setPriceChange] = useState({ diff: 0, percent: 0 });

  // Update selected symbol if parent prop changes
  useEffect(() => {
    if (currentSymbol && currentSymbol !== selectedSymbol) {
      setSelectedSymbol(currentSymbol);
    }
  }, [currentSymbol]);

  // Sync stock metadata (name, sector) for the active symbol
  useEffect(() => {
    let isMounted = true;
    const fetchMetadata = async () => {
      try {
        const results = await api.searchStocks(selectedSymbol);
        if (isMounted && results && results.length > 0) {
          const matched = results.find(s => s.symbol === selectedSymbol) || results[0];
          setStockInfo(matched);
        } else if (isMounted) {
          setStockInfo({ symbol: selectedSymbol, name: `${selectedSymbol} Ltd`, sector: "Equity Share" });
        }
      } catch (e) {
        if (isMounted) {
          setStockInfo({ symbol: selectedSymbol, name: `${selectedSymbol} Ltd`, sector: "Equity Share" });
        }
      }
    };
    fetchMetadata();
    return () => { isMounted = false; };
  }, [selectedSymbol]);

  // Handle stock catalog search with debouncing
  useEffect(() => {
    if (!searchQuery.trim()) {
      setSearchResults([]);
      setShowDropdown(false);
      return;
    }

    const timer = setTimeout(async () => {
      setIsSearching(true);
      try {
        const results = await api.searchStocks(searchQuery);
        setSearchResults(results || []);
        setShowDropdown(true);
      } catch (err) {
        console.error("Stock search error:", err);
      } finally {
        setIsSearching(false);
      }
    }, 250);

    return () => clearTimeout(timer);
  }, [searchQuery]);

  // Initialize TradingView Lightweight Chart
  useEffect(() => {
    if (!chartContainerRef.current) return;

    // Create TradingView Chart instance
    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#18181b" }, // dark zinc-900
        textColor: "#a1a1aa", // zinc-400
        fontSize: 12,
        fontFamily: "'Inter', system-ui, sans-serif",
      },
      grid: {
        vertLines: { color: "#27272a" }, // zinc-800
        horzLines: { color: "#27272a" },
      },
      crosshair: {
        mode: 1, // Magnet mode
        vertLine: { color: "#6366f1", width: 1, style: 3 },
        horzLine: { color: "#6366f1", width: 1, style: 3 },
      },
      rightPriceScale: {
        borderColor: "#27272a",
        autoScale: true,
      },
      timeScale: {
        borderColor: "#27272a",
        timeVisible: true,
        secondsVisible: false,
      },
    });

    chartRef.current = chart;

    const seriesOptions = {
      upColor: "#10b981", // Emerald 500
      downColor: "#ef4444", // Red 500
      borderVisible: false,
      wickUpColor: "#10b981",
      wickDownColor: "#ef4444",
    };

    // Add Candlestick Series (supporting lightweight-charts v5 addSeries API)
    const candlestickSeries = typeof chart.addSeries === "function"
      ? chart.addSeries(CandlestickSeries, seriesOptions)
      : typeof chart.addCandlestickSeries === "function"
      ? chart.addCandlestickSeries(seriesOptions)
      : null;

    candlestickSeriesRef.current = candlestickSeries;

    const volumeOptions = {
      color: "#26a69a",
      priceFormat: { type: "volume" },
      priceScaleId: "", // Overlay on main pane
      scaleMargins: { top: 0.8, bottom: 0 },
    };

    // Add Volume Histogram Series
    const volumeSeries = typeof chart.addSeries === "function"
      ? chart.addSeries(HistogramSeries, volumeOptions)
      : typeof chart.addHistogramSeries === "function"
      ? chart.addHistogramSeries(volumeOptions)
      : null;

    volumeSeriesRef.current = volumeSeries;

    // Handle Window Resize
    const handleResize = () => {
      if (chartContainerRef.current) {
        chart.applyOptions({
          width: chartContainerRef.current.clientWidth,
          height: chartContainerRef.current.clientHeight || 650,
        });
      }
    };

    const resizeObserver = new ResizeObserver(handleResize);
    resizeObserver.observe(chartContainerRef.current);
    handleResize();

    return () => {
      resizeObserver.disconnect();
      chart.remove();
    };
  }, []);

  // Fetch Candles & Connect Real-Time Feed
  useEffect(() => {
    let isMounted = true;
    let pollInterval = null;

    const loadCandles = async () => {
      try {
        const data = await api.getCandles(selectedSymbol, timeframe);
        if (!isMounted || !data.candles) return;

        const formattedCandles = data.candles.map((c) => ({
          time: c.time,
          open: c.open,
          high: c.high,
          low: c.low,
          close: c.close,
        }));

        const formattedVolume = data.candles.map((c) => ({
          time: c.time,
          value: c.volume,
          color: c.close >= c.open ? "rgba(16, 185, 129, 0.4)" : "rgba(239, 68, 68, 0.4)",
        }));

        if (candlestickSeriesRef.current) {
          candlestickSeriesRef.current.setData(formattedCandles);
        }
        if (volumeSeriesRef.current) {
          volumeSeriesRef.current.setData(formattedVolume);
        }

        // Set latest price state
        if (formattedCandles.length > 0) {
          const last = formattedCandles[formattedCandles.length - 1];
          const first = formattedCandles[0];
          const diff = last.close - first.open;
          const percent = (diff / first.open) * 100;
          setLatestPrice(last.close);
          setPriceChange({ diff: diff.toFixed(2), percent: percent.toFixed(2) });
        }

        // Fit Content into viewport
        if (chartRef.current) {
          chartRef.current.timeScale().fitContent();
        }
      } catch (err) {
        console.error("Failed to load candlestick data:", err);
      }
    };

    loadCandles();

    // Poll live price updates every 2 seconds to update active open candle
    pollInterval = setInterval(async () => {
      try {
        const priceData = await api.getPrice(selectedSymbol);
        if (!isMounted || !priceData.price) return;

        const currentPrice = priceData.price;
        setLatestPrice(currentPrice);

        const nowSec = Math.floor(Date.now() / 1000);
        const stepSec = timeframe === "5m" ? 300 : timeframe === "15m" ? 900 : timeframe === "1h" ? 3600 : 60;
        const bucketTime = Math.floor(nowSec / stepSec) * stepSec;

        if (candlestickSeriesRef.current) {
          candlestickSeriesRef.current.update({
            time: bucketTime,
            open: currentPrice * 0.999,
            high: currentPrice * 1.001,
            low: currentPrice * 0.998,
            close: currentPrice,
          });
        }
      } catch (e) {
        // Ignore silent tick errors
      }
    }, 2000);

    return () => {
      isMounted = false;
      if (pollInterval) clearInterval(pollInterval);
    };
  }, [selectedSymbol, timeframe]);

  const handleSelectStock = (stock) => {
    setSelectedSymbol(stock.symbol);
    setStockInfo(stock);
    setSearchQuery("");
    setShowDropdown(false);
    if (onSelectSymbol) {
      onSelectSymbol(stock.symbol);
    }
  };

  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl overflow-hidden shadow-2xl flex flex-col h-full">
      {/* Header Bar: Stock Selector & Search */}
      <div className="p-4 bg-zinc-900/90 border-b border-zinc-800 flex flex-wrap items-center justify-between gap-4">
        {/* Left Side: Stock Info & Autocomplete Search */}
        <div className="flex items-center gap-3 relative min-w-[280px]">
          <div className="relative flex-1">
            <div className="relative">
              <Search className="w-4 h-4 text-zinc-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search 2,500+ NSE/BSE stocks (e.g. RELIANCE, TCS)..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onFocus={() => searchQuery.trim() && setShowDropdown(true)}
                className="w-full pl-9 pr-4 py-2 bg-zinc-800/80 border border-zinc-700 rounded-lg text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-indigo-500 transition-colors"
              />
            </div>

            {/* Autocomplete Dropdown List */}
            {showDropdown && searchResults.length > 0 && (
              <div className="absolute top-full left-0 right-0 mt-1 bg-zinc-800 border border-zinc-700 rounded-lg shadow-xl z-50 max-h-64 overflow-y-auto divide-y divide-zinc-700/50">
                {searchResults.map((stock) => (
                  <div
                    key={stock.symbol}
                    onClick={() => handleSelectStock(stock)}
                    className="p-3 hover:bg-zinc-700/60 cursor-pointer flex items-center justify-between transition-colors"
                  >
                    <div>
                      <div className="font-semibold text-zinc-100 text-sm flex items-center gap-2">
                        {stock.symbol}
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-indigo-500/20 text-indigo-400 font-mono">
                          {stock.exchange || "NSE"}
                        </span>
                      </div>
                      <div className="text-xs text-zinc-400 truncate max-w-[220px]">{stock.name}</div>
                    </div>
                    <div className="text-xs text-zinc-500 font-medium">{stock.sector}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Center: Selected Symbol Header & Price Display */}
        <div className="flex items-center gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-lg font-bold text-zinc-100 tracking-tight">{selectedSymbol}</span>
              <span className="text-xs text-zinc-400 hidden sm:inline">
                ({stockInfo.symbol === selectedSymbol ? stockInfo.name : `${selectedSymbol} Ltd`})
              </span>
            </div>
            <div className="text-xs text-zinc-500 font-medium">
              {stockInfo.symbol === selectedSymbol ? stockInfo.sector : "Equity Share"}
            </div>
          </div>

          {latestPrice && (
            <div className="flex items-baseline gap-2">
              <span className="text-xl font-mono font-bold text-white">
                ₹{latestPrice.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
              </span>
              <span
                className={`text-xs font-semibold px-2 py-0.5 rounded flex items-center gap-1 ${
                  priceChange.diff >= 0 ? "bg-emerald-500/20 text-emerald-400" : "bg-rose-500/20 text-rose-400"
                }`}
              >
                {priceChange.diff >= 0 ? "+" : ""}
                {priceChange.diff} ({priceChange.percent}%)
              </span>
            </div>
          )}
        </div>

        {/* Right Side: Timeframe Selector */}
        <div className="flex items-center gap-1 bg-zinc-800 p-1 rounded-lg border border-zinc-700/60">
          {["1m", "5m", "15m", "1h", "1d"].map((tf) => (
            <button
              key={tf}
              onClick={() => setTimeframe(tf)}
              className={`px-3 py-1 text-xs font-medium rounded-md transition-all ${
                timeframe === tf
                  ? "bg-indigo-600 text-white shadow-sm font-semibold"
                  : "text-zinc-400 hover:text-zinc-200 hover:bg-zinc-700/50"
              }`}
            >
              {tf.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {/* Chart Canvas Area */}
      <div style={{ flex: 1, width: "100%", minHeight: "620px", height: "calc(100vh - 240px)", position: "relative", backgroundColor: "#090d16" }} ref={chartContainerRef}>
        {!latestPrice && (
          <div className="absolute inset-0 flex items-center justify-center text-zinc-500 text-sm gap-2">
            <RefreshCw className="w-4 h-4 animate-spin text-indigo-400" /> Loading TradingView Candlestick Engine...
          </div>
        )}
      </div>

      {/* Footer Bar: Controls & Status */}
      <div className="px-4 py-2 bg-zinc-900/80 border-t border-zinc-800 text-xs text-zinc-500 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <BarChart2 className="w-3.5 h-3.5 text-emerald-400" />
          <span>TradingView Lightweight Canvas Engine</span>
          <span className="text-zinc-600">•</span>
          <span className="text-zinc-400">Timeframe: {timeframe.toUpperCase()}</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
          <span className="text-emerald-400 font-medium">Live Market Stream</span>
        </div>
      </div>
    </div>
  );
}
