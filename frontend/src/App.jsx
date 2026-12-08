import { useEffect, useMemo, useState } from 'react';
import axios from 'axios';
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Building2, MapPin, Tags, Database, RefreshCw, Search, Upload, Download, AlertCircle } from 'lucide-react';

const API = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api').replace(/\/$/, '');
const http = axios.create({ baseURL: API, timeout: 15000 });
const COLORS = ['#4263eb', '#12b886', '#f59f00', '#e64980', '#7950f2', '#0ca678', '#e8590c'];
const OTHER_COLOR = '#adb5bd';

// Keep only the biggest `n` items and add the rest together as one "Other" item.
// This keeps charts readable even when there are 40+ categories.
function topN(data, n) {
  if (!data || data.length <= n) return data || [];
  const sorted = [...data].sort((a, b) => b.count - a.count);
  const top = sorted.slice(0, n);
  const otherCount = sorted.slice(n).reduce((sum, item) => sum + item.count, 0);
  return [...top, { name: 'Other', count: otherCount }];
}

function Stat({ icon: Icon, label, value }) {
  return <div className="stat"><div className="stat-icon"><Icon size={19} /></div><div><p>{label}</p><strong>{value ?? '—'}</strong></div></div>;
}


function ChartCard({ title, data, type = 'bar', top = 8 }) {
  const shown = useMemo(() => topN(data, top), [data, top]);
  const hidden = (data?.length || 0) - top;
  return (
    <section className="panel chart-panel">
      <h3>{title}</h3>
      {!shown.length ? (
        <div className="empty">No data yet</div>
      ) : (
        <>
          <ResponsiveContainer width="100%" height={250}>
            {type === 'pie' ? (
              <PieChart>
                <Pie data={shown} dataKey="count" nameKey="name" cx="50%" cy="50%" outerRadius={88} label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                  {shown.map((entry, i) => <Cell key={entry.name} fill={entry.name === 'Other' ? OTHER_COLOR : COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            ) : (

              <BarChart data={shown} layout="vertical" margin={{ top: 8, right: 24, left: 8, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="name" width={105} interval={0} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" radius={[0, 5, 5, 0]}>
                  {shown.map(entry => <Cell key={entry.name} fill={entry.name === 'Other' ? OTHER_COLOR : COLORS[0]} />)}
                </Bar>
              </BarChart>
            )}
          </ResponsiveContainer>
          {hidden > 0 && <small style={{ display: 'block', textAlign: 'center', color: '#98a2b3', fontSize: 11, marginTop: 4 }}>Showing top {top} of {data.length}; the rest are grouped as "Other".</small>}
        </>
      )}
    </section>
  );
}

export default function App() {
  const [summary, setSummary] = useState(null);
  const [cities, setCities] = useState([]); const [categories, setCategories] = useState([]); const [sources, setSources] = useState([]);
  const [rows, setRows] = useState([]); const [city, setCity] = useState(''); const [category, setCategory] = useState(''); const [search, setSearch] = useState('');
  const [json, setJson] = useState(''); const [notice, setNotice] = useState(''); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);

  async function loadDashboard() {
    setError('');
    try {
      const [s, c, cat, src] = await Promise.all([
        http.get('/dashboard/summary'), http.get('/dashboard/city-wise'), http.get('/dashboard/category-wise'), http.get('/dashboard/source-wise')
      ]);
      setSummary(s.data); setCities(c.data); setCategories(cat.data); setSources(src.data);
    } catch (e) { setError(e.response?.data?.detail || 'Could not connect to the API. Start the Django backend and check the database.'); }
  }
  async function loadListings() {
    try {
      const params = { limit: 500, offset: 0 };
      if (city) params.city = city; if (category) params.category = category; if (search.trim()) params.search = search.trim();
      const r = await http.get('/listings', { params }); setRows(r.data);
    } catch (e) { setError(e.response?.data?.detail || 'Could not load listings.'); }
  }
  async function refresh() { setBusy(true); await Promise.all([loadDashboard(), loadListings()]); setBusy(false); }
  useEffect(() => { loadDashboard(); }, []);
  useEffect(() => { const t = setTimeout(loadListings, 250); return () => clearTimeout(t); }, [city, category, search]);


  const cityOptions = useMemo(() => [...new Set(cities.map(x => x.name))].sort(), [cities]);
  const categoryOptions = useMemo(() => [...new Set(categories.map(x => x.name))].sort(), [categories]);

  async function importJson(e) {
    e.preventDefault(); setNotice(''); setError('');
    let payload;
    try { payload = JSON.parse(json); } catch { setError('Invalid JSON. Paste an array of listing objects.'); return; }
    if (!Array.isArray(payload) || !payload.length) { setError('The JSON must be a non-empty array.'); return; }
    setBusy(true);
    try {
      const r = await http.post('/listings/bulk', payload);
      setNotice(`Import complete: ${r.data.inserted} inserted, ${r.data.skipped_duplicates} duplicates skipped.`);
      setJson(''); await Promise.all([loadDashboard(), loadListings()]);
    } catch (e2) { setError(e2.response?.data?.detail || 'Import failed. Check each record has business_name, category, city, address and source.'); }
    finally { setBusy(false); }
  }
  function exportCsv() {
    if (!rows.length) return;
    const cols = ['business_name', 'category', 'city', 'address', 'phone', 'source'];
    const quote = v => `"${String(v ?? '').replaceAll('"', '""')}"`;
    const csv = [cols.join(','), ...rows.map(r => cols.map(k => quote(r[k])).join(','))].join('\n');
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8;' }));
    const a = document.createElement('a'); a.href = url; a.download = 'business-listings.csv'; a.click(); URL.revokeObjectURL(url);
  }

  return <main className="wrap">
    <header className="top"><div><div className="eyebrow">BUSINESS INTELLIGENCE</div><h1>Business Listings Dashboard</h1><p>View, filter and manage business listings in one place.</p></div><button className="secondary" onClick={refresh} disabled={busy}><RefreshCw size={16} /> Refresh</button></header>
    {error && <div className="alert error"><AlertCircle size={17} />{error}</div>}{notice && <div className="alert success">{notice}</div>}
    <div className="stats"><Stat icon={Building2} label="Total listings" value={summary?.total_listings?.toLocaleString()} /><Stat icon={MapPin} label="Cities" value={summary?.cities} /><Stat icon={Tags} label="Categories" value={summary?.categories} /><Stat icon={Database} label="Sources" value={summary?.sources} /></div>
    <div className="charts"><ChartCard title="Listings by city" data={cities} top={8} /><ChartCard title="Listings by category" data={categories} top={8} /><ChartCard title="Listings by source" data={sources} type="pie" top={6} /></div>
    <section className="panel listings"><div className="section-head"><div><h2>Business listings</h2><p>{rows.length} records shown (maximum 500)</p></div><button className="secondary" onClick={exportCsv}><Download size={16} /> Export CSV</button></div>
      <div className="filters"><div className="search"><Search size={16} /><input placeholder="Search business or address" value={search} onChange={e => setSearch(e.target.value)} /></div><select value={city} onChange={e => setCity(e.target.value)}><option value="">All cities</option>{cityOptions.map(x => <option key={x}>{x}</option>)}</select><select value={category} onChange={e => setCategory(e.target.value)}><option value="">All categories</option>{categoryOptions.map(x => <option key={x}>{x}</option>)}</select></div>
      <div className="table-wrap"><table><thead><tr><th>Business</th><th>Category</th><th>City</th><th>Address</th><th>Phone</th><th>Source</th></tr></thead><tbody>{rows.map(r => <tr key={r.id}><td className="business">{r.business_name}</td><td>{r.category}</td><td>{r.city}</td><td>{r.address}</td><td>{r.phone || '—'}</td><td><span className="tag">{r.source}</span></td></tr>)}{!rows.length && <tr><td colSpan="6" className="empty">No listings found. Import data or clear the filters.</td></tr>}</tbody></table></div>
    </section>
    <section className="panel importer"><div className="section-head"><div><h2>Bulk import listings</h2><p>Paste a JSON array and send it to the Django bulk endpoint.</p></div><Upload size={20} /></div>
      <form onSubmit={importJson}><textarea value={json} onChange={e => setJson(e.target.value)} placeholder={'[\n  {\n    "business_name": "Example Cafe",\n    "category": "Restaurant",\n    "city": "Indore",\n    "address": "Vijay Nagar, Indore",\n    "phone": "+91 9876543210",\n    "source": "Manual Entry"\n  }\n]'} rows={8} /><div className="form-foot"><small>Required: business_name, category, city, address, source. Phone is optional. Maximum 5,000 records per request.</small><button className="primary" disabled={busy || !json.trim()}>{busy ? 'Please wait…' : 'Import listings'}</button></div></form>
    </section>
    <footer>Business Listings Dashboard · React + Django REST Framework + MySQL</footer>
  </main>;
}