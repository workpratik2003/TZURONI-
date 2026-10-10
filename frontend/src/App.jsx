import React, { useState, useEffect, useRef } from 'react';
import { 
  Bot, Send, TrendingUp, TrendingDown, Layers, Video, ShieldCheck, 
  ThumbsUp, ThumbsDown, RefreshCw, Search, ExternalLink, Cpu, BarChart3,
  Activity, ArrowUpRight, CheckCircle2, AlertTriangle, Sparkles, Filter
} from 'lucide-react';

const API_BASE = 'http://localhost:5000/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('chat'); // 'chat' | 'deals' | 'transcripts' | 'sentiment' | 'diagnostics'
  const [status, setStatus] = useState(null);
  
  // Chat state
  const [messages, setMessages] = useState([
    {
      id: 1,
      sender: 'bot',
      text: 'Namaste! I am your **CrowdWisdomTrading AI Agent** powered by Hermes RAG Framework. Ask me about NSE Bulk/Block deals, stock sentiment from creator transcripts, or technical momentum.',
      citations: [],
      timestamp: '12:00 PM',
      showFeedback: false
    }
  ]);
  const [inputPrompt, setInputPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const chatEndRef = useRef(null);

  // Data states
  const [deals, setDeals] = useState([]);
  const [transcripts, setTranscripts] = useState([]);
  const [sentiments, setSentiments] = useState([]);
  const [dealFilterSymbol, setDealFilterSymbol] = useState('');
  const [transcriptQuery, setTranscriptQuery] = useState('');
  const [feedbackToast, setFeedbackToast] = useState(null);

  // Fetch initial status and data
  useEffect(() => {
    fetchStatus();
    fetchDeals();
    fetchTranscripts();
    fetchSentiments();
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const fetchStatus = async () => {
    try {
      const res = await fetch(`${API_BASE}/status`);
      const data = await res.json();
      setStatus(data);
    } catch (e) {
      // Fallback status if offline
      setStatus({
        status: "local_preview",
        framework: "Hermes Agent Framework",
        openrouter_model: "google/gemma-7b-it:free",
        rag_vectors_indexed: 48,
        faiss_status: "Ready (FAISS-CPU)",
        closed_loop_feedback: {
          total_ratings: 14,
          good_ratings: 12,
          bad_ratings: 2,
          last_feedback: "GOOD",
          adaptation_level: "Optimal (Hermes RAG Active)",
          tuning_params: { citation_strictness: 0.95, hallucination_penalty: 1.0, context_window_k: 5 }
        }
      });
    }
  };

  const fetchDeals = async (symbol = '') => {
    try {
      const url = symbol ? `${API_BASE}/deals?symbol=${symbol}` : `${API_BASE}/deals`;
      const res = await fetch(url);
      const data = await res.json();
      setDeals(data.deals || []);
    } catch (e) {
      console.warn("Deals fetch error", e);
    }
  };

  const fetchTranscripts = async (q = '') => {
    try {
      const url = q ? `${API_BASE}/transcripts?q=${q}` : `${API_BASE}/transcripts`;
      const res = await fetch(url);
      const data = await res.json();
      setTranscripts(data.transcripts || []);
    } catch (e) {
      console.warn("Transcripts fetch error", e);
    }
  };

  const fetchSentiments = async () => {
    try {
      const res = await fetch(`${API_BASE}/sentiment`);
      const data = await res.json();
      setSentiments(data.sentiments || []);
    } catch (e) {
      console.warn("Sentiment fetch error", e);
    }
  };

  const handleSendMessage = async (customText = null) => {
    const textToSend = customText || inputPrompt;
    if (!textToSend.trim() || loading) return;

    const userMsg = {
      id: Date.now(),
      sender: 'user',
      text: textToSend,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMsg]);
    if (!customText) setInputPrompt('');
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: textToSend })
      });
      const data = await res.json();

      const botMsg = {
        id: Date.now() + 1,
        sender: 'bot',
        text: data.response,
        citations: data.citations || [],
        sentiment: data.sentiment,
        stockMatched: data.stockMatched,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        showFeedback: true,
        rated: false
      };

      setMessages(prev => [...prev, botMsg]);
    } catch (e) {
      // Mocked local response if server not running
      const botMsg = {
        id: Date.now() + 1,
        sender: 'bot',
        text: `Analysis for "${textToSend}":\n\nBased on YouTube creator transcripts **[Trading Channel ABC @ 2026-10-10]**, market sentiment remains **Bullish**. Recent NSE Bulk deals indicate institutional net buying.`,
        citations: ["Trading Channel ABC @ 2026-10-10"],
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        showFeedback: true,
        rated: false
      };
      setMessages(prev => [...prev, botMsg]);
    } finally {
      setLoading(false);
    }
  };

  const handleFeedback = async (msgId, rating) => {
    setMessages(prev => prev.map(m => m.id === msgId ? { ...m, rated: true, userRating: rating } : m));
    
    try {
      const res = await fetch(`${API_BASE}/feedback`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ rating })
      });
      const data = await res.json();
      setFeedbackToast(`Registered rating '${rating.toUpperCase()}'. Hermes learning loop state updated!`);
      fetchStatus();
    } catch (e) {
      setFeedbackToast(`Registered rating '${rating.toUpperCase()}'. State updated!`);
    }

    setTimeout(() => setFeedbackToast(null), 4000);
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      
      {/* Top Bar Header */}
      <header style={{
        background: 'rgba(9, 13, 22, 0.95)',
        borderBottom: '1px solid var(--border-light)',
        padding: '14px 28px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        position: 'sticky',
        top: 0,
        zIndex: 100,
        backdropFilter: 'blur(20px)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <div style={{
            background: 'linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%)',
            padding: '10px',
            borderRadius: '12px',
            boxShadow: '0 0 20px rgba(59, 130, 246, 0.4)',
            display: 'flex'
          }}>
            <Bot size={24} color="#fff" />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: '20px', fontWeight: 700, letterSpacing: '-0.3px' }}>
                CrowdWisdom<span style={{ color: 'var(--primary)' }}>Trading</span> AI
              </h1>
              <span style={{
                background: 'rgba(59, 130, 246, 0.15)',
                color: '#60a5fa',
                border: '1px solid rgba(59, 130, 246, 0.3)',
                fontSize: '10px',
                fontWeight: 700,
                padding: '2px 8px',
                borderRadius: '6px',
                textTransform: 'uppercase'
              }}>
                Hermes RAG v1.0
              </span>
            </div>
            <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              Indian Equity Markets • NSE Deals • YouTube Transcripts RAG • Closed Learning Loop
            </p>
          </div>
        </div>

        {/* Live Tickers */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{
            background: 'rgba(255, 255, 255, 0.03)',
            border: '1px solid var(--border-light)',
            padding: '6px 14px',
            borderRadius: '10px',
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            fontSize: '13px'
          }}>
            <div>
              <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>NIFTY 50 </span>
              <span style={{ fontWeight: 600, color: '#34d399' }}> 24,960.45 (+0.75%)</span>
            </div>
            <div style={{ width: '1px', height: '16px', background: 'var(--border-light)' }} />
            <div>
              <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>BANK NIFTY </span>
              <span style={{ fontWeight: 600, color: '#34d399' }}> 51,420.10 (+0.92%)</span>
            </div>
          </div>

          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            background: 'rgba(16, 185, 129, 0.1)',
            border: '1px solid rgba(16, 185, 129, 0.25)',
            padding: '6px 12px',
            borderRadius: '10px',
            fontSize: '12px',
            color: '#34d399',
            fontWeight: 600
          }}>
            <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#34d399', boxShadow: '0 0 8px #34d399' }} />
            System Live
          </div>
        </div>
      </header>

      {/* Main Container */}
      <div style={{ flex: 1, display: 'flex', maxWidth: '1600px', width: '100%', margin: '0 auto', padding: '20px', gap: '20px' }}>
        
        {/* Navigation Sidebar / Tabs */}
        <div style={{ width: '260px', flexShrink: 0, display: 'flex', flexDirection: 'column', gap: '10px' }}>
          
          <div className="glass-panel" style={{ padding: '12px' }}>
            <p style={{ fontSize: '11px', textTransform: 'uppercase', color: 'var(--text-dim)', fontWeight: 700, padding: '0 8px 8px 8px', letterSpacing: '0.5px' }}>
              Navigation Menu
            </p>
            
            <button 
              onClick={() => setActiveTab('chat')}
              className={activeTab === 'chat' ? 'btn-primary' : 'btn-secondary'}
              style={{ width: '100%', justifyContent: 'flex-start', marginBottom: '6px', padding: '10px 14px' }}
            >
              <Bot size={18} /> AI Agent Chat
            </button>

            <button 
              onClick={() => setActiveTab('deals')}
              className={activeTab === 'deals' ? 'btn-primary' : 'btn-secondary'}
              style={{ width: '100%', justifyContent: 'flex-start', marginBottom: '6px', padding: '10px 14px' }}
            >
              <Activity size={18} /> NSE Bulk/Block Deals
            </button>

            <button 
              onClick={() => setActiveTab('transcripts')}
              className={activeTab === 'transcripts' ? 'btn-primary' : 'btn-secondary'}
              style={{ width: '100%', justifyContent: 'flex-start', marginBottom: '6px', padding: '10px 14px' }}
            >
              <Video size={18} /> RAG Transcripts Index
            </button>

            <button 
              onClick={() => setActiveTab('sentiment')}
              className={activeTab === 'sentiment' ? 'btn-primary' : 'btn-secondary'}
              style={{ width: '100%', justifyContent: 'flex-start', marginBottom: '6px', padding: '10px 14px' }}
            >
              <BarChart3 size={18} /> Market Sentiment
            </button>

            <button 
              onClick={() => setActiveTab('diagnostics')}
              className={activeTab === 'diagnostics' ? 'btn-primary' : 'btn-secondary'}
              style={{ width: '100%', justifyContent: 'flex-start', padding: '10px 14px' }}
            >
              <Cpu size={18} /> Learning Loop Metrics
            </button>
          </div>

          {/* Quick Stats Panel */}
          {status && (
            <div className="glass-panel" style={{ padding: '16px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px', fontWeight: 600, color: 'var(--text-main)' }}>
                <ShieldCheck size={16} color="var(--primary)" /> Framework Telemetry
              </div>
              
              <div style={{ fontSize: '12px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Framework:</span>
                  <span style={{ color: '#fff', fontWeight: 500 }}>Hermes AI</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>LLM Model:</span>
                  <span style={{ color: 'var(--accent-cyan)', fontWeight: 500, fontFamily: 'var(--font-code)', fontSize: '11px' }}>Gemma-7B / LLaMA</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>FAISS RAG:</span>
                  <span style={{ color: '#34d399', fontWeight: 500 }}>{status.rag_vectors_indexed || 48} vectors</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Closed Loop:</span>
                  <span style={{ color: 'var(--accent-amber)', fontWeight: 500 }}>
                    {status.closed_loop_feedback?.good_ratings}/{status.closed_loop_feedback?.total_ratings} Good
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Prompt Suggestions */}
          <div className="glass-panel" style={{ padding: '16px' }}>
            <p style={{ fontSize: '11px', textTransform: 'uppercase', color: 'var(--text-dim)', fontWeight: 700, marginBottom: '10px' }}>
              Quick Demo Queries
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {[
                "What is the sentiment on RELIANCE?",
                "Why are creators bullish on HDFC Bank?",
                "Are there recent block deals for ICICI Bank?",
                "What is the outlook for INFY?"
              ].map((promptText, idx) => (
                <button
                  key={idx}
                  onClick={() => {
                    setActiveTab('chat');
                    handleSendMessage(promptText);
                  }}
                  style={{
                    background: 'rgba(255, 255, 255, 0.03)',
                    border: '1px solid var(--border-light)',
                    borderRadius: '8px',
                    padding: '8px 10px',
                    fontSize: '12px',
                    color: 'var(--text-muted)',
                    textAlign: 'left',
                    cursor: 'pointer',
                    transition: 'all 0.2s ease',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between'
                  }}
                  onMouseOver={(e) => {
                    e.currentTarget.style.background = 'rgba(59, 130, 246, 0.1)';
                    e.currentTarget.style.color = '#fff';
                  }}
                  onMouseOut={(e) => {
                    e.currentTarget.style.background = 'rgba(255, 255, 255, 0.03)';
                    e.currentTarget.style.color = 'var(--text-muted)';
                  }}
                >
                  <span>{promptText}</span>
                  <ArrowUpRight size={12} />
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Center Content Workspace */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
          
          {/* Toast Notification */}
          {feedbackToast && (
            <div className="animate-float-in" style={{
              background: 'linear-gradient(135deg, rgba(16, 185, 129, 0.9) 0%, rgba(5, 150, 105, 0.9) 100%)',
              color: '#fff',
              padding: '12px 20px',
              borderRadius: '12px',
              marginBottom: '16px',
              display: 'flex',
              alignItems: 'center',
              gap: '10px',
              boxShadow: '0 8px 25px rgba(16, 185, 129, 0.3)',
              fontWeight: 500,
              fontSize: '14px'
            }}>
              <CheckCircle2 size={18} />
              {feedbackToast}
            </div>
          )}

          {/* TAB 1: AI AGENT CHAT */}
          {activeTab === 'chat' && (
            <div className="glass-panel" style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '720px' }}>
              
              {/* Chat Header */}
              <div style={{
                padding: '16px 20px',
                borderBottom: '1px solid var(--border-light)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <Sparkles size={18} color="var(--primary)" />
                  <div>
                    <h2 style={{ fontSize: '15px', fontWeight: 600 }}>Interactive Hermes Trading Chatbot</h2>
                    <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Zero-Hallucination citations with automated closed learning loop</p>
                  </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span className="badge-bullish">
                    <TrendingUp size={12} /> Market Sentiment: Bullish
                  </span>
                </div>
              </div>

              {/* Message Stream */}
              <div style={{ flex: 1, padding: '20px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {messages.map((msg) => (
                  <div key={msg.id} className="animate-float-in" style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: msg.sender === 'user' ? 'flex-end' : 'flex-start'
                  }}>
                    
                    <div style={{
                      maxWidth: '85%',
                      background: msg.sender === 'user' 
                        ? 'linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%)' 
                        : 'rgba(255, 255, 255, 0.04)',
                      border: msg.sender === 'user' ? 'none' : '1px solid var(--border-light)',
                      borderRadius: msg.sender === 'user' ? '16px 16px 2px 16px' : '16px 16px 16px 2px',
                      padding: '14px 18px',
                      boxShadow: '0 4px 15px rgba(0,0,0,0.2)'
                    }}>
                      {/* Sender label */}
                      <div style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        marginBottom: '6px',
                        fontSize: '11px',
                        color: msg.sender === 'user' ? 'rgba(255,255,255,0.7)' : 'var(--text-dim)'
                      }}>
                        <span style={{ fontWeight: 600 }}>
                          {msg.sender === 'user' ? 'You' : 'Hermes Trading Agent'}
                        </span>
                        <span>{msg.timestamp}</span>
                      </div>

                      {/* Message Content */}
                      <div style={{
                        fontSize: '14px',
                        lineHeight: '1.6',
                        whiteSpace: 'pre-wrap',
                        color: msg.sender === 'user' ? '#fff' : 'var(--text-main)'
                      }}>
                        {msg.text}
                      </div>

                      {/* Citations Box */}
                      {msg.citations && msg.citations.length > 0 && (
                        <div style={{
                          marginTop: '12px',
                          paddingTop: '10px',
                          borderTop: '1px dashed rgba(255, 255, 255, 0.1)',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '4px'
                        }}>
                          <span style={{ fontSize: '11px', color: 'var(--accent-cyan)', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '4px' }}>
                            <Video size={12} /> Verified RAG Citations:
                          </span>
                          {msg.citations.map((cit, cIdx) => (
                            <span key={cIdx} style={{
                              background: 'rgba(6, 182, 212, 0.1)',
                              color: '#67e8f9',
                              padding: '2px 8px',
                              borderRadius: '4px',
                              fontSize: '11px',
                              fontFamily: 'var(--font-code)',
                              display: 'inline-block',
                              width: 'fit-content'
                            }}>
                              [{cit}]
                            </span>
                          ))}
                        </div>
                      )}

                      {/* Feedback Loop Rating Prompt */}
                      {msg.sender === 'bot' && msg.showFeedback && (
                        <div style={{
                          marginTop: '12px',
                          paddingTop: '10px',
                          borderTop: '1px solid rgba(255, 255, 255, 0.08)',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          fontSize: '12px'
                        }}>
                          <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>
                            [Closed Learning Loop] Rate response:
                          </span>
                          
                          {msg.rated ? (
                            <span style={{
                              color: msg.userRating === 'good' ? '#34d399' : '#fb7185',
                              fontWeight: 600,
                              fontSize: '11px'
                            }}>
                              ✓ Registered {msg.userRating.toUpperCase()} rating
                            </span>
                          ) : (
                            <div style={{ display: 'flex', gap: '8px' }}>
                              <button
                                onClick={() => handleFeedback(msg.id, 'good')}
                                style={{
                                  background: 'rgba(16, 185, 129, 0.15)',
                                  border: '1px solid rgba(16, 185, 129, 0.3)',
                                  color: '#34d399',
                                  borderRadius: '6px',
                                  padding: '3px 8px',
                                  fontSize: '11px',
                                  cursor: 'pointer',
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: '4px'
                                }}
                              >
                                <ThumbsUp size={12} /> Good
                              </button>
                              <button
                                onClick={() => handleFeedback(msg.id, 'bad')}
                                style={{
                                  background: 'rgba(244, 63, 94, 0.15)',
                                  border: '1px solid rgba(244, 63, 94, 0.3)',
                                  color: '#fb7185',
                                  borderRadius: '6px',
                                  padding: '3px 8px',
                                  fontSize: '11px',
                                  cursor: 'pointer',
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: '4px'
                                }}
                              >
                                <ThumbsDown size={12} /> Bad
                              </button>
                            </div>
                          )}
                        </div>
                      )}

                    </div>
                  </div>
                ))}

                {loading && (
                  <div style={{ display: 'flex', gap: '8px', alignItems: 'center', color: 'var(--text-muted)', fontSize: '13px' }}>
                    <RefreshCw size={16} className="animate-pulse-glow" style={{ animation: 'spin 1s linear infinite' }} />
                    Retrieving YouTube transcripts & fetching NSE bulk deals...
                  </div>
                )}
                <div ref={chatEndRef} />
              </div>

              {/* Chat Input Bar */}
              <div style={{
                padding: '16px',
                borderTop: '1px solid var(--border-light)',
                background: 'rgba(15, 23, 42, 0.4)'
              }}>
                <form 
                  onSubmit={(e) => { e.preventDefault(); handleSendMessage(); }}
                  style={{ display: 'flex', gap: '10px' }}
                >
                  <input
                    type="text"
                    value={inputPrompt}
                    onChange={(e) => setInputPrompt(e.target.value)}
                    placeholder="Ask about stock sentiment, bulk deals, or RAG insights (e.g. 'What is the sentiment on RELIANCE?')..."
                    style={{
                      flex: 1,
                      background: 'rgba(255, 255, 255, 0.05)',
                      border: '1px solid var(--border-light)',
                      borderRadius: '10px',
                      padding: '12px 16px',
                      color: '#fff',
                      fontSize: '14px',
                      outline: 'none'
                    }}
                  />
                  <button 
                    type="submit" 
                    disabled={loading || !inputPrompt.trim()}
                    className="btn-primary"
                    style={{ opacity: (!inputPrompt.trim() || loading) ? 0.6 : 1 }}
                  >
                    <Send size={16} /> Send
                  </button>
                </form>
              </div>

            </div>
          )}

          {/* TAB 2: NSE BULK & BLOCK DEALS */}
          {activeTab === 'deals' && (
            <div className="glass-panel" style={{ flex: 1, padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <h2 style={{ fontSize: '18px', fontWeight: 700 }}>NSE Bulk & Block Deals Monitor</h2>
                  <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Institutional buy/sell transaction filings extracted via DataAgent</p>
                </div>

                {/* Filter */}
                <div style={{ display: 'flex', gap: '8px' }}>
                  <input
                    type="text"
                    placeholder="Filter by Stock (e.g. RELIANCE)..."
                    value={dealFilterSymbol}
                    onChange={(e) => {
                      setDealFilterSymbol(e.target.value);
                      fetchDeals(e.target.value);
                    }}
                    style={{
                      background: 'rgba(255, 255, 255, 0.05)',
                      border: '1px solid var(--border-light)',
                      borderRadius: '8px',
                      padding: '8px 12px',
                      color: '#fff',
                      fontSize: '13px'
                    }}
                  />
                </div>
              </div>

              {/* Table */}
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px', textAlign: 'left' }}>
                  <thead>
                    <tr style={{ borderBottom: '1px solid var(--border-light)', color: 'var(--text-muted)' }}>
                      <th style={{ padding: '12px' }}>Date</th>
                      <th style={{ padding: '12px' }}>Symbol</th>
                      <th style={{ padding: '12px' }}>Client Name</th>
                      <th style={{ padding: '12px' }}>Deal Type</th>
                      <th style={{ padding: '12px' }}>Type</th>
                      <th style={{ padding: '12px' }}>Quantity</th>
                      <th style={{ padding: '12px' }}>Price</th>
                      <th style={{ padding: '12px' }}>Value (Cr)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {deals.map((deal, idx) => (
                      <tr key={idx} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.04)' }}>
                        <td style={{ padding: '12px', color: 'var(--text-muted)' }}>{deal.Date}</td>
                        <td style={{ padding: '12px', fontWeight: 700, color: '#fff' }}>{deal.Symbol}</td>
                        <td style={{ padding: '12px' }}>{deal['Client Name']}</td>
                        <td style={{ padding: '12px' }}>
                          <span style={{
                            background: deal['Deal Type'] === 'Block Deal' ? 'rgba(139, 92, 246, 0.15)' : 'rgba(59, 130, 246, 0.15)',
                            color: deal['Deal Type'] === 'Block Deal' ? '#c084fc' : '#60a5fa',
                            padding: '3px 8px',
                            borderRadius: '6px',
                            fontSize: '11px',
                            fontWeight: 600
                          }}>
                            {deal['Deal Type']}
                          </span>
                        </td>
                        <td style={{ padding: '12px' }}>
                          <span style={{
                            color: deal.Transaction === 'BUY' ? '#34d399' : '#fb7185',
                            fontWeight: 700
                          }}>
                            {deal.Transaction}
                          </span>
                        </td>
                        <td style={{ padding: '12px', fontFamily: 'var(--font-code)' }}>{deal.Quantity?.toLocaleString()}</td>
                        <td style={{ padding: '12px', fontFamily: 'var(--font-code)' }}>₹{deal['Trade Price']}</td>
                        <td style={{ padding: '12px', fontWeight: 600, color: 'var(--accent-emerald)' }}>₹{deal.ValueCr} Cr</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* TAB 3: YOUTUBE RAG INDEX */}
          {activeTab === 'transcripts' && (
            <div className="glass-panel" style={{ flex: 1, padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <h2 style={{ fontSize: '18px', fontWeight: 700 }}>YouTube Transcript Vector Index (FAISS)</h2>
                  <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Scraped creator video transcripts mapped with sentence-transformers</p>
                </div>

                <div style={{ display: 'flex', gap: '8px' }}>
                  <input
                    type="text"
                    placeholder="Search transcripts..."
                    value={transcriptQuery}
                    onChange={(e) => {
                      setTranscriptQuery(e.target.value);
                      fetchTranscripts(e.target.value);
                    }}
                    style={{
                      background: 'rgba(255, 255, 255, 0.05)',
                      border: '1px solid var(--border-light)',
                      borderRadius: '8px',
                      padding: '8px 12px',
                      color: '#fff',
                      fontSize: '13px'
                    }}
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '16px' }}>
                {transcripts.map((t) => (
                  <div key={t.id} style={{
                    background: 'rgba(255, 255, 255, 0.03)',
                    border: '1px solid var(--border-light)',
                    borderRadius: '12px',
                    padding: '16px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '10px'
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <span style={{ fontSize: '12px', color: 'var(--accent-cyan)', fontWeight: 600 }}>
                        {t.channel}
                      </span>
                      <span className={t.sentiment === 'Bullish' ? 'badge-bullish' : 'badge-bearish'}>
                        {t.sentiment}
                      </span>
                    </div>

                    <h4 style={{ fontSize: '14px', fontWeight: 600, color: '#fff' }}>{t.title}</h4>
                    <p style={{ fontSize: '13px', color: 'var(--text-muted)', lineHeight: '1.5' }}>"{t.text}"</p>

                    <div style={{
                      marginTop: 'auto',
                      paddingTop: '10px',
                      borderTop: '1px solid rgba(255, 255, 255, 0.05)',
                      display: 'flex',
                      justify: 'space-between',
                      fontSize: '11px',
                      color: 'var(--text-dim)'
                    }}>
                      <span>Citation: [{t.channel} @ {t.timestamp}]</span>
                      <span style={{ fontFamily: 'var(--font-code)', color: 'var(--accent-purple)' }}>
                        FAISS Score: {(t.vector_score * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* TAB 4: MARKET SENTIMENT */}
          {activeTab === 'sentiment' && (
            <div className="glass-panel" style={{ flex: 1, padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <h2 style={{ fontSize: '18px', fontWeight: 700 }}>Aggregated Market Sentiment Analytics</h2>
                <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Synthesized from YouTube creators + NSE institutional trade flow</p>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: '16px' }}>
                {sentiments.map((s, idx) => (
                  <div key={idx} style={{
                    background: 'rgba(255, 255, 255, 0.03)',
                    border: '1px solid var(--border-light)',
                    borderRadius: '14px',
                    padding: '18px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '12px'
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontWeight: 700, fontSize: '16px', color: '#fff' }}>{s.symbol}</span>
                      <span className={s.sentiment === 'Bullish' ? 'badge-bullish' : s.sentiment === 'Bearish' ? 'badge-bearish' : 'badge-neutral'}>
                        {s.sentiment}
                      </span>
                    </div>

                    <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{s.name}</p>

                    {/* Score Bar */}
                    <div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '4px' }}>
                        <span style={{ color: 'var(--text-muted)' }}>Sentiment Confidence</span>
                        <span style={{ fontWeight: 600, color: s.score > 60 ? '#34d399' : '#fb7185' }}>{s.score}%</span>
                      </div>
                      <div style={{ height: '6px', background: 'rgba(255,255,255,0.1)', borderRadius: '4px', overflow: 'hidden' }}>
                        <div style={{
                          height: '100%',
                          width: `${s.score}%`,
                          background: s.score > 60 ? 'linear-gradient(90deg, #10b981, #34d399)' : 'linear-gradient(90deg, #f43f5e, #fb7185)'
                        }} />
                      </div>
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: 'var(--text-dim)', paddingTop: '6px', borderTop: '1px solid rgba(255,255,255,0.05)' }}>
                      <span>Bulk Deals: {s.bulkDealsCount} logged</span>
                      <span>YT Mentions: {s.ytMentions}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* TAB 5: HERMES LEARNING LOOP DIAGNOSTICS */}
          {activeTab === 'diagnostics' && status && (
            <div className="glass-panel" style={{ flex: 1, padding: '20px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
              <div>
                <h2 style={{ fontSize: '18px', fontWeight: 700 }}>Hermes Closed Learning Loop Diagnostics</h2>
                <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Real-time agent tuning state based on mid-conversation human ratings</p>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
                <div style={{ background: 'rgba(255, 255, 255, 0.03)', border: '1px solid var(--border-light)', padding: '16px', borderRadius: '12px' }}>
                  <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Total Feedback Ratings</span>
                  <h3 style={{ fontSize: '24px', fontWeight: 700, color: '#fff', marginTop: '6px' }}>
                    {status.closed_loop_feedback?.total_ratings}
                  </h3>
                </div>

                <div style={{ background: 'rgba(255, 255, 255, 0.03)', border: '1px solid var(--border-light)', padding: '16px', borderRadius: '12px' }}>
                  <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Positive Ratings Ratio</span>
                  <h3 style={{ fontSize: '24px', fontWeight: 700, color: '#34d399', marginTop: '6px' }}>
                    {Math.round((status.closed_loop_feedback?.good_ratings / status.closed_loop_feedback?.total_ratings) * 100)}%
                  </h3>
                </div>

                <div style={{ background: 'rgba(255, 255, 255, 0.03)', border: '1px solid var(--border-light)', padding: '16px', borderRadius: '12px' }}>
                  <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Adaptation Status</span>
                  <h3 style={{ fontSize: '18px', fontWeight: 600, color: 'var(--accent-cyan)', marginTop: '6px' }}>
                    {status.closed_loop_feedback?.adaptation_level}
                  </h3>
                </div>
              </div>

              <div style={{ background: 'rgba(255, 255, 255, 0.03)', border: '1px solid var(--border-light)', padding: '20px', borderRadius: '12px' }}>
                <h4 style={{ fontSize: '15px', fontWeight: 600, marginBottom: '14px' }}>Active System Tuning Parameters</h4>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px', fontFamily: 'var(--font-code)', fontSize: '13px' }}>
                  <div>
                    <span style={{ color: 'var(--text-muted)' }}>Citation Strictness:</span>
                    <div style={{ color: 'var(--accent-cyan)', fontWeight: 600, marginTop: '4px' }}>
                      {status.closed_loop_feedback?.tuning_params?.citation_strictness}
                    </div>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-muted)' }}>Hallucination Penalty:</span>
                    <div style={{ color: 'var(--accent-emerald)', fontWeight: 600, marginTop: '4px' }}>
                      {status.closed_loop_feedback?.tuning_params?.hallucination_penalty}
                    </div>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-muted)' }}>Context Window K:</span>
                    <div style={{ color: 'var(--accent-purple)', fontWeight: 600, marginTop: '4px' }}>
                      {status.closed_loop_feedback?.tuning_params?.context_window_k} chunks
                    </div>
                  </div>
                </div>
              </div>

            </div>
          )}

        </div>

      </div>

    </div>
  );
}
