import { useEffect, useState } from "react";
import {
  Activity, Bot, ChevronRight, CircleHelp, Cpu, Database, Globe2,
  HardDrive, LayoutDashboard, LockKeyhole, Menu, Network, RefreshCw,
  Server, Settings, ShieldCheck, TerminalSquare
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
  useEffect(() => {
    fetch("/api/health").then(r => {
      if (!r.ok) throw new Error();
      return r.json();
    }).then(() => setApi("Połączono")).catch(() => setApi("Tryb demonstracyjny"));
  }, []);

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark">E</div><div><b>EnCiK</b><small>VPS MANAGER</small></div></div>
      <div className="workspace"><span className="pulse" /> CENTRUM ZARZĄDZANIA</div>
      <nav>{navigation.map(({title, icon: Icon}) => <button key={title} className={active === title ? "nav-item selected" : "nav-item"} onClick={() => setActive(title)}><Icon size={17}/><span>{title}</span>{active === title && <ChevronRight size={15}/>}</button>)}</nav>
      <div className="sidebar-bottom"><div className="secure"><ShieldCheck size={18}/><div><b>Bezpieczna sesja</b><small>Panel w budowie</small></div></div><div className="profile"><div className="avatar">E</div><div><b>Właściciel</b><small>Administrator główny</small></div><Settings size={17}/></div></div>
    </aside>
    <main className="main">
      <header className="topbar"><div className="crumb"><span>EnCiK VPS Manager</span><i>/</i><b>{active}</b></div><div className="top-actions"><span className="status"><span className="pulse"/> {api}</span><button className="icon-btn" title="Pomoc"><CircleHelp size={18}/></button><div className="avatar small">E</div></div></header>
      <section className="content">
        <div className="welcome"><div><div className="eyebrow">CENTRUM DOWODZENIA <span>•</span> 01 / OVERVIEW</div><h1>Witaj w centrum<br/><em>zarządzania.</em></h1><p>Pełna kontrola nad Twoim serwerem. Wszystko w jednym miejscu.</p></div><div className="orb"><div className="orb-core"><Server size={35}/></div><span className="orbit o1"/><span className="orbit o2"/></div></div>
        <div className="section-heading"><div><span className="eyebrow">MONITORING</span><h2>Status infrastruktury</h2></div><span className="updated"><span className="pulse"/> OSTATNI ODCZYT: TERAZ</span></div>
        <div className="metrics">
          <Metric icon={Cpu} label="Procesor" value="--" unit="%" note="Oczekiwanie na agenta" />
          <Metric icon={Database} label="Pamięć RAM" value="--" unit="GB" note="Oczekiwanie na agenta" />
          <Metric icon={HardDrive} label="Dysk" value="--" unit="GB" note="Oczekiwanie na agenta" />
          <Metric icon={Activity} label="Obciążenie" value="--" unit="" note="Oczekiwanie na agenta" />
        </div>
        <div className="section-heading lower"><div><span className="eyebrow">SZYBKI DOSTĘP</span><h2>Narzędzia operacyjne</h2></div></div>
        <div className="tools-grid">
          <Tool icon={Bot} title="Asystent AI" desc="Pomoc w zarządzaniu serwerem" onClick={() => setActive("Asystent AI")} />
          <Tool icon={Globe2} title="Strony WWW" desc="Witryny i wdrożenia" onClick={() => setActive("Strony WWW")} />
          <Tool icon={TerminalSquare} title="Terminal" desc="Konsola serwera" onClick={() => setActive("Terminal")} />
          <Tool icon={ShieldCheck} title="Bezpieczeństwo" desc="Konta i uprawnienia" onClick={() => setActive("Ustawienia")} />
        </div>
        <div className="notice"><div className="notice-icon"><LockKeyhole size={19}/></div><div><b>Tryb bezpiecznego uruchomienia</b><p>Połączenie z VPS, terminal i operacje administracyjne zostaną aktywowane po wdrożeniu agenta oraz systemu uprawnień.</p></div><span className="tag">ETAP 01</span></div>
        <footer>ENCIK VPS MANAGER <span>•</span> PANEL ADMINISTRACYJNY <span className="foot-right">WERSJA 0.1.0</span></footer>
      </section>
    </main>
  </div>;
}

function Metric({icon: Icon, label, value, unit, note}) {
  return <article className="metric"><div className="metric-top"><span>{label}</span><Icon size={18}/></div><div className="metric-value">{value}<small>{unit}</small></div><div className="metric-note"><span className="dot"/> {note}</div><div className="meter"><i/></div></article>;
}
function Tool({icon: Icon, title, desc, onClick}) {
  return <button className="tool" onClick={onClick}><div className="tool-icon"><Icon size={20}/></div><div><b>{title}</b><small>{desc}</small></div><ChevronRight size={17}/></button>;
}
export default App;
