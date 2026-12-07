import { useEffect, useRef, useState } from 'react';
import { Database, MessageSquare, Activity, History, Plus, Send, Loader2, Code, BookOpen } from 'lucide-react';
import { queryAnalyst, healthCheck } from './services/api';
import { QueryResponse } from './types';
import './App.css';

type Turn = { question: string; response?: QueryResponse; error?: string; elapsed?: number };
const examples = ['What was revenue by region last quarter?', 'Show top 10 products by sales', 'How many customers placed orders?'];
const ms = (n?: number | null) => n == null ? 'Not recorded' : n.toFixed(0) + ' ms';

export default function App() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [selected, select] = useState(-1);
  const [question, setQuestion] = useState('');
  const [busy, setBusy] = useState(false);
  const [health, setHealth] = useState('Checking');
  const [tab, setTab] = useState<'trace'|'session'>('trace');
  const lock = useRef(false);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let active = true;
    const check = () => healthCheck().then(() => { if (active) setHealth('API ready'); }).catch(() => { if (active) setHealth('API unavailable'); });
    check(); const timer = window.setInterval(check, 15000);
    return () => { active = false; window.clearInterval(timer); };
  }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth' }); }, [turns]);
  async function ask(value: string) {
    const q = value.trim();
    if (q.length < 3 || lock.current) return;
    lock.current = true; setBusy(true); setQuestion('');
    const index = turns.length; select(index);
    setTurns(old => [...old, { question: q }]);
    const start = performance.now();
    try {
      const response = await queryAnalyst(q, 'web-user');
      setTurns(old => old.map((t, i) => i === index ? { ...t, response, elapsed: performance.now()-start } : t));
    } catch {
      setTurns(old => old.map((t,i) => i === index ? { ...t, error: 'Query request failed. Check API availability and configuration.', elapsed: performance.now()-start } : t));
    } finally { lock.current = false; setBusy(false); }
  }
  const current = turns[selected];
  const meta = current?.response?.metadata;
  const samples = turns.flatMap(t => t.elapsed == null ? [] : [t.elapsed]).sort((a,b)=>a-b);
  const percentile = (p:number) => samples.length ? samples[Math.ceil(samples.length*p)-1] : undefined;
  return <div className="workspace">
    <header className="topbar"><Database size={25}/><strong>SQL RAG Analyst</strong><span className="muted subtitle">Business intelligence workspace</span><span className="health">{health}</span></header>
    <aside className="navigation"><button className="primary" disabled={busy} onClick={()=>{setTurns([]);select(-1);}}><Plus size={16}/> New chat</button>
      <h3><History size={16}/> Session history</h3>
      {turns.length===0 && <p className="muted">No queries yet.</p>}
      {turns.map((t,i)=><button key={i} className={'history '+(selected===i?'active':'')} onClick={()=>{select(i);document.getElementById('turn-'+i)?.scrollIntoView({behavior:'smooth'});}}>{t.question}</button>)}
      <p className="sidebar-note">Local prototype · Independent queries · History is retained only in this tab.</p>
    </aside>
    <main className="chat"><div className="chat-heading"><h1><MessageSquare size={20}/> Analyst workspace</h1><p className="muted">Ask a question, inspect the SQL and verify the data.</p></div>
      <div className="conversation" aria-live="polite">
      {!turns.length && <section className="welcome"><Database size={36}/><h2>What would you like to analyze?</h2><p className="muted">Explore the configured dataset using natural language.</p>{examples.map(q=><button key={q} onClick={()=>ask(q)}>{q}</button>)}</section>}
      {turns.map((t,i)=><section id={'turn-'+i} key={i} className="turn"><div className="question"><small>YOU</small><p>{t.question}</p></div><article className="answer"><strong>Analyst</strong>
        {t.error ? <p role="alert">{t.error}</p> : !t.response ? <p><Loader2 className="spin" size={16}/> Processing query…</p> : <><p>{t.response.answer}</p>
        {t.response.transparency?.sql_executed && <details open><summary><Code size={16}/> SQL {t.response.error?'(not confirmed executed)':''}</summary><pre>{t.response.transparency.sql_executed}</pre></details>}
        {t.response.data && <details open><summary>Result preview · {t.response.data.row_count} rows</summary><div className="table-scroll"><table><thead><tr>{t.response.data.columns.map(c=><th key={c}>{c}</th>)}</tr></thead><tbody>{t.response.data.data.slice(0,100).map((row,j)=><tr key={j}>{t.response!.data!.columns.map(c=><td key={c}>{String(row[c]??'—')}</td>)}</tr>)}</tbody></table></div>{t.response.data.row_count>100 && <small>Showing first 100 returned rows.</small>}{t.response.data.truncated && <small> Results truncated by server.</small>}</details>}
        {t.response.transparency && <details><summary><BookOpen size={16}/> Sources and assumptions</summary>{t.response.transparency.citations.map((c,j)=><div className="source" key={j}><strong>{c.source}</strong><p>{c.content}</p></div>)}{t.response.transparency.assumptions.map((a,j)=><p key={j}>{a}</p>)}{!t.response.transparency.citations.length && <p>No citations returned.</p>}</details>}</>}
      </article></section>)}
      <div ref={end}/></div>
      <form className="composer" onSubmit={e=>{e.preventDefault();ask(question);}}><input aria-label="Data question" value={question} onChange={e=>setQuestion(e.target.value)} placeholder="Ask a question about your data…" maxLength={4000}/><button className="primary" disabled={busy||question.trim().length<3} aria-label="Send question"><Send size={19}/></button></form>
    </main>
    <aside className="inspector"><h3><Activity size={19}/> Observability</h3><div className="tabs"><button className={tab==='trace'?'active':''} onClick={()=>setTab('trace')}>Query trace</button><button className={tab==='session'?'active':''} onClick={()=>setTab('session')}>Session</button></div>
    {tab==='trace'? <><p className="muted">{current?.question ?? 'Select or run a query.'}</p><div className="metrics">{[
      ['Browser latency',ms(current?.elapsed)],['Server latency',ms(meta?.total_latency_ms)],['Database time',ms(meta?.execution_time_ms)],['Rows returned',meta?.rows_returned??'—'],['LLM calls',meta?.llm_calls??'—'],['Prompt tokens',meta?.prompt_tokens??'—'],['Output tokens',meta?.completion_tokens??'—'],['SQL validation',meta?.sql_validated==null?'Not recorded':meta.sql_validated?'Passed':'Rejected']
    ].map(([label,value])=><div key={label}><small>{label}</small><strong>{value}</strong></div>)}</div><h3>Trace ID</h3><p className="trace-id">{meta?.trace_id??'Not recorded'}</p><h3>Workflow stages</h3>{Object.entries(meta?.stage_latency_ms??{}).map(([stage,duration])=><div className="stage" key={stage}><span>{stage}</span><span>{ms(duration)}</span></div>)}<h3>Evaluation</h3><p className="muted">Offline correctness and grounding evaluations are not live scores.</p></>:<><h3>Browser latency · this session</h3><div className="metrics">{[['Requests',samples.length],['p50',ms(percentile(.5))],['p95',ms(percentile(.95))],['p99',ms(percentile(.99))]].map(([k,v])=><div key={k}><small>{k}</small><strong>{v}</strong></div>)}</div><p className="muted">Includes completed failed requests. Small samples are not reliable benchmarks.</p></>}
    </aside>
  </div>;
}
