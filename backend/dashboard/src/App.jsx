import React, { useState, useEffect } from 'react'
import { io } from 'socket.io-client'

function App() {
  const [authenticated, setAuthenticated] = useState(false)
  const [socket, setSocket] = useState(null)
  const [activeTab, setActiveTab] = useState('dashboard')
  const [dashboardData, setDashboardData] = useState({
    status: 'disconnected',
    is_running: false,
    ai_training: false,
    ai_activated: false,
    recent_trades: [],
    market_data: {},
    performance_metrics: {},
    system_logs: [],
    portfolio_balance: 10000,
    ai_metrics: {
      training_progress: 0,
      training_status: 'idle'
    },
    bot_config: {},
    price_history: [],
    total_trades: 0,
    total_profit: 0,
    risk_metrics: {
      current_drawdown: 0.0,
      max_drawdown: 0.0,
      sharpe_ratio: 0.0,
      win_rate: 0.0
    }
  })
  const [tradeHistory, setTradeHistory] = useState([])
  const [priceHistory, setPriceHistory] = useState([])
  const [aiPerformance, setAiPerformance] = useState({})
  const [systemLogs, setSystemLogs] = useState([])
  const [technicalData, setTechnicalData] = useState({})
  const [marketOverview, setMarketOverview] = useState({})
  const [connectionError, setConnectionError] = useState('')
  const [toasts, setToasts] = useState([])

  const API_BASE = 'http://localhost:8000'

  // Debug state changes
  useEffect(() => {
    console.log('🔄 Dashboard data updated:', {
      status: dashboardData.status,
      is_running: dashboardData.is_running,
      ai_activated: dashboardData.ai_activated,
      ai_training: dashboardData.ai_training
    })
  }, [dashboardData.status, dashboardData.is_running, dashboardData.ai_activated, dashboardData.ai_training])

  const addToast = (message, type = 'info') => {
    const id = Date.now() + Math.random()
    setToasts(prev => [...prev, { id, message, type }])
    setTimeout(() => {
      setToasts(prev => prev.filter(toast => toast.id !== id))
    }, 5000)
  }

  // Fetch market overview data
  const fetchMarketOverview = async () => {
    try {
      const symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XMRUSDT']
      const overview = {}
      
      for (const symbol of symbols) {
        try {
          const response = await fetch(`${API_BASE}/api/technical-analysis/${symbol}`)
          if (response.ok) {
            const data = await response.json()
            overview[symbol] = {
              symbol: symbol,
              price: data.price,
              change: data.indicators?.trend?.trend_strength || 0,
              volume: data.indicators?.volume?.current_volume || 0,
              rsi: data.indicators?.momentum?.rsi || 50,
              signals: data.signals || []
            }
          }
        } catch (error) {
          console.error(`Error fetching ${symbol}:`, error)
          // Fallback data
          overview[symbol] = {
            symbol: symbol,
            price: getDefaultPrice(symbol),
            change: (Math.random() - 0.5) * 10,
            volume: Math.random() * 1000000,
            rsi: 50 + (Math.random() - 0.5) * 20,
            signals: []
          }
        }
      }
      
      setMarketOverview(overview)
    } catch (error) {
      console.error('Error fetching market overview:', error)
    }
  }

  const getDefaultPrice = (symbol) => {
    const prices = {
      'BTCUSDT': 50000 + (Math.random() - 0.5) * 2000,
      'ETHUSDT': 3000 + (Math.random() - 0.5) * 200,
      'BNBUSDT': 500 + (Math.random() - 0.5) * 50,
      'SOLUSDT': 100 + (Math.random() - 0.5) * 10,
      'XMRUSDT': 150 + (Math.random() - 0.5) * 15
    }
    return prices[symbol] || 1000
  }

  useEffect(() => {
    if (authenticated) {
      console.log('🔌 Connecting to API...')
      setConnectionError('')
      
      fetchInitialData()
      fetchMarketOverview() // Fetch market data on connect
      
      const newSocket = io(API_BASE, {
        transports: ['websocket', 'polling'],
        timeout: 10000,
        reconnectionAttempts: 5,
        reconnectionDelay: 1000,
        forceNew: true
      })
      
      setSocket(newSocket)

      newSocket.on('connect', () => {
        console.log('✅ WebSocket connected successfully')
        console.log('Socket ID:', newSocket.id)
        setConnectionError('')
        addToast('Connected to professional trading bot', 'success')
      })

      newSocket.on('disconnect', (reason) => {
        console.log('❌ WebSocket disconnected:', reason)
        setConnectionError('Connection lost - reconnecting...')
        addToast('Connection lost - reconnecting...', 'error')
      })

      newSocket.on('connect_error', (error) => {
        console.error('❌ WebSocket connection error:', error)
        setConnectionError('Real-time updates disabled - Check if API is running on port 8000')
        addToast('Connection error - check API server', 'error')
      })

      newSocket.on('bot_status_update', (status) => {
        console.log('📡 Bot status update received:', status)
        setDashboardData(prev => ({ 
          ...prev, 
          status: status.status,
          is_running: status.is_running 
        }))
        
        if (status.status === 'connected') {
          addToast('🤖 Professional trading bot started', 'success')
        } else {
          addToast('🤖 Trading bot stopped', 'warning')
        }
      })

      newSocket.on('new_trade', (trade) => {
        console.log('📡 New trade received:', trade)
        setDashboardData(prev => ({
          ...prev,
          recent_trades: [trade, ...prev.recent_trades].slice(0, 10),
          total_trades: prev.total_trades + 1,
          total_profit: prev.total_profit + trade.profit
        }))
        
        const tradeType = trade.real_trade ? 'REAL' : 'DEMO'
        addToast(`🔄 ${tradeType} Trade: ${trade.symbol} ${trade.action} | P&L: $${trade.profit}`, 'info')
      })

      newSocket.on('market_data_update', (marketData) => {
        console.log('📡 Market data update received')
        setDashboardData(prev => ({ ...prev, market_data: marketData }))
        // Also update market overview when market data updates
        fetchMarketOverview()
      })

      newSocket.on('portfolio_update', (data) => {
        console.log('📡 Portfolio update received:', data)
        setDashboardData(prev => ({ ...prev, portfolio_balance: data.balance }))
      })

      newSocket.on('ai_training_update', (data) => {
        console.log('📡 AI training update received:', data)
        setDashboardData(prev => ({ 
          ...prev, 
          ai_training: data.ai_training,
          ai_activated: data.ai_activated || prev.ai_activated,
          ai_metrics: {
            ...prev.ai_metrics,
            training_progress: data.training_progress || 0,
            training_status: data.training_status || 'idle'
          }
        }))
        
        if (data.training_status === 'training') {
          addToast('🎓 AI Training Started...', 'info')
        } else if (data.training_status === 'completed') {
          addToast('✅ AI Training Completed!', 'success')
        }
      })

      newSocket.on('ai_status_update', (data) => {
        console.log('📡 AI status update received:', data)
        setDashboardData(prev => ({ ...prev, ai_activated: data.ai_activated }))
        
        if (data.ai_activated) {
          addToast('🧠 AI Trading Activated!', 'success')
        } else {
          addToast('🧠 AI Trading Deactivated', 'warning')
        }
      })

      newSocket.on('system_log_update', (log) => {
        console.log('📡 System log update received:', log)
        setSystemLogs(prev => [log, ...prev])
        setDashboardData(prev => ({
          ...prev,
          system_logs: [log, ...prev.system_logs].slice(0, 20)
        }))
      })

      newSocket.on('error', (error) => {
        console.error('❌ Socket error:', error)
        setConnectionError(error.message || 'An error occurred')
        addToast(`Error: ${error.message}`, 'error')
      })

      // Set up interval for market data refresh
      const marketInterval = setInterval(fetchMarketOverview, 30000)

      return () => {
        if (newSocket) {
          console.log('🔄 Closing WebSocket connection')
          newSocket.close()
        }
        clearInterval(marketInterval)
      }
    }
  }, [authenticated])

  const fetchInitialData = async () => {
    try {
      console.log('🔄 Fetching initial data...')
      const response = await fetch(`${API_BASE}/api/dashboard-data`)
      if (!response.ok) throw new Error('API not responding')
      const data = await response.json()
      setDashboardData(data)
      setConnectionError('')
      addToast('Professional dashboard data loaded', 'success')
    } catch (error) {
      setConnectionError('Cannot connect to API server. Make sure the API is running on localhost:8000')
      addToast('Cannot connect to API server', 'error')
    }
  }

  const fetchTradeHistory = async () => {
    try {
      console.log('🔄 Fetching trade history...')
      const response = await fetch(`${API_BASE}/api/trade-history`)
      if (!response.ok) throw new Error('Failed to fetch trade history')
      
      const data = await response.json()
      console.log('📊 Trade history data:', data)
      
      setTradeHistory(data.trade_history || [])
      setPriceHistory(data.price_history || [])
      
      addToast('Professional trade history updated', 'success')
    } catch (error) {
      console.error('Failed to fetch trade history:', error)
      addToast('Failed to refresh professional trade history', 'error')
    }
  }

  const fetchAiPerformance = async () => {
    try {
      console.log('🔄 Fetching AI performance...')
      const response = await fetch(`${API_BASE}/api/ai-performance`)
      if (!response.ok) {
        // If endpoint doesn't exist, use data from dashboard
        console.log('AI performance endpoint not available, using dashboard data')
        setAiPerformance({
          model_accuracy: dashboardData.ai_metrics?.model_accuracy || 0,
          training_status: dashboardData.ai_metrics?.training_status || 'idle',
          training_progress: dashboardData.ai_metrics?.training_progress || 0
        })
        return
      }
      
      const data = await response.json()
      setAiPerformance(data)
      addToast('AI performance data updated', 'success')
    } catch (error) {
      console.error('Failed to fetch AI performance, using fallback:', error)
      // Fallback to dashboard data
      setAiPerformance({
        model_accuracy: dashboardData.ai_metrics?.model_accuracy || 0,
        training_status: dashboardData.ai_metrics?.training_status || 'idle',
        training_progress: dashboardData.ai_metrics?.training_progress || 0
      })
      addToast('Using cached AI performance data', 'info')
    }
  }

  const fetchSystemLogs = async () => {
    try {
      console.log('🔄 Fetching system logs...')
      const response = await fetch(`${API_BASE}/api/system-logs`)
      if (!response.ok) {
        // If endpoint doesn't exist, use data from dashboard
        console.log('System logs endpoint not available, using dashboard data')
        setSystemLogs(dashboardData.system_logs || [])
        return
      }
      
      const data = await response.json()
      setSystemLogs(data.system_logs || [])
      addToast('System logs updated', 'success')
      console.log('📋 System logs data:', data.system_logs)
    } catch (error) {
      console.error('Failed to fetch system logs, using fallback:', error)
      // Fallback to dashboard data
      setSystemLogs(dashboardData.system_logs || [])
      addToast('Using cached system logs', 'info')
    }
  }

  // Fixed technical analysis data fetching
  const fetchAllTechnicalData = async () => {
    try {
      const symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XMRUSDT']
      const allData = {}
      
      for (const symbol of symbols) {
        try {
          const response = await fetch(`${API_BASE}/api/technical-analysis/${symbol}`)
          if (response.ok) {
            const data = await response.json()
            allData[symbol] = data
          }
        } catch (error) {
          console.error(`Error fetching technical data for ${symbol}:`, error)
          // Provide fallback data
          allData[symbol] = {
            symbol: symbol,
            price: getDefaultPrice(symbol),
            indicators: {
              momentum: { rsi: 50 + (Math.random() - 0.5) * 20 },
              trend: { trend_strength: (Math.random() - 0.5) * 2 },
              volume: { volume_ratio: 1 + Math.random() },
              levels: { support: getDefaultPrice(symbol) * 0.95, resistance: getDefaultPrice(symbol) * 1.05 }
            },
            signals: [],
            timestamp: new Date().toISOString()
          }
        }
      }
      
      setTechnicalData(allData)
      return allData
    } catch (error) {
      console.error('Error fetching all technical data:', error)
      return {}
    }
  }

  useEffect(() => {
    if (authenticated) {
      switch (activeTab) {
        case 'trades':
          fetchTradeHistory()
          break
        case 'ai-performance':
          // Don't show error if endpoint doesn't exist - we'll use fallback data
          fetchAiPerformance().catch(() => {
            console.log('AI performance endpoint not available, using dashboard data')
          })
          break
        case 'system-logs':
          // Don't show error if endpoint doesn't exist - we'll use fallback data
          fetchSystemLogs().catch(() => {
            console.log('System logs endpoint not available, using dashboard data')
          })
          break
        case 'technical':
          fetchAllTechnicalData()
          break
        default:
          break
      }
    }
  }, [activeTab, authenticated])

  const toggleBot = () => {
    console.log('🔄 Toggle bot clicked')
    console.log('Socket connected:', socket?.connected)
    console.log('Current bot status:', dashboardData.is_running)
    
    if (!socket || !socket.connected) {
      console.error('❌ No socket connection')
      addToast('Not connected to server', 'error')
      return
    }
    
    // Immediately update UI for better responsiveness
    if (dashboardData.is_running) {
      console.log('🛑 Emitting stop_bot event')
      setDashboardData(prev => ({ ...prev, is_running: false, status: 'disconnected' }))
      socket.emit('stop_bot')
      addToast('Stopping professional trading bot...', 'info')
    } else {
      console.log('▶️ Emitting start_bot event')
      setDashboardData(prev => ({ ...prev, is_running: true, status: 'connected' }))
      socket.emit('start_bot')
      addToast('Starting professional trading bot...', 'info')
    }
  }

  const startAiTraining = () => {
    console.log('🧠 Starting AI training...')
    if (socket && socket.connected) {
      // Immediately update UI
      setDashboardData(prev => ({ 
        ...prev, 
        ai_training: true,
        ai_metrics: {
          ...prev.ai_metrics,
          training_status: 'training',
          training_progress: 0
        }
      }))
      socket.emit('start_ai_training')
      addToast('Starting AI training session...', 'info')
    } else {
      console.error('❌ No socket connection for AI training')
      addToast('No connection for AI training', 'error')
    }
  }

  const toggleAI = () => {
    console.log('🧠 Toggling AI...')
    if (socket && socket.connected) {
      // Immediately update UI
      if (dashboardData.ai_activated) {
        console.log('🛑 Deactivating AI')
        setDashboardData(prev => ({ ...prev, ai_activated: false }))
        socket.emit('deactivate_ai')
        addToast('Deactivating AI...', 'info')
      } else {
        console.log('▶️ Activating AI')
        setDashboardData(prev => ({ ...prev, ai_activated: true }))
        socket.emit('activate_ai')
        addToast('Activating AI...', 'info')
      }
    } else {
      console.error('❌ No socket connection for AI toggle')
      addToast('No connection for AI toggle', 'error')
    }
  }

  // ===== PROFESSIONAL TECHNICAL ANALYSIS COMPONENT =====
  const ProfessionalTechnicalAnalysis = () => {
    const [loading, setLoading] = useState(true)
    const [selectedTimeframe, setSelectedTimeframe] = useState('1h')

    useEffect(() => {
      const loadData = async () => {
        setLoading(true)
        await fetchAllTechnicalData()
        setLoading(false)
      }
      loadData()
      
      // Refresh every 30 seconds
      const interval = setInterval(fetchAllTechnicalData, 30000)
      return () => clearInterval(interval)
    }, [])

    const getSentimentColor = (rsi) => {
      if (rsi < 30) return '#10b981' // Oversold - green
      if (rsi > 70) return '#ef4444' // Overbought - red
      if (rsi > 60) return '#f59e0b' // Approaching overbought - yellow
      if (rsi < 40) return '#f59e0b' // Approaching oversold - yellow
      return '#6b7280' // Neutral - gray
    }

    const getSignalStrength = (confidence) => {
      if (confidence >= 80) return { color: '#10b981', label: 'Strong' }
      if (confidence >= 70) return { color: '#f59e0b', label: 'Moderate' }
      return { color: '#6b7280', label: 'Weak' }
    }

    const TechnicalIndicatorCard = ({ symbol, data }) => {
      if (!data) return null

      const rsi = data.indicators?.momentum?.rsi || 50
      const trendStrength = data.indicators?.trend?.trend_strength || 0
      const volumeRatio = data.indicators?.volume?.volume_ratio || 1

      return (
        <div style={styles.innerCard}>
          {/* Header */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <span style={{
                padding: '0.25rem 0.75rem',
                borderRadius: '9999px',
                fontSize: '0.75rem',
                fontWeight: '600',
                backgroundColor: '#1e40af',
                color: '#93c5fd'
              }}>
                {symbol.replace('USDT', '')}
              </span>
              <span style={styles.statValue}>${data.price?.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>
            </div>
            <div style={{
              padding: '0.25rem 0.75rem',
              borderRadius: '9999px',
              fontSize: '0.75rem',
              fontWeight: '600',
              backgroundColor: getSentimentColor(rsi),
              color: 'white'
            }}>
              RSI: {rsi?.toFixed(1)}
            </div>
          </div>

          {/* Key Indicators Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', marginBottom: '1rem' }}>
            <IndicatorValue 
              name="RSI" 
              value={rsi} 
              format="number"
              warning={rsi > 70 || rsi < 30}
            />
            <IndicatorValue 
              name="Trend" 
              value={trendStrength} 
              format="number"
              warning={Math.abs(trendStrength) > 1.5}
            />
            <IndicatorValue 
              name="MACD Hist" 
              value={data.indicators?.momentum?.macd_histogram} 
              format="number"
              warning={false}
            />
            <IndicatorValue 
              name="Volume Ratio" 
              value={volumeRatio} 
              format="number"
              warning={volumeRatio < 0.8}
            />
          </div>

          {/* Trading Signals */}
          {data.signals && data.signals.length > 0 && (
            <div style={{ borderTop: '1px solid #374151', paddingTop: '0.75rem' }}>
              <p style={{...styles.textMuted, fontSize: '0.75rem', marginBottom: '0.5rem'}}>Trading Signals:</p>
              {data.signals.slice(0, 2).map((signal, index) => {
                const strength = getSignalStrength(signal.confidence)
                return (
                  <div key={index} style={{ 
                    display: 'flex', 
                    justifyContent: 'space-between', 
                    alignItems: 'center',
                    padding: '0.25rem 0',
                    fontSize: '0.75rem'
                  }}>
                    <span style={{...styles.text, color: signal.action === 'BUY' ? '#34d399' : '#f87171'}}>
                      {signal.action} - {signal.name}
                    </span>
                    <span style={{ color: strength.color, fontWeight: '600' }}>
                      {signal.confidence}%
                    </span>
                  </div>
                )
              })}
            </div>
          )}

          {/* Support/Resistance */}
          <div style={{ borderTop: '1px solid #374151', paddingTop: '0.75rem', marginTop: '0.75rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem' }}>
              <div>
                <span style={styles.textMuted}>Support: </span>
                <span style={styles.text}>${data.indicators?.levels?.support?.toFixed(2)}</span>
              </div>
              <div>
                <span style={styles.textMuted}>Resistance: </span>
                <span style={styles.text}>${data.indicators?.levels?.resistance?.toFixed(2)}</span>
              </div>
            </div>
          </div>
        </div>
      )
    }

    const IndicatorValue = ({ name, value, format = 'number', warning = false }) => (
      <div>
        <p style={{...styles.textMuted, fontSize: '0.7rem', margin: '0 0 0.25rem 0'}}>{name}</p>
        <p style={{
          ...styles.text,
          fontSize: '0.875rem',
          fontWeight: '600',
          color: warning ? '#f59e0b' : '#e2e8f0',
          margin: 0
        }}>
          {format === 'percent' ? `${value?.toFixed(2)}%` : value?.toFixed(2)}
        </p>
      </div>
    )

    const MarketOverview = () => (
      <div style={styles.innerCard}>
        <h3 style={{...styles.subheading, fontSize: '1rem', marginBottom: '1rem'}}>📊 Live Market Overview</h3>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem' }}>
          {Object.entries(technicalData).map(([symbol, data]) => {
            const rsi = data.indicators?.momentum?.rsi || 50
            return (
              <div key={symbol} style={{ textAlign: 'center' }}>
                <p style={{...styles.textMuted, fontSize: '0.75rem', margin: '0 0 0.25rem 0'}}>
                  {symbol.replace('USDT', '')}
                </p>
                <p style={{...styles.statValue, fontSize: '1rem', margin: '0 0 0.25rem 0'}}>
                  ${data.price?.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </p>
                <div style={{
                  padding: '0.2rem 0.5rem',
                  borderRadius: '9999px',
                  fontSize: '0.7rem',
                  fontWeight: '600',
                  backgroundColor: getSentimentColor(rsi),
                  color: 'white',
                  display: 'inline-block'
                }}>
                  RSI: {rsi.toFixed(1)}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    )

    const TechnicalInsights = () => {
      const bullishCount = Object.values(technicalData).filter(data => 
        data.signals?.some(s => s.action === 'BUY' && s.confidence >= 70)
      ).length
      
      const bearishCount = Object.values(technicalData).filter(data => 
        data.signals?.some(s => s.action === 'SELL' && s.confidence >= 70)
      ).length

      return (
        <div style={styles.innerCard}>
          <h3 style={{...styles.subheading, fontSize: '1rem', marginBottom: '1rem'}}>💡 Trading Insights</h3>
          
          {/* RSI Heatmap */}
          <div style={{ marginBottom: '1rem' }}>
            <p style={{...styles.textMuted, fontSize: '0.75rem', marginBottom: '0.5rem'}}>RSI Levels:</p>
            <div style={{ display: 'flex', height: '20px', borderRadius: '4px', overflow: 'hidden' }}>
              <div style={{ flex: 1, backgroundColor: '#10b981', textAlign: 'center', fontSize: '0.6rem', color: 'white', lineHeight: '20px' }}>Oversold</div>
              <div style={{ flex: 2, backgroundColor: '#374151', textAlign: 'center', fontSize: '0.6rem', color: 'white', lineHeight: '20px' }}>Neutral</div>
              <div style={{ flex: 1, backgroundColor: '#ef4444', textAlign: 'center', fontSize: '0.6rem', color: 'white', lineHeight: '20px' }}>Overbought</div>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.6rem', color: '#94a3b8', marginTop: '0.25rem' }}>
              <span>0</span>
              <span>30</span>
              <span>70</span>
              <span>100</span>
            </div>
          </div>

          {/* Signal Summary */}
          <div>
            <p style={{...styles.textMuted, fontSize: '0.75rem', marginBottom: '0.5rem'}}>Signal Summary:</p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '0.5rem', fontSize: '0.75rem' }}>
              <div style={{ textAlign: 'center', padding: '0.5rem', backgroundColor: '#1e293b', borderRadius: '4px' }}>
                <p style={{...styles.text, margin: '0 0 0.25rem 0', color: '#34d399'}}>Bullish</p>
                <p style={{...styles.text, margin: 0, fontWeight: '600'}}>{bullishCount}</p>
              </div>
              <div style={{ textAlign: 'center', padding: '0.5rem', backgroundColor: '#1e293b', borderRadius: '4px' }}>
                <p style={{...styles.text, margin: '0 0 0.25rem 0', color: '#f87171'}}>Bearish</p>
                <p style={{...styles.text, margin: 0, fontWeight: '600'}}>{bearishCount}</p>
              </div>
            </div>
          </div>
        </div>
      )
    }

    if (loading) {
      return (
        <div style={styles.card}>
          <div style={{ textAlign: 'center', padding: '3rem' }}>
            <div style={styles.textMuted}>Loading professional technical analysis...</div>
          </div>
        </div>
      )
    }

    return (
      <div style={styles.grid}>
        <div style={styles.card}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
            <h2 style={styles.heading}>📈 Professional Technical Analysis</h2>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <select 
                value={selectedTimeframe}
                onChange={(e) => setSelectedTimeframe(e.target.value)}
                style={{
                  backgroundColor: '#0f172a',
                  color: 'white',
                  border: '1px solid #374151',
                  borderRadius: '6px',
                  padding: '0.5rem',
                  fontSize: '0.875rem'
                }}
              >
                <option value="15m">15m</option>
                <option value="1h">1h</option>
                <option value="4h">4h</option>
                <option value="1d">1d</option>
              </select>
              <button 
                onClick={() => {
                  setLoading(true)
                  fetchAllTechnicalData().then(() => setLoading(false))
                }}
                style={{...styles.button, ...styles.buttonSecondary}}
              >
                🔄 Refresh
              </button>
            </div>
          </div>

          {/* Market Overview */}
          <MarketOverview />

          {/* Technical Insights */}
          <TechnicalInsights />

          {/* Individual Symbol Analysis */}
          <h3 style={{...styles.subheading, margin: '2rem 0 1rem 0'}}>Detailed Analysis</h3>
          <div style={styles.twoColGrid}>
            {Object.entries(technicalData).map(([symbol, data]) => (
              <TechnicalIndicatorCard key={symbol} symbol={symbol} data={data} />
            ))}
          </div>

          {/* Legend */}
          <div style={{ marginTop: '2rem', padding: '1rem', backgroundColor: '#0f172a', borderRadius: '8px' }}>
            <h4 style={{...styles.text, marginBottom: '0.75rem'}}>Analysis Legend</h4>
            <div style={styles.fourColGrid}>
              <div>
                <p style={{...styles.text, fontSize: '0.875rem', color: '#34d399'}}>RSI &lt; 30</p>
                <p style={styles.textMuted}>Oversold - Potential Buy</p>
              </div>
              <div>
                <p style={{...styles.text, fontSize: '0.875rem', color: '#ef4444'}}>RSI &gt; 70</p>
                <p style={styles.textMuted}>Overbought - Potential Sell</p>
              </div>
              <div>
                <p style={{...styles.text, fontSize: '0.875rem', color: '#34d399'}}>MACD &gt; 0</p>
                <p style={styles.textMuted}>Bullish Momentum</p>
              </div>
              <div>
                <p style={{...styles.text, fontSize: '0.875rem', color: '#f59e0b'}}>Volume &gt; 1.2x</p>
                <p style={styles.textMuted}>High Conviction</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    )
  }

  // ===== PROFESSIONAL MARKET OVERVIEW COMPONENT =====
  const ProfessionalMarketOverview = () => {
    const getTrendIcon = (change) => {
      if (change > 2) return '🚀'
      if (change > 0.5) return '📈'
      if (change < -2) return '🔻'
      if (change < -0.5) return '📉'
      return '➡️'
    }

    const getRSIColor = (rsi) => {
      if (rsi < 30) return '#10b981' // Green for oversold
      if (rsi > 70) return '#ef4444' // Red for overbought
      if (rsi > 60) return '#f59e0b' // Yellow for approaching overbought
      if (rsi < 40) return '#f59e0b' // Yellow for approaching oversold
      return '#6b7280' // Gray for neutral
    }

    const getSignalSummary = (signals) => {
      if (!signals || signals.length === 0) return 'No signals'
      const buySignals = signals.filter(s => s.action === 'BUY' && s.confidence >= 70)
      const sellSignals = signals.filter(s => s.action === 'SELL' && s.confidence >= 70)
      
      if (buySignals.length > sellSignals.length) return `Bullish (${buySignals.length})`
      if (sellSignals.length > buySignals.length) return `Bearish (${sellSignals.length})`
      return 'Neutral'
    }

    return (
      <div style={styles.card}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
          <h2 style={styles.heading}>📊 Multi-Asset Market Overview</h2>
          <button 
            onClick={fetchMarketOverview}
            style={{...styles.button, ...styles.buttonSecondary}}
          >
            🔄 Refresh
          </button>
        </div>

        <div style={styles.grid}>
          {Object.entries(marketOverview).map(([symbol, data]) => (
            <div key={symbol} style={styles.innerCard}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                  <span style={{
                    padding: '0.5rem',
                    borderRadius: '8px',
                    fontSize: '1.25rem',
                    backgroundColor: '#1e40af'
                  }}>
                    {symbol.replace('USDT', '')}
                  </span>
                  <div>
                    <p style={{...styles.statValue, margin: '0 0 0.25rem 0'}}>
                      ${data.price?.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </p>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <span style={{ 
                        color: data.change >= 0 ? '#34d399' : '#f87171',
                        fontWeight: '600',
                        fontSize: '0.875rem'
                      }}>
                        {getTrendIcon(data.change)} {data.change >= 0 ? '+' : ''}{data.change?.toFixed(2)}%
                      </span>
                      <span style={{
                        padding: '0.2rem 0.5rem',
                        borderRadius: '9999px',
                        fontSize: '0.7rem',
                        fontWeight: '600',
                        backgroundColor: getRSIColor(data.rsi),
                        color: 'white'
                      }}>
                        RSI: {data.rsi?.toFixed(1)}
                      </span>
                    </div>
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <p style={{...styles.textMuted, margin: '0 0 0.25rem 0'}}>Volume</p>
                  <p style={styles.text}>
                    {(data.volume / 1000).toFixed(0)}K
                  </p>
                </div>
              </div>

              {/* Signal Summary */}
              <div style={{ 
                padding: '0.75rem',
                backgroundColor: '#0f172a',
                borderRadius: '6px',
                border: '1px solid #374151'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={styles.textMuted}>Signals:</span>
                  <span style={{
                    color: getSignalSummary(data.signals).includes('Bullish') ? '#34d399' : 
                           getSignalSummary(data.signals).includes('Bearish') ? '#f87171' : '#94a3b8',
                    fontWeight: '600',
                    fontSize: '0.875rem'
                  }}>
                    {getSignalSummary(data.signals)}
                  </span>
                </div>
                {data.signals && data.signals.slice(0, 2).map((signal, index) => (
                  <div key={index} style={{ 
                    display: 'flex', 
                    justifyContent: 'space-between',
                    fontSize: '0.75rem',
                    marginTop: '0.25rem'
                  }}>
                    <span style={{ color: signal.action === 'BUY' ? '#34d399' : '#f87171' }}>
                      {signal.name}
                    </span>
                    <span style={{ color: signal.confidence >= 70 ? '#f59e0b' : '#94a3b8' }}>
                      {signal.confidence}%
                    </span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>

        {/* Market Summary */}
        <div style={{ 
          marginTop: '1.5rem',
          padding: '1rem',
          backgroundColor: '#0f172a',
          borderRadius: '8px',
          border: '1px solid #374151'
        }}>
          <h4 style={{...styles.text, marginBottom: '0.75rem'}}>Market Summary</h4>
          <div style={styles.threeColGrid}>
            <div style={{ textAlign: 'center' }}>
              <p style={styles.textMuted}>Bullish Assets</p>
              <p style={{...styles.statValue, color: '#34d399'}}>
                {Object.values(marketOverview).filter(data => 
                  data.signals?.some(s => s.action === 'BUY' && s.confidence >= 70)
                ).length}
              </p>
            </div>
            <div style={{ textAlign: 'center' }}>
              <p style={styles.textMuted}>Bearish Assets</p>
              <p style={{...styles.statValue, color: '#f87171'}}>
                {Object.values(marketOverview).filter(data => 
                  data.signals?.some(s => s.action === 'SELL' && s.confidence >= 70)
                ).length}
              </p>
            </div>
            <div style={{ textAlign: 'center' }}>
              <p style={styles.textMuted}>Oversold (RSI &lt; 30)</p>
              <p style={{...styles.statValue, color: '#10b981'}}>
                {Object.values(marketOverview).filter(data => data.rsi < 30).length}
              </p>
            </div>
          </div>
        </div>
      </div>
    )
  }

  const ToastContainer = () => (
    <div style={{
      position: 'fixed',
      top: '20px',
      right: '20px',
      zIndex: 1000,
      display: 'flex',
      flexDirection: 'column',
      gap: '10px'
    }}>
      {toasts.map((toast, index) => (
        <div key={toast.id || `toast-${index}`} style={{
          padding: '12px 20px',
          backgroundColor: toast.type === 'success' ? '#10b981' : 
                           toast.type === 'error' ? '#ef4444' :
                           toast.type === 'warning' ? '#f59e0b' : '#3b82f6',
          color: 'white',
          borderRadius: '8px',
          boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
          fontWeight: '500',
          minWidth: '250px'
        }}>
          {toast.message}
        </div>
      ))}
    </div>
  )

  const LineChart = ({ data, width = 400, height = 200 }) => {
    if (!data || data.length === 0) {
      return (
        <div style={{ 
          width: `${width}px`, 
          height: `${height}px`, 
          background: '#0f172a', 
          borderRadius: '8px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: '#94a3b8'
        }}>
          No chart data available
        </div>
      )
    }
    
    const values = data.map(d => d.price || d.value || 0)
    const maxValue = Math.max(...values)
    const minValue = Math.min(...values)
    const valueRange = maxValue - minValue || 1
    
    const xStep = width / (data.length - 1)
    
    const points = data.map((item, index) => {
      const x = index * xStep
      const value = item.price || item.value || 0
      const y = height - ((value - minValue) / valueRange) * height
      return `${x},${y}`
    }).join(' ')
    
    return (
      <svg width={width} height={height} style={{ background: '#0f172a', borderRadius: '8px' }}>
        <polyline
          fill="none"
          stroke="#3b82f6"
          strokeWidth="2"
          points={points}
        />
        <line
          x1="0"
          y1={height}
          x2={width}
          y2={height}
          stroke="#374151"
          strokeWidth="1"
        />
      </svg>
    )
  }

  const TrainingProgress = ({ progress, status }) => {
    return (
      <div style={{ marginTop: '1rem' }}>
        <div style={{ 
          display: 'flex', 
          justifyContent: 'space-between', 
          marginBottom: '0.5rem' 
        }}>
          <span style={{ color: '#94a3b8', fontSize: '0.875rem' }}>
            Training Progress: {status}
          </span>
          <span style={{ color: '#94a3b8', fontSize: '0.875rem' }}>
            {progress}%
          </span>
        </div>
        <div style={{
          width: '100%',
          height: '8px',
          backgroundColor: '#374151',
          borderRadius: '4px',
          overflow: 'hidden'
        }}>
          <div style={{
            width: `${progress}%`,
            height: '100%',
            backgroundColor: progress === 100 ? '#10b981' : '#3b82f6',
            borderRadius: '4px',
            transition: 'width 0.3s ease'
          }}></div>
        </div>
      </div>
    )
  }

  const styles = {
    container: {
      minHeight: '100vh',
      backgroundColor: '#0f172a',
      color: '#f1f5f9',
      fontFamily: '-apple-system, BlinkMacSystemFont, sans-serif'
    },
    header: {
      backgroundColor: '#1e293b',
      borderBottom: '1px solid #374151',
      padding: '1rem',
      position: 'sticky',
      top: 0,
      zIndex: 10
    },
    mainContainer: {
      maxWidth: '1400px',
      margin: '0 auto',
      padding: '2rem 1rem'
    },
    card: {
      backgroundColor: '#1e293b',
      borderRadius: '12px',
      padding: '1.5rem',
      marginBottom: '1.5rem',
      boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
    },
    innerCard: {
      backgroundColor: '#0f172a',
      borderRadius: '8px',
      padding: '1rem',
      marginBottom: '0.75rem'
    },
    grid: {
      display: 'grid',
      gap: '1.5rem'
    },
    twoColGrid: {
      display: 'grid',
      gap: '1.5rem',
      gridTemplateColumns: '1fr 1fr'
    },
    threeColGrid: {
      display: 'grid',
      gap: '1.5rem',
      gridTemplateColumns: 'repeat(3, 1fr)'
    },
    fourColGrid: {
      display: 'grid',
      gap: '1rem',
      gridTemplateColumns: 'repeat(4, 1fr)'
    },
    heading: {
      fontSize: '1.5rem',
      fontWeight: 'bold',
      color: 'white',
      margin: '0 0 1rem 0'
    },
    subheading: {
      fontSize: '1.125rem',
      fontWeight: '600',
      color: 'white',
      margin: '0 0 1rem 0'
    },
    text: {
      color: '#f1f5f9',
      margin: '0'
    },
    textMuted: {
      color: '#94a3b8',
      fontSize: '0.875rem',
      margin: '0'
    },
    statValue: {
      fontSize: '1.5rem',
      fontWeight: 'bold',
      color: 'white',
      margin: '0.25rem 0 0 0'
    },
    button: {
      display: 'flex',
      alignItems: 'center',
      gap: '0.5rem',
      padding: '0.5rem 1rem',
      borderRadius: '8px',
      border: 'none',
      cursor: 'pointer',
      fontSize: '0.875rem',
      fontWeight: '500',
      transition: 'all 0.2s'
    },
    buttonPrimary: {
      backgroundColor: '#2563eb',
      color: 'white'
    },
    buttonSuccess: {
      backgroundColor: '#16a34a',
      color: 'white'
    },
    buttonDanger: {
      backgroundColor: '#dc2626',
      color: 'white'
    },
    buttonSecondary: {
      backgroundColor: '#475569',
      color: 'white'
    },
    buttonAI: {
      backgroundColor: '#7c3aed',
      color: 'white'
    },
    nav: {
      display: 'flex',
      gap: '0.25rem',
      marginBottom: '2rem',
      backgroundColor: '#1e293b',
      borderRadius: '12px',
      padding: '0.25rem'
    },
    statusConnected: {
      padding: '0.25rem 0.75rem',
      borderRadius: '9999px',
      fontSize: '0.875rem',
      fontWeight: '500',
      backgroundColor: '#065f46',
      color: '#34d399'
    },
    statusDisconnected: {
      padding: '0.25rem 0.75rem',
      borderRadius: '9999px',
      fontSize: '0.875rem',
      fontWeight: '500',
      backgroundColor: '#7f1d1d',
      color: '#fca5a5'
    },
    statusAI: {
      padding: '0.25rem 0.75rem',
      borderRadius: '9999px',
      fontSize: '0.875rem',
      fontWeight: '500',
      backgroundColor: '#5b21b6',
      color: '#c4b5fd'
    },
    statusRealTrading: {
      padding: '0.25rem 0.75rem',
      borderRadius: '9999px',
      fontSize: '0.875rem',
      fontWeight: '500',
      backgroundColor: '#065f46',
      color: '#34d399'
    },
    statusDemo: {
      padding: '0.25rem 0.75rem',
      borderRadius: '9999px',
      fontSize: '0.875rem',
      fontWeight: '500',
      backgroundColor: '#78350f',
      color: '#fbbf24'
    },
    badgeBuy: {
      padding: '0.25rem 0.5rem',
      borderRadius: '9999px',
      fontSize: '0.75rem',
      fontWeight: '500',
      backgroundColor: '#065f46',
      color: '#34d399'
    },
    badgeSell: {
      padding: '0.25rem 0.5rem',
      borderRadius: '9999px',
      fontSize: '0.75rem',
      fontWeight: '500',
      backgroundColor: '#7f1d1d',
      color: '#fca5a5'
    },
    badgeAI: {
      padding: '0.25rem 0.5rem',
      borderRadius: '9999px',
      fontSize: '0.75rem',
      fontWeight: '500',
      backgroundColor: '#5b21b6',
      color: '#c4b5fd'
    },
    table: {
      width: '100%',
      borderCollapse: 'collapse'
    },
    tableHeader: {
      backgroundColor: '#334155',
      color: '#f1f5f9',
      padding: '0.75rem',
      textAlign: 'left',
      fontWeight: '500',
      borderBottom: '1px solid #475569'
    },
    tableCell: {
      padding: '0.75rem',
      borderBottom: '1px solid #374151',
      color: '#e2e8f0'
    }
  }

  if (!authenticated) {
    return (
      <div style={{ 
        minHeight: '100vh', 
        background: 'linear-gradient(135deg, #0f172a 0%, #1e293b 100%)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '1rem'
      }}>
        <div style={{
          backgroundColor: '#1e293b',
          borderRadius: '16px',
          padding: '2rem',
          width: '100%',
          maxWidth: '400px',
          boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.5)',
          border: '1px solid #374151'
        }}>
          <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
            <div style={{
              backgroundColor: '#2563eb',
              width: '64px',
              height: '64px',
              borderRadius: '16px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              margin: '0 auto 1rem'
            }}>
              <span style={{ color: 'white', fontSize: '24px' }}>🤖</span>
            </div>
            <h1 style={{ fontSize: '1.875rem', fontWeight: 'bold', color: 'white', margin: '0 0 0.5rem 0' }}>
              Homma Pro Trader
            </h1>
            <p style={{ color: '#94a3b8', margin: '0', fontSize: '1rem' }}>
              Professional Multi-Asset AI Trading
            </p>
          </div>
          <button
            onClick={() => setAuthenticated(true)}
            style={{
              width: '100%',
              backgroundColor: '#2563eb',
              color: 'white',
              fontWeight: '500',
              padding: '0.75rem 1rem',
              borderRadius: '8px',
              border: 'none',
              cursor: 'pointer',
              fontSize: '1rem'
            }}
          >
            Enter Professional Dashboard
          </button>
        </div>
      </div>
    )
  }

  return (
    <div style={styles.container}>
      <header style={styles.header}>
        <div style={{ maxWidth: '1400px', margin: '0 auto' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <div style={{ backgroundColor: '#2563eb', padding: '0.5rem', borderRadius: '8px' }}>
                <span style={{ color: 'white', fontSize: '1.25rem' }}>🤖</span>
              </div>
              <div>
                <h1 style={{ fontSize: '1.25rem', fontWeight: 'bold', color: 'white', margin: 0 }}>
                  Homma Pro Trader v4.0
                </h1>
                <p style={{ fontSize: '0.875rem', color: '#94a3b8', margin: 0 }}>
                  BTC • ETH • BNB • SOL • XMR • Professional AI Trading
                </p>
              </div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
              {connectionError && (
                <div style={{
                  padding: '0.5rem 0.75rem',
                  backgroundColor: '#7f1d1d',
                  color: '#fca5a5',
                  borderRadius: '8px',
                  fontSize: '0.875rem',
                  border: '1px solid #fca5a5'
                }}>
                  {connectionError}
                </div>
              )}
              {dashboardData.binance_connected ? (
                <div style={styles.statusRealTrading}>
                  💰 REAL TRADING
                </div>
              ) : (
                <div style={styles.statusDemo}>
                  🧪 DEMO MODE
                </div>
              )}
              {dashboardData.ai_activated && (
                <div style={styles.statusAI}>
                  🧠 AI Activated
                </div>
              )}
              <div style={dashboardData.status === 'connected' ? styles.statusConnected : styles.statusDisconnected}>
                {dashboardData.status === 'connected' ? '🟢 Connected' : '🔴 Disconnected'}
              </div>
              <button 
                onClick={toggleAI}
                disabled={dashboardData.ai_training}
                style={{
                  ...styles.button,
                  ...(dashboardData.ai_activated ? styles.buttonDanger : styles.buttonAI),
                  cursor: dashboardData.ai_training ? 'not-allowed' : 'pointer',
                  opacity: dashboardData.ai_training ? 0.6 : 1
                }}
              >
                {dashboardData.ai_activated ? '🧠 Deactivate AI' : '🧠 Activate AI'}
              </button>
              <button 
                onClick={toggleBot}
                disabled={!socket || connectionError}
                style={{
                  ...styles.button,
                  ...(dashboardData.is_running ? styles.buttonDanger : styles.buttonSuccess),
                  cursor: (socket && !connectionError) ? 'pointer' : 'not-allowed',
                  opacity: (socket && !connectionError) ? 1 : 0.6
                }}
              >
                {dashboardData.is_running ? '■ Stop Bot' : '▶ Start Bot'}
              </button>
            </div>
          </div>
        </div>
      </header>

      <div style={styles.mainContainer}>
        <nav style={styles.nav}>
          {[
            { id: 'dashboard', label: '📊 Professional Dashboard' },
            { id: 'technical', label: '📈 Technical Analysis' },
            { id: 'trades', label: '💼 Trade History' },
            { id: 'ai-performance', label: '🧠 AI Performance' },
            { id: 'system-logs', label: '📋 System Logs' }
          ].map((item) => (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              style={{
                ...styles.button,
                backgroundColor: activeTab === item.id ? '#2563eb' : 'transparent',
                color: activeTab === item.id ? 'white' : '#94a3b8'
              }}
            >
              {item.label}
            </button>
          ))}
        </nav>

        {activeTab === 'dashboard' && (
  <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
    {/* Risk Metrics & Portfolio Overview */}
    <div style={styles.grid}>
      <div style={styles.card}>
        <h2 style={styles.heading}>Professional Portfolio & Risk Management</h2>
        <div style={styles.threeColGrid}>
          <div style={styles.innerCard}>
            <p style={styles.textMuted}>Total Balance</p>
            <p style={styles.statValue}>
              ${dashboardData.portfolio_balance?.toLocaleString() || '0'}
            </p>
            <p style={styles.textMuted}>
              {dashboardData.binance_connected ? 'Real Funds' : 'Demo Mode'}
            </p>
          </div>
          <div style={styles.innerCard}>
            <p style={styles.textMuted}>Daily P&L</p>
            <p style={{ 
              ...styles.statValue,
              color: (dashboardData.performance_metrics?.daily_pnl || 0) >= 0 ? '#34d399' : '#f87171'
            }}>
              ${dashboardData.performance_metrics?.daily_pnl?.toLocaleString() || '0'}
            </p>
            <p style={styles.textMuted}>Today's Performance</p>
          </div>
          <div style={styles.innerCard}>
            <p style={styles.textMuted}>Win Rate</p>
            <p style={styles.statValue}>
              {dashboardData.risk_metrics?.win_rate || '0'}%
            </p>
            <p style={styles.textMuted}>Professional Grade</p>
          </div>
        </div>
      </div>
    </div>

    {/* Market Overview and Summary Side by Side */}
    <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '1.5rem', alignItems: 'start' }}>
      {/* Multi-Asset Market Overview - Compact Version */}
      <div style={styles.card}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
          <h3 style={{...styles.subheading, fontSize: '1.1rem', margin: 0}}>📊 Multi-Asset Market Overview</h3>
          <button 
            onClick={fetchMarketOverview}
            style={{...styles.button, ...styles.buttonSecondary, padding: '0.4rem 0.8rem', fontSize: '0.8rem'}}
          >
            🔄
          </button>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '0.75rem' }}>
          {Object.entries(marketOverview).map(([symbol, data]) => (
            <div key={symbol} style={{...styles.innerCard, padding: '0.75rem'}}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.5rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <span style={{
                    padding: '0.3rem',
                    borderRadius: '6px',
                    fontSize: '0.9rem',
                    backgroundColor: '#1e40af'
                  }}>
                    {symbol.replace('USDT', '')}
                  </span>
                  <div>
                    <p style={{...styles.statValue, fontSize: '1rem', margin: '0 0 0.1rem 0'}}>
                      ${data.price?.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </p>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                      <span style={{ 
                        color: data.change >= 0 ? '#34d399' : '#f87171',
                        fontWeight: '600',
                        fontSize: '0.75rem'
                      }}>
                        {data.change >= 0 ? '+' : ''}{data.change?.toFixed(2)}%
                      </span>
                      <span style={{
                        padding: '0.15rem 0.4rem',
                        borderRadius: '9999px',
                        fontSize: '0.65rem',
                        fontWeight: '600',
                        backgroundColor: data.rsi < 30 ? '#10b981' : data.rsi > 70 ? '#ef4444' : '#6b7280',
                        color: 'white'
                      }}>
                        RSI: {data.rsi?.toFixed(1)}
                      </span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Signal Summary */}
              <div style={{ 
                padding: '0.5rem',
                backgroundColor: '#0f172a',
                borderRadius: '4px',
                border: '1px solid #374151',
                fontSize: '0.7rem'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={styles.textMuted}>Signals:</span>
                  <span style={{
                    color: data.signals?.some(s => s.action === 'BUY' && s.confidence >= 70) ? '#34d399' : 
                           data.signals?.some(s => s.action === 'SELL' && s.confidence >= 70) ? '#f87171' : '#94a3b8',
                    fontWeight: '600',
                    fontSize: '0.7rem'
                  }}>
                    {data.signals?.some(s => s.action === 'BUY' && s.confidence >= 70) ? 'Bullish' : 
                     data.signals?.some(s => s.action === 'SELL' && s.confidence >= 70) ? 'Bearish' : 'Neutral'}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Market Summary */}
      <div style={styles.card}>
        <h3 style={{...styles.subheading, fontSize: '1.1rem', marginBottom: '1rem'}}>📈 Market Summary</h3>
        
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {/* Bullish/Bearish Overview */}
          <div style={styles.innerCard}>
            <h4 style={{...styles.text, fontSize: '0.9rem', marginBottom: '0.75rem', color: '#94a3b8'}}>Market Sentiment</h4>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
              <div style={{ textAlign: 'center' }}>
                <div style={{
                  width: '40px',
                  height: '40px',
                  borderRadius: '50%',
                  backgroundColor: '#065f46',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  margin: '0 auto 0.5rem'
                }}>
                  <span style={{ color: '#34d399', fontSize: '1rem' }}>📈</span>
                </div>
                <p style={{...styles.text, fontSize: '0.8rem', margin: '0 0 0.25rem 0'}}>Bullish</p>
                <p style={{...styles.statValue, fontSize: '1.1rem', color: '#34d399'}}>
                  {Object.values(marketOverview).filter(data => 
                    data.signals?.some(s => s.action === 'BUY' && s.confidence >= 70)
                  ).length}
                </p>
              </div>
              <div style={{ textAlign: 'center' }}>
                <div style={{
                  width: '40px',
                  height: '40px',
                  borderRadius: '50%',
                  backgroundColor: '#7f1d1d',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  margin: '0 auto 0.5rem'
                }}>
                  <span style={{ color: '#f87171', fontSize: '1rem' }}>📉</span>
                </div>
                <p style={{...styles.text, fontSize: '0.8rem', margin: '0 0 0.25rem 0'}}>Bearish</p>
                <p style={{...styles.statValue, fontSize: '1.1rem', color: '#f87171'}}>
                  {Object.values(marketOverview).filter(data => 
                    data.signals?.some(s => s.action === 'SELL' && s.confidence >= 70)
                  ).length}
                </p>
              </div>
            </div>
          </div>

          {/* RSI Overview */}
          <div style={styles.innerCard}>
            <h4 style={{...styles.text, fontSize: '0.9rem', marginBottom: '0.75rem', color: '#94a3b8'}}>RSI Levels</h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{...styles.text, fontSize: '0.8rem', color: '#10b981'}}>Oversold (&lt;30)</span>
                <span style={{...styles.text, fontSize: '0.8rem', fontWeight: '600'}}>
                  {Object.values(marketOverview).filter(data => data.rsi < 30).length}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{...styles.text, fontSize: '0.8rem', color: '#f59e0b'}}>Neutral (30-70)</span>
                <span style={{...styles.text, fontSize: '0.8rem', fontWeight: '600'}}>
                  {Object.values(marketOverview).filter(data => data.rsi >= 30 && data.rsi <= 70).length}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{...styles.text, fontSize: '0.8rem', color: '#ef4444'}}>Overbought (&gt;70)</span>
                <span style={{...styles.text, fontSize: '0.8rem', fontWeight: '600'}}>
                  {Object.values(marketOverview).filter(data => data.rsi > 70).length}
                </span>
              </div>
            </div>
          </div>

          {/* Volume Leaders */}
          <div style={styles.innerCard}>
            <h4 style={{...styles.text, fontSize: '0.9rem', marginBottom: '0.75rem', color: '#94a3b8'}}>Volume Leaders</h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
              {Object.entries(marketOverview)
                .sort(([,a], [,b]) => (b.volume || 0) - (a.volume || 0))
                .slice(0, 3)
                .map(([symbol, data]) => (
                  <div key={symbol} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{...styles.text, fontSize: '0.8rem'}}>{symbol.replace('USDT', '')}</span>
                    <span style={{...styles.text, fontSize: '0.8rem', color: '#f59e0b'}}>
                      {((data.volume || 0) / 1000000).toFixed(1)}M
                    </span>
                  </div>
                ))}
            </div>
          </div>
        </div>
      </div>
    </div>

    {/* Recent Professional Trades */}
    <div style={styles.card}>
      <h2 style={styles.subheading}>🔄 Recent Professional Trades</h2>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
        {dashboardData.recent_trades?.slice(0, 6).map((trade) => (
          <div key={trade.id} style={styles.innerCard}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.75rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                <span style={trade.action === 'BUY' ? styles.badgeBuy : styles.badgeSell}>
                  {trade.action}
                </span>
                {trade.ai_trade && <span style={styles.badgeAI}>AI</span>}
                {trade.real_trade && (
                  <span style={{
                    padding: '0.2rem 0.5rem',
                    borderRadius: '9999px',
                    fontSize: '0.7rem',
                    fontWeight: '600',
                    backgroundColor: '#065f46',
                    color: '#34d399'
                  }}>
                    REAL
                  </span>
                )}
                <div>
                  <p style={{...styles.text, fontWeight: '600', margin: '0 0 0.25rem 0'}}>{trade.symbol}</p>
                  <p style={styles.textMuted}>{trade.timestamp}</p>
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <p style={{...styles.text, fontWeight: '600', margin: '0 0 0.25rem 0'}}>
                  ${trade.price}
                </p>
                <p style={{ 
                  ...styles.text,
                  fontWeight: '600',
                  color: trade.profit >= 0 ? '#34d399' : '#f87171'
                }}>
                  {trade.profit >= 0 ? '+' : ''}${Math.abs(trade.profit).toFixed(2)} 
                  ({trade.profit_percent >= 0 ? '+' : ''}{trade.profit_percent}%)
                </p>
              </div>
            </div>
            
            <div style={{ 
              display: 'grid', 
              gridTemplateColumns: '1fr 1fr', 
              gap: '0.5rem',
              fontSize: '0.75rem'
            }}>
              <div>
                <span style={styles.textMuted}>Size: </span>
                <span style={styles.text}>{trade.size}</span>
              </div>
              <div>
                <span style={styles.textMuted}>Confidence: </span>
                <span style={styles.text}>{trade.confidence}%</span>
              </div>
              <div>
                <span style={styles.textMuted}>Stop Loss: </span>
                <span style={styles.text}>${trade.stop_loss}</span>
              </div>
              <div>
                <span style={styles.textMuted}>Take Profit: </span>
                <span style={styles.text}>${trade.take_profit}</span>
              </div>
            </div>
            
            {trade.reason && (
              <div style={{ marginTop: '0.5rem', paddingTop: '0.5rem', borderTop: '1px solid #374151' }}>
                <p style={{...styles.textMuted, fontSize: '0.75rem', margin: 0}}>
                  <strong>Strategy:</strong> {trade.reason}
                </p>
              </div>
            )}
          </div>
        ))}
        {(!dashboardData.recent_trades || dashboardData.recent_trades.length === 0) && (
          <div style={{...styles.innerCard, textAlign: 'center'}}>
            <p style={styles.textMuted}>No professional trades yet. Start the bot to begin multi-asset trading.</p>
          </div>
        )}
      </div>
    </div>
  </div>
)}

        {activeTab === 'technical' && <ProfessionalTechnicalAnalysis />}

        {activeTab === 'trades' && (
          <div style={styles.grid}>
            <div style={styles.card}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                <h2 style={styles.heading}>💼 Professional Trade History</h2>
                <button 
                  onClick={fetchTradeHistory}
                  style={{...styles.button, ...styles.buttonSecondary}}
                >
                  🔄 Refresh
                </button>
              </div>
              
              <div style={{...styles.innerCard, marginBottom: '2rem'}}>
                <h3 style={styles.subheading}>Portfolio Value Trend</h3>
                <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '200px' }}>
                  <LineChart data={priceHistory.length > 0 ? priceHistory : dashboardData.price_history} width={600} height={200} />
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '1rem' }}>
                  <span style={styles.textMuted}>Last 30 Days</span>
                  <span style={styles.textMuted}>{tradeHistory.length} Professional Trades</span>
                </div>
              </div>

              <h3 style={styles.subheading}>Recent Professional Trades</h3>
              <div style={{ overflowX: 'auto' }}>
                <table style={styles.table}>
                  <thead>
                    <tr>
                      <th style={styles.tableHeader}>Time</th>
                      <th style={styles.tableHeader}>Symbol</th>
                      <th style={styles.tableHeader}>Action</th>
                      <th style={styles.tableHeader}>Type</th>
                      <th style={styles.tableHeader}>Price</th>
                      <th style={styles.tableHeader}>Size</th>
                      <th style={styles.tableHeader}>Confidence</th>
                      <th style={styles.tableHeader}>P&L</th>
                      <th style={styles.tableHeader}>Strategy</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tradeHistory.map((trade) => (
                      <tr key={trade.id}>
                        <td style={styles.tableCell}>{trade.timestamp}</td>
                        <td style={styles.tableCell}>{trade.symbol}</td>
                        <td style={styles.tableCell}>
                          <span style={trade.action === 'BUY' ? styles.badgeBuy : styles.badgeSell}>
                            {trade.action}
                          </span>
                        </td>
                        <td style={styles.tableCell}>
                          {trade.ai_trade && <span style={styles.badgeAI}>AI</span>}
                          {trade.real_trade && (
                            <span style={{
                              padding: '0.2rem 0.4rem',
                              borderRadius: '9999px',
                              fontSize: '0.7rem',
                              fontWeight: '600',
                              backgroundColor: '#065f46',
                              color: '#34d399',
                              marginLeft: '0.25rem'
                            }}>
                              REAL
                            </span>
                          )}
                        </td>
                        <td style={styles.tableCell}>${trade.price}</td>
                        <td style={styles.tableCell}>{trade.size}</td>
                        <td style={styles.tableCell}>
                          <span style={{
                            color: trade.confidence >= 80 ? '#34d399' : 
                                   trade.confidence >= 70 ? '#fbbf24' : '#f87171',
                            fontWeight: '500'
                          }}>
                            {trade.confidence}%
                          </span>
                        </td>
                        <td style={{
                          ...styles.tableCell,
                          color: trade.profit >= 0 ? '#34d399' : '#f87171',
                          fontWeight: '500'
                        }}>
                          ${trade.profit} ({trade.profit_percent}%)
                        </td>
                        <td style={styles.tableCell}>
                          <span style={styles.textMuted}>{trade.pattern}</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {tradeHistory.length === 0 && (
                  <div style={{ textAlign: 'center', padding: '2rem' }}>
                    <p style={styles.textMuted}>No professional trade history available</p>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'ai-performance' && (
          <div style={styles.grid}>
            <div style={styles.card}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                <h2 style={styles.heading}>🧠 Professional AI Performance</h2>
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button 
                    onClick={toggleAI}
                    disabled={dashboardData.ai_training}
                    style={{
                      ...styles.button,
                      ...(dashboardData.ai_activated ? styles.buttonDanger : styles.buttonAI),
                      cursor: dashboardData.ai_training ? 'not-allowed' : 'pointer',
                      opacity: dashboardData.ai_training ? 0.6 : 1
                    }}
                  >
                    {dashboardData.ai_activated ? '🧠 Deactivate AI' : '🧠 Activate AI'}
                  </button>
                  <button 
                    onClick={startAiTraining}
                    disabled={dashboardData.ai_training}
                    style={{
                      ...styles.button,
                      ...styles.buttonPrimary,
                      cursor: dashboardData.ai_training ? 'not-allowed' : 'pointer',
                      opacity: dashboardData.ai_training ? 0.6 : 1
                    }}
                  >
                    {dashboardData.ai_training ? '🔄 Training...' : '🚀 Train Model'}
                  </button>
                </div>
              </div>
              
              {dashboardData.ai_training && (
                <div style={styles.innerCard}>
                  <h3 style={styles.subheading}>Model Training in Progress - Multi-Asset Optimization</h3>
                  <TrainingProgress 
                    progress={dashboardData.ai_metrics?.training_progress || 0} 
                    status={dashboardData.ai_metrics?.training_status || 'training'}
                  />
                  <p style={{...styles.textMuted, marginTop: '1rem'}}>
                    Training the AI model for better multi-asset trading decisions across BTC, ETH, BNB, SOL, and XMR...
                  </p>
                </div>
              )}

              <div style={styles.fourColGrid}>
                <div style={styles.innerCard}>
                  <p style={styles.textMuted}>🎯 Model Accuracy</p>
                  <p style={styles.statValue}>
                    {((dashboardData.ai_metrics?.model_accuracy || aiPerformance.model_accuracy || 0) * 100).toFixed(1)}%
                  </p>
                </div>
                <div style={styles.innerCard}>
                  <p style={styles.textMuted}>📉 Training Loss</p>
                  <p style={styles.statValue}>
                    {dashboardData.ai_metrics?.training_loss || aiPerformance.training_loss || '0'}
                  </p>
                </div>
                <div style={styles.innerCard}>
                  <p style={styles.textMuted}>🔍 Validation Accuracy</p>
                  <p style={styles.statValue}>
                    {((dashboardData.ai_metrics?.validation_accuracy || aiPerformance.validation_accuracy || 0) * 100).toFixed(1)}%
                  </p>
                </div>
                <div style={styles.innerCard}>
                  <p style={styles.textMuted}>🔄 Training Epochs</p>
                  <p style={styles.statValue}>
                    {dashboardData.ai_metrics?.training_epochs || aiPerformance.training_epochs || '0'}
                  </p>
                </div>
              </div>

              <div style={{ marginTop: '1.5rem' }}>
                <h3 style={styles.subheading}>📊 AI Performance Impact - Multi-Asset Focus</h3>
                <div style={styles.twoColGrid}>
                  <div style={styles.innerCard}>
                    <h4 style={{...styles.text, fontWeight: '600', marginBottom: '1rem'}}>Win Rate Improvement</h4>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                      <div style={{
                        width: '100%',
                        height: '20px',
                        backgroundColor: '#374151',
                        borderRadius: '10px',
                        overflow: 'hidden'
                      }}>
                        <div style={{
                          width: '65%',
                          height: '100%',
                          backgroundColor: '#475569',
                          borderRadius: '10px'
                        }}></div>
                        <div style={{
                          width: '80%',
                          height: '100%',
                          backgroundColor: '#7c3aed',
                          borderRadius: '10px',
                          marginTop: '-20px'
                        }}></div>
                      </div>
                      <div style={{ textAlign: 'right' }}>
                        <span style={styles.text}>65% → 80%</span>
                        <p style={styles.textMuted}>+15% with AI</p>
                      </div>
                    </div>
                  </div>
                  <div style={styles.innerCard}>
                    <h4 style={{...styles.text, fontWeight: '600', marginBottom: '1rem'}}>Profit Improvement</h4>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                      <div style={{
                        width: '100%',
                        height: '20px',
                        backgroundColor: '#374151',
                        borderRadius: '10px',
                        overflow: 'hidden'
                      }}>
                        <div style={{
                          width: '45%',
                          height: '100%',
                          backgroundColor: '#475569',
                          borderRadius: '10px'
                        }}></div>
                        <div style={{
                          width: '70%',
                          height: '100%',
                          backgroundColor: '#7c3aed',
                          borderRadius: '10px',
                          marginTop: '-20px'
                        }}></div>
                      </div>
                      <div style={{ textAlign: 'right' }}>
                        <span style={styles.text}>45% → 70%</span>
                        <p style={styles.textMuted}>+25% with AI</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div style={{ marginTop: '1.5rem' }}>
                <h3 style={styles.subheading}>⚙️ Professional Model Configuration</h3>
                <div style={styles.twoColGrid}>
                  <div style={styles.innerCard}>
                    <div style={styles.grid}>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={styles.text}>🤖 Strategy</span>
                        <span style={styles.text}>Multi-Asset AI Momentum</span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={styles.text}>🎯 Risk per Trade</span>
                        <span style={styles.text}>{dashboardData.bot_config?.MAX_PORTFOLIO_RISK * 100 || '2'}%</span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={styles.text}>📊 Max Open Trades</span>
                        <span style={styles.text}>{dashboardData.bot_config?.MAX_OPEN_TRADES || '3'}</span>
                      </div>
                    </div>
                  </div>
                  <div style={styles.innerCard}>
                    <div style={styles.grid}>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={styles.text}>🛑 Stop Loss</span>
                        <span style={styles.text}>{dashboardData.bot_config?.STOP_LOSS_PCT * 100 || '1.5'}%</span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={styles.text}>🎯 Take Profit</span>
                        <span style={styles.text}>{dashboardData.bot_config?.TAKE_PROFIT_PCT * 100 || '3.0'}%</span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={styles.text}>📈 Min Confidence</span>
                        <span style={styles.text}>{dashboardData.bot_config?.MIN_CONFIDENCE || '70'}%</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div style={{ marginTop: '1.5rem' }}>
                <h3 style={styles.subheading}>🔍 Multi-Asset Feature Importance</h3>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                  {[
                    'BTC Price Momentum', 'ETH Correlation', 'BNB Volume', 'SOL Volatility', 
                    'XMR Market Sentiment', 'Cross-Asset Risk', 'Market Volatility', 'RSI Indicators'
                  ].map((feature, index) => (
                    <span key={index} style={{
                      padding: '0.5rem 1rem',
                      backgroundColor: '#7c3aed',
                      color: 'white',
                      borderRadius: '20px',
                      fontSize: '0.875rem',
                      fontWeight: '500'
                    }}>
                      {feature}
                    </span>
                  ))}
                </div>
              </div>

              <div style={{ marginTop: '1.5rem' }}>
                <h3 style={styles.subheading}>🚀 Professional AI Trading Benefits</h3>
                <div style={styles.twoColGrid}>
                  <div style={styles.innerCard}>
                    <h4 style={{...styles.text, fontWeight: '600', color: '#7c3aed'}}>✅ Multi-Asset Correlation</h4>
                    <p style={styles.textMuted}>
                      AI analyzes BTC, ETH, BNB, SOL, and XMR correlations for optimal trade timing
                    </p>
                  </div>
                  <div style={styles.innerCard}>
                    <h4 style={{...styles.text, fontWeight: '600', color: '#7c3aed'}}>📈 Dynamic Risk Adjustment</h4>
                    <p style={styles.textMuted}>
                      Real-time risk management based on market volatility and portfolio exposure
                    </p>
                  </div>
                  <div style={styles.innerCard}>
                    <h4 style={{...styles.text, fontWeight: '600', color: '#7c3aed'}}>⚡ Real-time Adaptation</h4>
                    <p style={styles.textMuted}>
                      Continuous learning from 5-asset market data to adapt to changing conditions
                    </p>
                  </div>
                  <div style={styles.innerCard}>
                    <h4 style={{...styles.text, fontWeight: '600', color: '#7c3aed'}}>🎯 Professional Pattern Recognition</h4>
                    <p style={styles.textMuted}>
                      Identifies complex trading patterns across multiple timeframes and assets
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'system-logs' && (
          <div style={styles.card}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
              <h2 style={styles.heading}>📋 Professional System Logs</h2>
              <button 
                onClick={fetchSystemLogs}
                style={{...styles.button, ...styles.buttonSecondary}}
              >
                🔄 Refresh
              </button>
            </div>
            
            <div style={{ maxHeight: '600px', overflowY: 'auto' }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                {systemLogs.map((log, index) => (
                  <div key={index} style={{
                    ...styles.innerCard,
                    borderLeft: `4px solid ${
                      log.level === 'error' ? '#ef4444' :
                      log.level === 'warning' ? '#f59e0b' :
                      log.level === 'success' ? '#10b981' : '#3b82f6'
                    }`
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <div>
                        <p style={{...styles.text, margin: '0 0 0.25rem 0'}}>
                          {log.level === 'error' ? '❌ ' : 
                           log.level === 'warning' ? '⚠️ ' : 
                           log.level === 'success' ? '✅ ' : 'ℹ️ '}
                          {log.message}
                        </p>
                        <p style={styles.textMuted}>{log.timestamp}</p>
                      </div>
                      <span style={{
                        padding: '0.25rem 0.5rem',
                        borderRadius: '9999px',
                        fontSize: '0.75rem',
                        fontWeight: '500',
                        backgroundColor: 
                          log.level === 'error' ? '#7f1d1d' :
                          log.level === 'warning' ? '#78350f' :
                          log.level === 'success' ? '#064e3b' : '#1e3a8a',
                        color: 
                          log.level === 'error' ? '#fca5a5' :
                          log.level === 'warning' ? '#fbbf24' :
                          log.level === 'success' ? '#34d399' : '#93c5fd'
                      }}>
                        {log.level.toUpperCase()}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
              {systemLogs.length === 0 && (
                <div style={{ textAlign: 'center', padding: '2rem' }}>
                  <p style={styles.textMuted}>No system logs available</p>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      <ToastContainer />
    </div>
  )
}

export default App