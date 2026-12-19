import { useEffect, useState } from "react";
import {
  Activity, Bot, ChevronRight, CircleHelp, Cpu, Database, Globe2,
  HardDrive, LayoutDashboard, LockKeyhole, Network, Server, Settings,
  ShieldCheck, TerminalSquare, LogOut, LoaderCircle
} from "lucide-react";

const navigation = [
  { title: "Pulpit", icon: LayoutDashboard },
  { title: "Asystent AI", icon: Bot },
  { title: "Terminal", icon: TerminalSquare },
  { title: "Menedżer plików", icon: HardDrive },
  { title: "Strony WWW", icon: Globe2 },
  { title: "Usługi", icon: Server },
  { title: "Bazy danych", icon: Database },
  { title: "Sieć i domeny", icon: Network },
  { title: "Historia działań", icon: Activity },
  { title: "Ustawienia", icon: Settings },
];

function App() {
  const [active, setActive] = useState("Pulpit");
  const [api, setApi] = useState("Sprawdzanie");
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch("/api/health").then(r => { if (!r.ok) throw new Error(); return r.json(); })
      .then(() => setApi("API online")).catch(() => setApi("API niedostępne"));
    fetch("/api/auth/me", { credentials: "include" })
      .then(r => r.ok ? r.json() : null).then(data => setUser(data?.user || null))
      .catch(() => setUser(null)).finally(() => setChecking(false));
  }, []);

  async function signIn(e) {
    e.preventDefault(); setBusy(true); setError("");
    try {
      const response = await fetch("/api/auth/login", {
        method: "POST", credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Logowanie nie powiodło się");
      setUser(data.user); setPassword("");
    } catch (err) { setError(err.message || "Nie udało się połączyć z API"); }
    finally { setBusy(false); }
  }

  async function signOut() {
    await fetch("/api/auth/logout", { method: "POST", credentials: "include" }).catch(() => {});
    setUser(null);
  }

  if (checking) return <div className="auth-screen"><div className="auth-card"><div className="brand-mark">E</div><p>Sprawdzanie sesji...</p></div></div>;
  if (!user) return <div className="auth-screen"><form className="auth-card" onSubmit={signIn}>
    <div className="brand-mark">E</div><div className="eyebrow">CENTRUM DOWODZENIA</div>
    <h1>Witaj <em>ponownie.</em></h1><p>Zaloguj się do EnCiK VPS Manager.</p>
    <label>Adres e-mail</label><input type="email" autoComplete="username" required value={email} onChange={e => setEmail(e.target.value)} placeholder="admin@example.com"/>
    <label>Hasło</label><input type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} placeholder="Wpisz hasło"/>
    {error && <div className="auth-error">{error}</div>}
    <button className="login-btn" disabled={busy}>{busy ? <LoaderCircle size={17} className="spin"/> : <LockKeyhole size={17}/>} Zaloguj się</button>
    <small className="auth-foot">Dostęp tylko dla zaproszonych użytkowników.</small>
  </form></div>;

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark">E</div><div><b>EnCiK</b><small>VPS MANAGER</small></div></div>
      <div className="workspace"><span className="pulse" /> CENTRUM ZARZĄDZANIA</div>
      <nav>{navigation.map(({title, icon: Icon}) => <button key={title} className={active === title ? "nav-item selected" : "nav-item"} onClick={() => setActive(title)}><Icon size={17}/><span>{title}</span>{active === title && <ChevronRight size={15}/>}</button>)}</nav>
      <div className="sidebar-bottom"><div className="secure"><ShieldCheck size={18}/><div><b>Bezpieczna sesja</b><small>Połączenie aktywne</small></div></div><div className="profile"><div className="avatar">{user.email.slice(0,1).toUpperCase()}</div><div><b>{user.email}</b><small>{roleName(user.role)}</small></div><button className="logout-btn" title="Wyloguj" onClick={signOut}><LogOut size={16}/></button></div></div>
    </aside>
    <main className="main">
      <header className="topbar"><div className="crumb"><span>EnCiK VPS Manager</span><i>/</i><b>{active}</b></div><div className="top-actions"><span className="status"><span className="pulse"/> {api}</span><button className="icon-btn" title="Pomoc"><CircleHelp size={18}/></button><div className="avatar small">{user.email.slice(0,1).toUpperCase()}</div></div></header>
      <section className="content">
        <div className="welcome"><div><div className="eyebrow">CENTRUM DOWODZENIA <span>•</span> 01 / OVERVIEW</div><h1>Witaj w centrum<br/><em>zarządzania.</em></h1><p>Pełna kontrola nad Twoim serwerem. Wszystko w jednym miejscu.</p></div><div className="orb"><div className="orb-core"><Server size={35}/></div><span className="orbit o1"/><span className="orbit o2"/></div></div>
        <div className="section-heading"><div><span className="eyebrow">MONITORING</span><h2>Status infrastruktury</h2></div><span className="updated"><span className="pulse"/> OSTATNI ODCZYT: TERAZ</span></div>
        <div className="metrics"><Metric icon={Cpu} label="Procesor" value="--" unit="%" note="Oczekiwanie na agenta"/><Metric icon={Database} label="Pamięć RAM" value="--" unit="GB" note="Oczekiwanie na agenta"/><Metric icon={HardDrive} label="Dysk" value="--" unit="GB" note="Oczekiwanie na agenta"/><Metric icon={Activity} label="Obciążenie" value="--" unit="" note="Oczekiwanie na agenta"/></div>
        <div className="section-heading lower"><div><span className="eyebrow">SZYBKI DOSTĘP</span><h2>Narzędzia operacyjne</h2></div></div>
        <div className="tools-grid"><Tool icon={Bot} title="Asystent AI" desc="Pomoc w zarządzaniu serwerem" onClick={() => setActive("Asystent AI")}/><Tool icon={Globe2} title="Strony WWW" desc="Witryny i wdrożenia" onClick={() => setActive("Strony WWW")}/><Tool icon={TerminalSquare} title="Terminal" desc="Konsola serwera" onClick={() => setActive("Terminal")}/><Tool icon={ShieldCheck} title="Bezpieczeństwo" desc="Konta i uprawnienia" onClick={() => setActive("Ustawienia")}/></div>
        <div className="notice"><div className="notice-icon"><LockKeyhole size={19}/></div><div><b>Tryb bezpiecznego uruchomienia</b><p>Logowanie jest aktywne. Połączenie z VPS, terminal i operacje administracyjne wymagają jeszcze wdrożenia agenta oraz dodatkowych kontroli dostępu.</p></div><span className="tag">ETAP 02</span></div>
        <footer>ENCIK VPS MANAGER <span>•</span> PANEL ADMINISTRACYJNY <span className="foot-right">WERSJA 0.2.0</span></footer>
      </section>
    </main>
  </div>;
}
function roleName(role) { return ({owner:"Właściciel",administrator:"Administrator",operator:"Operator",observer:"Obserwator"})[role] || "Użytkownik"; }
function Metric({icon: Icon,label,value,unit,note}) { return <article className="metric"><div className="metric-top"><span>{label}</span><Icon size={18}/></div><div className="metric-value">{value}<small>{unit}</small></div><div className="metric-note"><span className="dot"/> {note}</div><div className="meter"><i/></div></article>; }
function Tool({icon: Icon,title,desc,onClick}) { return <button className="tool" onClick={onClick}><div className="tool-icon"><Icon size={20}/></div><div><b>{title}</b><small>{desc}</small></div><ChevronRight size={17}/></button>; }
export default App;
