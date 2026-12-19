import {useCallback,useEffect,useState} from "react";
import {Activity,Bot,ChevronRight,CircleHelp,Cpu,Database,Globe2,HardDrive,Folder,FileText,ArrowUp,Archive,LayoutDashboard,LockKeyhole,Network,Server,Settings,ShieldCheck,TerminalSquare,LogOut,LoaderCircle,ArrowUpRight,Zap,RefreshCw,Users,Clock3,Gauge,Radio,Sparkles,Menu,X,ShieldAlert} from "lucide-react";
const groups=[{name:"PRZEGLĄD",items:[["Pulpit",LayoutDashboard],["Monitoring",Activity]]},{name:"ZARZĄDZANIE",items:[["Asystent AI",Bot],["Terminal",TerminalSquare],["Menedżer plików",HardDrive],["Strony WWW",Globe2],["Usługi",Server],["Bazy danych",Database],["Sieć i domeny",Network]]},{name:"SYSTEM",items:[["Kopie zapasowe",Archive],["Użytkownicy",Users],["Role i uprawnienia",ShieldCheck],["Historia działań",Clock3],["Ustawienia",Settings]]}];
const roleName=r=>({owner:"Właściciel",administrator:"Administrator",operator:"Operator",observer:"Obserwator"})[r]||r||"Użytkownik";
const uptime=s=>{if(!s)return "—";return Math.floor(s/86400)+"d "+Math.floor(s%86400/3600)+"h "+Math.floor(s%3600/60)+"m"};
export default function App(){
const[active,setActive]=useState("Pulpit"),[api,setApi]=useState("SPRAWDZANIE"),[user,setUser]=useState(null),[checking,setChecking]=useState(true),[email,setEmail]=useState(""),[password,setPassword]=useState(""),[error,setError]=useState(""),[busy,setBusy]=useState(false),[metrics,setMetrics]=useState(null),[now,setNow]=useState(new Date()),[mobile,setMobile]=useState(false);
const load=useCallback(async()=>{try{const r=await fetch("/api/system/metrics",{credentials:"include"});if(!r.ok)throw Error();setMetrics(await r.json());setApi("SYSTEM DZIAŁA")}catch{setApi("API NIEDOSTĘPNE")}},[]);
useEffect(()=>{fetch("/api/auth/me",{credentials:"include"}).then(r=>r.ok?r.json():null).then(d=>setUser(d?.user||null)).catch(()=>setUser(null)).finally(()=>setChecking(false))},[]);
useEffect(()=>{if(!user)return;load();const id=setInterval(()=>{load();setNow(new Date())},10000);return()=>clearInterval(id)},[user,load]);
async function login(e){e.preventDefault();setBusy(true);setError("");try{const r=await fetch("/api/auth/login",{method:"POST",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,password})});const d=await r.json();if(!r.ok)throw Error(d.detail||"Logowanie nie powiodło się");setUser(d.user);setPassword("")}catch(e){setError(e.message)}finally{setBusy(false)}}
async function logout(){await fetch("/api/auth/logout",{method:"POST",credentials:"include"}).catch(()=>{});setUser(null);setMetrics(null)}
if(checking)return <div className="boot"><div className="boot-logo">E</div><div className="boot-line"/><span>URUCHAMIANIE ŚRODOWISKA</span></div>;
if(!user)return <div className="auth-screen"><div className="auth-visual"><div className="auth-grid"/><div className="auth-glow"/><div className="auth-word">KONTROLA<span>.</span></div><div className="auth-caption">INFRASTRUKTURA / INTELIGENCJA / KONTROLA</div><div className="auth-orbit"><div/></div></div><form className="auth-card" onSubmit={login}><div className="auth-brand"><div className="brand-mark">E</div><span>ENCIK <b>VPS MANAGER</b></span></div><div className="eyebrow">STREFA ADMINISTRATORA</div><h1>Przejmij<br/><em>kontrolę.</em></h1><p>Zaloguj się do swojego centrum zarządzania.</p><label>Adres e-mail</label><input type="email" autoComplete="username" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="admin@example.com"/><label>Hasło</label><input type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)} placeholder="••••••••••••"/>{error&&<div className="auth-error">{error}</div>}<button className="login-btn" disabled={busy}>{busy?<LoaderCircle className="spin" size={17}/>:<LockKeyhole size={17}/>} WEJDŹ DO SYSTEMU <ArrowUpRight size={16}/></button><div className="auth-foot"><ShieldCheck size={14}/> Szyfrowana sesja administratora</div></form></div>;
return <div className="app-shell"><aside className={"sidebar "+(mobile?"mobile-open":"")}><div className="brand"><div className="brand-mark">E</div><div><b>EnCiK<span>.</span></b><small>CENTRUM ZARZĄDZANIA VPS</small></div><button className="mobile-close" onClick={()=>setMobile(false)}><X size={18}/></button></div><div className="server-select"><div className="server-icon"><Server size={17}/></div><div><small>AKTYWNY SERWER</small><b>{metrics?.hostname||"Twój VPS"}</b></div><span className="live-dot"/></div><nav>{groups.map(g=><div className="nav-group" key={g.name}><div className="nav-label">{g.name}</div>{g.items.map(([label,Icon])=><button key={label} onClick={()=>{setActive(label);setMobile(false)}} className={"nav-item "+(active===label?"active":"")}><Icon size={17}/><span>{label}</span>{active===label&&<span className="nav-active-mark"/>}</button>)}</div>)}</nav><div className="sidebar-bottom"><div className="ai-status"><div className="ai-spark"><Sparkles size={16}/></div><div><b>INTELIGENCJA ENCIK</b><small>Moduł AI oczekuje na konfigurację</small></div><span className="tiny-live"/></div><div className="profile"><div className="avatar">{user.email.slice(0,1).toUpperCase()}</div><div className="profile-copy"><b>{user.email}</b><small>{roleName(user.role)}</small></div><button title="Wyloguj" onClick={logout}><LogOut size={16}/></button></div></div></aside>{mobile&&<button className="scrim" onClick={()=>setMobile(false)} aria-label="Zamknij menu"/>}
<main className="main-panel"><header className="topbar"><div className="top-left"><button className="menu-toggle" onClick={()=>setMobile(true)}><Menu size={19}/></button><span className="breadcrumb">ENCIK <i>/</i> {active.toUpperCase()}</span></div><div className="top-right"><div className="system-state"><span className="live-dot"/>{api}</div><span className="top-divider"/><span className="clock">{now.toLocaleTimeString("pl-PL",{hour:"2-digit",minute:"2-digit"})}</span><button className="help-button" title="Pomoc"><CircleHelp size={17}/></button><div className="avatar top-avatar">{user.email.slice(0,1).toUpperCase()}</div></div></header>
<div className="page-content">{active==="Role i uprawnienia"?<RoleView user={user}/>:active==="Usługi"?<ServicesView/>:active==="Bazy danych"?<DatabaseView/>:active==="Kopie zapasowe"?<BackupsView/>:active==="Menedżer plików"?<FileManagerView/>:active==="Strony WWW"?<SitesView user={user}/>:active==="Sieć i domeny"?<DomainsView/>:active==="Monitoring"?<MonitoringView metrics={metrics} load={load}/>:active==="Użytkownicy"||active==="Historia działań"?<AdminView active={active} user={user}/>:active==="Ustawienia"?<SettingsView/>:active==="Pulpit"?<><section className="hero"><div className="hero-copy"><div className="eyebrow"><span className="eyebrow-line"/> PRZEGLĄD SYSTEMU <span className="eyebrow-index">01 — 04</span></div><h1>Twoje centrum.<br/><em>Twoje zasady.</em></h1><p>Infrastruktura pod pełną kontrolą. Monitoruj, zarządzaj i działaj bez ograniczeń.</p><div className="hero-meta"><span><span className="live-dot"/> {api}</span><span>•</span><span>{metrics?.platform||"LINUX"} / NODE</span></div></div><div className="hero-art"><div className="hero-ring ring-a"/><div className="hero-ring ring-b"/><div className="hero-ring ring-c"/><div className="hero-core"><div className="core-logo">E<span>.</span></div><small>RDZEŃ ENCIK</small></div><div className="float-chip chip-a"><Radio size={13}/> SYSTEM NA ŻYWO</div><div className="float-chip chip-b"><ShieldCheck size={13}/> BEZPIECZNY WĘZEŁ</div><div className="art-cross cross-a">+</div><div className="art-cross cross-b">+</div></div><div className="hero-index">EC<span> / </span>001</div></section>
<section className="section-head"><div><div className="eyebrow">WYDOLNOŚĆ / NA ŻYWO</div><h2>Stan infrastruktury</h2></div><button className="refresh-btn" onClick={load}><RefreshCw size={14}/> ODŚWIEŻ DANE</button></section>
<div className="metric-grid"><Metric icon={Cpu} label="OBCIĄŻENIE CPU" value={metrics?metrics.cpu_percent.toFixed(1):"—"} unit="%" percent={metrics?.cpu_percent||0} detail="UŻYCIE PROCESORA" tone="cyan"/><Metric icon={Database} label="PAMIĘĆ RAM" value={metrics?metrics.memory_used_gb.toFixed(1):"—"} unit="GB" percent={metrics?.memory_percent||0} detail={metrics?metrics.memory_percent.toFixed(1)+"% Z "+metrics.memory_total_gb.toFixed(1)+" GB":"OCZEKIWANIE NA DANE"} tone="violet"/><Metric icon={HardDrive} label="PRZESTRZEŃ DYSKOWA" value={metrics?metrics.disk_used_gb.toFixed(1):"—"} unit="GB" percent={metrics?.disk_percent||0} detail={metrics?metrics.disk_percent.toFixed(1)+"% Z "+metrics.disk_total_gb.toFixed(1)+" GB":"OCZEKIWANIE NA DANE"} tone="blue"/><Metric icon={Gauge} label="CZAS PRACY" value={metrics?uptime(metrics.uptime_seconds):"—"} unit="" percent={null} detail="NIEPRZERWANA PRACA SERWERA" tone="green"/></div>
<div className="lower-grid"><section className="quick-panel"><div className="section-head compact"><div><div className="eyebrow">SZYBKIE OPERACJE</div><h2>Centrum narzędzi</h2></div><span className="panel-count">04 MODUŁY</span></div><div className="quick-grid"><Quick icon={Bot} title="Asystent AI" desc="Inteligentne wsparcie" onClick={()=>setActive("Asystent AI")} code="AI"/><Quick icon={Globe2} title="Witryny WWW" desc="Domeny i wdrożenia" onClick={()=>setActive("Strony WWW")} code="WEB"/><Quick icon={TerminalSquare} title="Terminal" desc="Konsola systemowa" onClick={()=>setActive("Terminal")} code="CLI"/><Quick icon={ShieldCheck} title="Bezpieczeństwo" desc="Dostęp i uprawnienia" onClick={()=>setActive("Użytkownicy")} code="SEC"/></div></section><section className="side-panel"><div className="eyebrow">INFORMACJE SYSTEMOWE</div><h2>Węzeł serwera</h2><div className="node-visual"><div className="node-bars">{Array.from({length:12},(_,i)=><i key={i}/>)}</div><div className="node-center"><Server size={23}/></div></div><div className="node-row"><span>NAZWA HOSTA</span><b>{metrics?.hostname||"—"}</b></div><div className="node-row"><span>TRANSFER WYCHODZĄCY</span><b>{metrics?metrics.network_sent_mb+" MB":"—"}</b></div><div className="node-row"><span>TRANSFER PRZYCHODZĄCY</span><b>{metrics?metrics.network_recv_mb+" MB":"—"}</b></div></section></div>
<section className="security-banner"><div className="security-symbol"><ShieldAlert size={20}/></div><div><b>STREFA KONTROLOWANA</b><p>Monitoring działa na podstawie danych systemowych. Terminal i operacje zmieniające konfigurację pozostają zablokowane do czasu wdrożenia bezpiecznego agenta.</p></div><span className="stage-pill">ETAP 03</span></section><footer><span>ENCIK VPS MANAGER <b>•</b> ZARZĄDZAJ SWOJĄ INFRASTRUKTURĄ</span><span>WERSJA 0.4.0 <b>•</b> {now.getFullYear()}</span></footer></>:<ModuleStatusView module={active}/>}</div></main></div>
}
function Metric({icon:Icon,label,value,unit,percent,detail,tone}){return <article className={"metric-card "+tone}><div className="metric-card-top"><div className="metric-icon"><Icon size={17}/></div><span>{label}</span><ArrowUpRight size={15}/></div><div className="metric-number">{value}<small>{unit}</small></div><div className="metric-bottom"><span>{detail}</span>{percent!==null&&<div className="metric-track"><i style={{width:Math.min(100,Math.max(0,percent))+"%"}}/></div>}</div><div className="metric-glow"/></article>}
function Quick({icon:Icon,title,desc,onClick,code}){return <button className="quick-card" onClick={onClick}><div className="quick-top"><div className="quick-icon"><Icon size={19}/></div><span>{code}</span></div><b>{title}</b><small>{desc}</small><ArrowUpRight className="quick-arrow" size={16}/></button>}


function AdminView({active,user}){
 const[users,setUsers]=useState([]),[events,setEvents]=useState([]),[loading,setLoading]=useState(true),[message,setMessage]=useState(""),[email,setEmail]=useState(""),[password,setPassword]=useState(""),[role,setRole]=useState("operator"),[saving,setSaving]=useState(false);
 const owner=user.role==="owner";
 const load=useCallback(async()=>{
  setLoading(true);setMessage("");
  try{
   const url=active==="Użytkownicy"?"/api/admin/users":"/api/admin/audit";
   const r=await fetch(url,{credentials:"include"});const d=await r.json();
   if(!r.ok)throw Error(d.detail||"Nie udało się pobrać danych");
   if(active==="Użytkownicy")setUsers(d.users||[]);else setEvents(d.events||[]);
  }catch(e){setMessage(e.message)}finally{setLoading(false)}
 },[active]);
 useEffect(()=>{load()},[load]);
 async function create(e){
  e.preventDefault();setSaving(true);setMessage("");
  try{
   const r=await fetch("/api/admin/users",{method:"POST",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,password,role})});
   const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się utworzyć konta");
   setEmail("");setPassword("");setMessage("Konto zostało utworzone.");await load();
  }catch(e){setMessage(e.message)}finally{setSaving(false)}
 }
 async function toggle(id){
  if(!window.confirm("Czy na pewno zmienić status tego konta?"))return;
  setMessage("");
  try{const r=await fetch("/api/admin/users/"+id+"/toggle",{method:"POST",credentials:"include"});const d=await r.json();if(!r.ok)throw Error(d.detail||"Operacja nie powiodła się");await load()}
  catch(e){setMessage(e.message)}
 }
 return <section className="admin-view">
  <div className="admin-heading"><div><div className="eyebrow">KONTROLA DOSTĘPU / AUDYT</div><h1>{active}</h1><p>{active==="Użytkownicy"?"Zarządzaj kontami i dostępem do panelu.":"Ostatnie zdarzenia zarejestrowane przez system."}</p></div><button className="refresh-btn" onClick={load}><RefreshCw size={14}/> ODŚWIEŻ</button></div>
  {message&&<div className="admin-message">{message}</div>}
  {active==="Użytkownicy"?<>
   {owner&&<form className="admin-create" onSubmit={create}><div><b>Dodaj konto</b><small>Hasło musi mieć co najmniej 14 znaków.</small></div><input type="email" required placeholder="Adres e-mail" value={email} onChange={e=>setEmail(e.target.value)}/><input type="password" required minLength={14} placeholder="Hasło tymczasowe" value={password} onChange={e=>setPassword(e.target.value)}/><select value={role} onChange={e=>setRole(e.target.value)}><option value="administrator">Administrator</option><option value="operator">Operator</option><option value="observer">Obserwator</option></select><button className="admin-primary" disabled={saving}>{saving?"TWORZENIE...":"DODAJ KONTO"}</button></form>}
   <div className="admin-table-wrap">{loading?<div className="admin-empty">Ładowanie kont...</div>:<table className="admin-table"><thead><tr><th>UŻYTKOWNIK</th><th>ROLA</th><th>STATUS</th><th>UTWORZONO</th><th>AKCJE</th></tr></thead><tbody>{users.map(u=><tr key={u.id}><td>{u.email}</td><td>{roleName(u.role)}</td><td><span className={u.active?"status-on":"status-off"}>{u.active?"Aktywne":"Zablokowane"}</span></td><td>{new Date(u.created_at).toLocaleDateString("pl-PL")}</td><td>{owner&&u.role!=="owner"?<button className="admin-action" onClick={()=>toggle(u.id)}>{u.active?"ZABLOKUJ":"ODBLOKUJ"}</button>:<span className="protected-label">CHRONIONE</span>}</td></tr>)}</tbody></table>}{!loading&&!users.length&&<div className="admin-empty">Brak kont do wyświetlenia.</div>}</div>
  </>:<div className="admin-table-wrap">{loading?<div className="admin-empty">Ładowanie historii...</div>:<table className="admin-table"><thead><tr><th>DATA</th><th>UŻYTKOWNIK</th><th>ZDARZENIE</th><th>SZCZEGÓŁY</th></tr></thead><tbody>{events.map(ev=><tr key={ev.id}><td>{new Date(ev.created_at).toLocaleString("pl-PL")}</td><td>{ev.email||"System"}</td><td>{ev.action}</td><td>{ev.detail||"—"}</td></tr>)}</tbody></table>}{!loading&&!events.length&&<div className="admin-empty">Brak zarejestrowanych zdarzeń.</div>}</div>}
  <div className="admin-note"><ShieldCheck size={17}/><span>Uprawnienia są weryfikowane przez backend. Konto właściciela jest chronione i nie może zostać zablokowane.</span></div>
 </section>
}


const permissionOptions = [
 ["dashboard.read","Pulpit"],["monitoring.read","Monitoring"],["sites.read","Podgląd stron"],["sites.manage","Zarządzanie stronami"],
 ["services.read","Podgląd usług"],["services.manage","Zarządzanie usługami"],["databases.read","Podgląd baz danych"],["databases.manage","Zarządzanie bazami danych"],
 ["domains.read","Podgląd domen"],["domains.manage","Zarządzanie domenami"],["files.read","Odczyt plików"],["files.write","Modyfikowanie plików"],
 ["backups.read","Podgląd kopii"],["backups.create","Tworzenie kopii"],["audit.read","Historia działań"],["users.read","Podgląd użytkowników"],["users.manage","Zarządzanie użytkownikami"]
];

const roleTemplates = [
 {name:"Webmaster",permissions:["dashboard.read","sites.read","sites.manage","domains.read"]},
 {name:"Serwisant_VPS",permissions:["dashboard.read","monitoring.read","services.read","services.manage"]},
 {name:"Grafik",permissions:["dashboard.read","files.read","files.write","sites.read"]},
 {name:"SEO_Manager",permissions:["dashboard.read","sites.read","domains.read"]}
];

function RoleView({user}){
 const [roles,setRoles]=useState([]),[users,setUsers]=useState([]),[name,setName]=useState(""),[editingRole,setEditingRole]=useState(""),[selected,setSelected]=useState(["dashboard.read"]),[userId,setUserId]=useState(""),[assignedRole,setAssignedRole]=useState(""),[message,setMessage]=useState(""),[busy,setBusy]=useState(false);
 const owner=user.role==="owner";
 const load=useCallback(async()=>{
  try{
   const [rr,ur]=await Promise.all([fetch("/api/admin/roles",{credentials:"include"}),fetch("/api/admin/users",{credentials:"include"})]);
   const rd=await rr.json(),ud=await ur.json();
   if(!rr.ok)throw Error(rd.detail||"Nie udało się pobrać ról");
   if(!ur.ok)throw Error(ud.detail||"Nie udało się pobrać użytkowników");
   setRoles(rd.roles||[]);setUsers((ud.users||[]).filter(x=>x.role!=="owner"));
   if(!assignedRole&&(rd.roles||[]).length)setAssignedRole(rd.roles[0].name);
   if(!userId&&(ud.users||[]).some(x=>x.role!=="owner"))setUserId(String(ud.users.find(x=>x.role!=="owner").id));
  }catch(e){setMessage(e.message)}
 },[assignedRole,userId]);
 useEffect(()=>{if(owner)load()},[owner,load]);
 async function create(e){
  e.preventDefault();setBusy(true);setMessage("");
  try{
   const url=editingRole?"/api/admin/roles/"+encodeURIComponent(editingRole):"/api/admin/roles";
   const method=editingRole?"PUT":"POST";
   const r=await fetch(url,{method,credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({name,permissions:selected})});
   const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się zapisać roli");
   setName("");setEditingRole("");setMessage(editingRole?"Zmiany roli zostały zapisane.":"Rola została utworzona.");await load()
  }catch(e){setMessage(e.message)}finally{setBusy(false)}
 }
 function edit(role){
  setName(role.name);setEditingRole(role.name);setSelected(role.permissions);window.scrollTo({top:0,behavior:"smooth"});
 }
 async function assign(e){
  e.preventDefault();setBusy(true);setMessage("");
  try{const r=await fetch("/api/admin/users/"+userId+"/role",{method:"PUT",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({role:assignedRole})});const d=await r.json();if(!r.ok)throw Error(d.detail||"Błąd przypisywania roli");setMessage("Rola została przypisana.");await load()}
  catch(e){setMessage(e.message)}finally{setBusy(false)}
 }
 async function remove(role){
  if(!window.confirm("Usunąć rolę "+role+"?"))return;
  try{const r=await fetch("/api/admin/roles/"+encodeURIComponent(role),{method:"DELETE",credentials:"include"});const d=await r.json();if(!r.ok)throw Error(d.detail||"Błąd usuwania roli");setMessage("Rola została usunięta.");await load()}
  catch(e){setMessage(e.message)}
 }
 if(!owner)return <section className="admin-view"><h1>Role i uprawnienia</h1><div className="admin-message">Tylko właściciel może zarządzać rolami.</div></section>;
 return <section className="admin-view">
  <div className="admin-heading"><div><div className="eyebrow">KONTROLA DOSTĘPU / RBAC</div><h1>Role i uprawnienia</h1><p>Twórz własne zestawy dostępu i przypisuj je do kont.</p></div><button className="refresh-btn" onClick={load}><RefreshCw size={14}/> ODŚWIEŻ</button></div>
  {message&&<div className="admin-message">{message}</div>}
  <div className="role-layout">
   <form className="role-panel" onSubmit={create}>
    <div className="role-panel-head"><div><b>Nowa rola</b><small>Wybierz dostęp do poszczególnych modułów.</small></div><span className="panel-count">RBAC / 01</span></div>
    <label className="role-label">NAZWA ROLI</label><input className="role-name-input" required minLength={3} maxLength={40} pattern="[a-zA-Z0-9_-]+" value={name} onChange={e=>setName(e.target.value)} placeholder="np. webmaster"/>
    <div className="role-template-head">GOTOWE ZESTAWY</div><div className="role-template-list">{roleTemplates.map(t=><button type="button" className="role-template" key={t.name} onClick={()=>{setName(t.name);setEditingRole("");setSelected(t.permissions)}}>{t.name.replace("_"," ")}</button>)}</div>
    <div className="role-permission-head"><span>UPRAWNIENIA</span><small>{selected.length} zaznaczonych</small></div>
    <div className="permission-list">{permissionOptions.map(([key,label])=><label className="permission-option" key={key}><input type="checkbox" checked={selected.includes(key)} onChange={e=>setSelected(old=>e.target.checked?[...old,key]:old.filter(x=>x!==key))}/><span>{label}</span><code>{key}</code></label>)}</div>
    <div className="role-form-actions"><button className="admin-primary" disabled={busy||!name.trim()||!selected.length}>{editingRole?"ZAPISZ ZMIANY":"UTWÓRZ ROLĘ"}</button>{editingRole&&<button type="button" className="admin-action" onClick={()=>{setName("");setEditingRole("");setSelected(["dashboard.read"])}}>ANULUJ</button>}</div>
   </form>
   <div className="role-side">
    <div className="role-panel"><div className="role-panel-head"><div><b>Własne role</b><small>Zapisane zestawy uprawnień.</small></div><span className="panel-count">{roles.length} RÓL</span></div>
     {roles.length===0?<div className="admin-empty">Brak własnych ról.</div>:<div className="role-list">{roles.map(r=><article className="role-item" key={r.name}><div><b>{r.name}</b><small>{r.permissions.length} uprawnień</small><div className="role-tags">{r.permissions.slice(0,4).map(p=><code key={p}>{p}</code>)}{r.permissions.length>4&&<code>+{r.permissions.length-4}</code>}</div></div><div className="role-actions"><button type="button" className="admin-action" onClick={()=>edit(r)}>EDYTUJ</button><button type="button" className="admin-action" onClick={()=>remove(r.name)}>USUŃ</button></div></article>)}</div>}
    </div>
    <form className="role-panel role-assign" onSubmit={assign}><div className="role-panel-head"><div><b>Przypisz rolę</b><small>Wybierz konto i zestaw uprawnień.</small></div><span className="panel-count">RBAC / 02</span></div>
     <label className="role-label">UŻYTKOWNIK</label><select value={userId} onChange={e=>setUserId(e.target.value)}><option value="">Wybierz konto</option>{users.map(u=><option key={u.id} value={u.id}>{u.email}</option>)}</select>
     <label className="role-label">ROLA</label><select value={assignedRole} onChange={e=>setAssignedRole(e.target.value)}><option value="">Wybierz rolę</option><option value="administrator">Administrator</option><option value="operator">Operator</option><option value="observer">Obserwator</option>{roles.map(r=><option key={r.name} value={r.name}>{r.name}</option>)}</select>
     <button className="admin-primary" disabled={busy||!userId||!assignedRole}>PRZYPISZ ROLĘ</button>
    </form>
   </div>
  </div>
  <div className="admin-note"><ShieldCheck size={17}/><span>Backend weryfikuje uprawnienia przy każdym chronionym żądaniu. Konto właściciela jest chronione.</span></div>
 </section>
}


function ServicesView(){
 const [services,setServices]=useState([]),[message,setMessage]=useState(""),[loading,setLoading]=useState(true),[available,setAvailable]=useState(true);
 const load=useCallback(async()=>{
  setLoading(true);setMessage("");
  try{
   const r=await fetch("/api/system/services",{credentials:"include"});const d=await r.json();
   if(!r.ok)throw Error(d.detail||"Nie udało się pobrać usług");
   setServices(d.services||[]);setAvailable(d.available!==false);if(d.message)setMessage(d.message);
  }catch(e){setMessage(e.message)}finally{setLoading(false)}
 },[]);
 useEffect(()=>{load()},[load]);
 return <section className="admin-view">
  <div className="admin-heading"><div><div className="eyebrow">SYSTEM / SYSTEMD</div><h1>Usługi systemowe</h1><p>Podgląd usług działających na serwerze. Operacje zmieniające stan są zablokowane.</p></div><button className="refresh-btn" onClick={load}><RefreshCw size={14}/> ODŚWIEŻ</button></div>
  {message&&<div className="admin-message">{message}</div>}
  {loading?<div className="admin-table-wrap"><div className="admin-empty">Odczyt usług systemowych...</div></div>:!available?<div className="admin-table-wrap"><div className="admin-empty">Brak obsługi systemd na tym serwerze.</div></div>:<div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>USŁUGA</th><th>ŁADOWANIE</th><th>AKTYWNOŚĆ</th><th>STAN</th><th>OPIS</th></tr></thead><tbody>{services.map(s=><tr key={s.name}><td><b>{s.name}</b></td><td>{s.load}</td><td><span className={s.active==="active"?"status-on":"status-off"}>{s.active}</span></td><td>{s.state}</td><td>{s.description}</td></tr>)}</tbody></table>{services.length===0&&<div className="admin-empty">Nie znaleziono usług systemowych.</div>}</div>}
  <div className="admin-note"><ShieldCheck size={17}/><span>Moduł wykonuje wyłącznie odczyt. Uruchamianie, zatrzymywanie i restart usług zostaną dodane po wdrożeniu agenta z kontrolą uprawnień i audytem.</span></div>
 </section>
}


function MonitoringView({metrics,load}){
 return <section className="admin-view">
  <div className="admin-heading"><div><div className="eyebrow">WYDOLNOŚĆ / NA ŻYWO</div><h1>Monitoring</h1><p>Parametry serwera aktualizowane automatycznie co 10 sekund.</p></div><button className="refresh-btn" onClick={load}><RefreshCw size={14}/> ODŚWIEŻ</button></div>
  <div className="metric-grid">
   <Metric icon={Cpu} label="OBCIĄŻENIE CPU" value={metrics?metrics.cpu_percent.toFixed(1):"—"} unit="%" percent={metrics?.cpu_percent||0} detail="UŻYCIE PROCESORA" tone="cyan"/>
   <Metric icon={Database} label="PAMIĘĆ RAM" value={metrics?metrics.memory_used_gb.toFixed(1):"—"} unit="GB" percent={metrics?.memory_percent||0} detail={metrics?metrics.memory_percent.toFixed(1)+"% Z "+metrics.memory_total_gb.toFixed(1)+" GB":"OCZEKIWANIE NA DANE"} tone="violet"/>
   <Metric icon={HardDrive} label="DYSK" value={metrics?metrics.disk_used_gb.toFixed(1):"—"} unit="GB" percent={metrics?.disk_percent||0} detail={metrics?metrics.disk_percent.toFixed(1)+"% Z "+metrics.disk_total_gb.toFixed(1)+" GB":"OCZEKIWANIE NA DANE"} tone="blue"/>
   <Metric icon={Gauge} label="CZAS PRACY" value={metrics?uptime(metrics.uptime_seconds):"—"} unit="" percent={null} detail="NIEPRZERWANA PRACA SERWERA" tone="green"/>
  </div>
  <div className="role-layout monitoring-details">
   <div className="role-panel"><div className="role-panel-head"><div><b>Transfer sieciowy</b><small>Łączne dane od uruchomienia systemu lub wyzerowania liczników.</small></div><Network size={18}/></div>
    <div className="node-row"><span>WYSŁANE</span><b>{metrics?metrics.network_sent_mb+" MB":"—"}</b></div>
    <div className="node-row"><span>ODEBRANE</span><b>{metrics?metrics.network_recv_mb+" MB":"—"}</b></div>
   </div>
   <div className="role-panel"><div className="role-panel-head"><div><b>Informacje o węźle</b><small>Podstawowe dane systemowe.</small></div><Server size={18}/></div>
    <div className="node-row"><span>NAZWA HOSTA</span><b>{metrics?.hostname||"—"}</b></div>
    <div className="node-row"><span>SYSTEM</span><b>{metrics?.platform||"—"}</b></div>
    <div className="node-row"><span>OSTATNI ODCZYT</span><b>{metrics?.timestamp?new Date(metrics.timestamp).toLocaleTimeString("pl-PL"):"—"}</b></div>
   </div>
  </div>
  <div className="admin-note"><Activity size={17}/><span>Odczyt monitoringu jest tylko do odczytu. Wartości pochodzą bezpośrednio z systemu operacyjnego.</span></div>
 </section>
}


function ModuleStatusView({module}){
 const descriptions={
  "Asystent AI":["Asystent AI","Integracja modelu i kontrolowanego agenta VPS jest w przygotowaniu. AI nie wykonuje samodzielnie poleceń na serwerze."],
  "Terminal":["Terminal systemowy","Terminal pozostaje zablokowany do czasu wdrożenia izolowanego agenta, listy dozwolonych poleceń i zatwierdzania ryzykownych operacji."],
  "Menedżer plików":["Menedżer plików","Przygotowywany jest bezpieczny dostęp do plików z ograniczeniem katalogów, prawami zapisu i rejestrem operacji."],
  "Strony WWW":["Zarządzanie stronami WWW","Moduł będzie obsługiwał witryny, wdrożenia, kopie plików i dostęp do konkretnych stron."],
  "Bazy danych":["Bazy danych","Trwa przygotowanie bezpiecznego podglądu baz, kopii zapasowych i operacji administracyjnych."],
  "Sieć i domeny":["Sieć i domeny","Moduł będzie zbierał domeny, rekordy DNS, certyfikaty TLS i stan połączeń."],
  "Ustawienia":["Ustawienia panelu","Ustawienia bezpieczeństwa, sesji, powiadomień i integracji są w przygotowaniu."]
 };
 const item=descriptions[module]||[module,"Ten moduł jest w przygotowaniu."];
 return <section className="admin-view module-status">
  <div className="eyebrow">ENCIK VPS MANAGER / MODUŁ</div><div className="module-status-art"><div className="module-status-ring"/><div className="module-status-icon"><ShieldAlert size={27}/></div></div>
  <span className="stage-pill">W PRZYGOTOWANIU</span><h1>{item[0]}</h1><p>{item[1]}</p>
  <div className="admin-note"><ShieldCheck size={17}/><span>Moduł zostanie aktywowany po wdrożeniu i przetestowaniu wymaganych zabezpieczeń.</span></div>
 </section>
}


function SitesView({user}){
 const owner=user.role==="owner";
 const [sites,setSites]=useState([]),[users,setUsers]=useState([]),[name,setName]=useState(""),[domain,setDomain]=useState(""),[rootPath,setRootPath]=useState(""),[userId,setUserId]=useState(""),[selected,setSelected]=useState([]),[accessLevel,setAccessLevel]=useState("read"),[message,setMessage]=useState(""),[busy,setBusy]=useState(false);
 const load=useCallback(async()=>{
  try{
   const r=await fetch("/api/sites",{credentials:"include"});const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się pobrać stron");setSites(d.sites||[]);
   if(owner){const u=await fetch("/api/admin/users",{credentials:"include"});const ud=await u.json();if(!u.ok)throw Error(ud.detail||"Nie udało się pobrać użytkowników");setUsers((ud.users||[]).filter(x=>x.role!=="owner"));if(!userId&&(ud.users||[]).some(x=>x.role!=="owner"))setUserId(String(ud.users.find(x=>x.role!=="owner").id))}
  }catch(e){setMessage(e.message)}
 },[owner,userId]);
 useEffect(()=>{load()},[load]);
 useEffect(()=>{
  if(!owner||!userId)return;
  fetch("/api/admin/users/"+userId+"/sites",{credentials:"include"}).then(r=>r.json()).then(d=>{setSelected((d.sites||[]).map(x=>x.id));if(d.sites?.length)setAccessLevel(d.sites[0].access_level)}).catch(e=>setMessage(e.message));
 },[owner,userId]);
 async function createSite(e){
  e.preventDefault();setBusy(true);setMessage("");
  try{const r=await fetch("/api/sites",{method:"POST",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({name,domain,root_path:rootPath})});const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się dodać strony");setName("");setDomain("");setRootPath("");setMessage("Strona została dodana do rejestru.");await load()}
  catch(e){setMessage(e.message)}finally{setBusy(false)}
 }
 async function saveAccess(e){
  e.preventDefault();setBusy(true);setMessage("");
  try{const r=await fetch("/api/admin/users/"+userId+"/sites",{method:"PUT",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({site_ids:selected,access_level:accessLevel})});const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się zapisać dostępu");setMessage("Dostęp do stron został zaktualizowany.")}
  catch(e){setMessage(e.message)}finally{setBusy(false)}
 }
 return <section className="admin-view">
  <div className="admin-heading"><div><div className="eyebrow">WITRYNY / DOMENY / DOSTĘP</div><h1>Strony WWW</h1><p>Rejestr witryn i kontrola dostępu do poszczególnych domen.</p></div><button className="refresh-btn" onClick={load}><RefreshCw size={14}/> ODŚWIEŻ</button></div>
  {message&&<div className="admin-message">{message}</div>}
  {owner&&<form className="site-create role-panel" onSubmit={createSite}><div className="role-panel-head"><div><b>Dodaj witrynę</b><small>Rejestr domen i katalogów. Operacje na plikach są osobnym modułem.</small></div><span className="panel-count">WITRYNA / 01</span></div>
   <div className="site-form-grid"><label><span>NAZWA</span><input required minLength={2} maxLength={80} value={name} onChange={e=>setName(e.target.value)} placeholder="np. Strona firmowa"/></label><label><span>DOMENA</span><input required value={domain} onChange={e=>setDomain(e.target.value)} placeholder="example.pl"/></label><label><span>KATALOG GŁÓWNY</span><input value={rootPath} onChange={e=>setRootPath(e.target.value)} placeholder="/var/www/example"/></label></div>
   <button className="admin-primary" disabled={busy||!name.trim()||!domain.trim()}>DODAJ DO REJESTRU</button>
  </form>}
  <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>NAZWA</th><th>DOMENA</th><th>KATALOG</th><th>STATUS</th></tr></thead><tbody>{sites.map(site=><tr key={site.id}><td><b>{site.name}</b></td><td>{site.domain}</td><td>{site.root_path||"—"}</td><td><span className="status-on">ZAREJESTROWANA</span></td></tr>)}</tbody></table>{sites.length===0&&<div className="admin-empty">Brak stron dostępnych dla tego konta.</div>}</div>
  {owner&&<form className="role-panel site-access" onSubmit={saveAccess}><div className="role-panel-head"><div><b>Ogranicz dostęp do domen</b><small>Użytkownik zobaczy wyłącznie zaznaczone strony.</small></div><span className="panel-count">DOSTĘP / 02</span></div>
   <label className="role-label">UŻYTKOWNIK</label><select value={userId} onChange={e=>setUserId(e.target.value)}><option value="">Wybierz konto</option>{users.map(u=><option key={u.id} value={u.id}>{u.email}</option>)}</select>
   <label className="role-label">POZIOM DOSTĘPU</label><select value={accessLevel} onChange={e=>setAccessLevel(e.target.value)}><option value="read">Odczyt</option><option value="manage">Zarządzanie</option></select>
   <div className="site-check-list">{sites.map(site=><label key={site.id}><input type="checkbox" checked={selected.includes(site.id)} onChange={e=>setSelected(old=>e.target.checked?[...old,site.id]:old.filter(id=>id!==site.id))}/><span>{site.name}</span><small>{site.domain}</small></label>)}</div>
   <button className="admin-primary" disabled={busy||!userId}>ZAPISZ DOSTĘP</button>
  </form>}
  <div className="admin-note"><ShieldCheck size={17}/><span>Dostęp do witryn jest filtrowany po stronie API. Użytkownik bez przypisanej domeny nie może odczytać jej danych przez bezpośrednie wywołanie endpointu.</span></div>
 </section>
}


function FileManagerView(){
 const [path,setPath]=useState(""),[data,setData]=useState(null),[message,setMessage]=useState(""),[loading,setLoading]=useState(true);
 const load=useCallback(async(nextPath)=>{
  setLoading(true);setMessage("");
  try{const r=await fetch("/api/files?path="+encodeURIComponent(nextPath),{credentials:"include"});const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się odczytać katalogu");setData(d);setPath(nextPath)}
  catch(e){setMessage(e.message)}finally{setLoading(false)}
 },[]);
 useEffect(()=>{load("")},[load]);
 const bytes=n=>n===null?"—":n<1024?n+" B":n<1048576?(n/1024).toFixed(1)+" KB":n<1073741824?(n/1048576).toFixed(1)+" MB":(n/1073741824).toFixed(2)+" GB";
 return <section className="admin-view">
  <div className="admin-heading"><div><div className="eyebrow">PLIKI / ODCZYT / OGRANICZONY KATALOG</div><h1>Menedżer plików</h1><p>Podgląd zawartości katalogu udostępnionego przez administratora.</p></div><button className="refresh-btn" onClick={()=>load(path)}><RefreshCw size={14}/> ODŚWIEŻ</button></div>
  <div className="file-toolbar"><div className="file-path"><HardDrive size={15}/><span>/ {path||"katalog główny"}</span></div><button className="admin-action" disabled={data?.parent===null||data?.parent===undefined} onClick={()=>load(data.parent)}><ArrowUp size={13}/> KATALOG WYŻEJ</button></div>
  {message&&<div className="admin-message">{message}</div>}
  <div className="admin-table-wrap">{loading?<div className="admin-empty">Odczyt katalogu...</div>:<table className="admin-table"><thead><tr><th>NAZWA</th><th>TYP</th><th>ROZMIAR</th><th>OSTATNIA ZMIANA</th></tr></thead><tbody>{(data?.entries||[]).map(entry=><tr key={entry.path}><td><button className="file-entry" disabled={!entry.is_dir} onClick={()=>load(entry.path)}>{entry.is_dir?<Folder size={15}/>:<FileText size={15}/>}<span>{entry.name}</span>{entry.is_dir&&<ChevronRight size={13}/>}</button></td><td>{entry.is_dir?"Katalog":"Plik"}</td><td>{bytes(entry.size)}</td><td>{new Date(entry.modified_at).toLocaleString("pl-PL")}</td></tr>)}</tbody></table>}{!loading&&data?.count===0&&<div className="admin-empty">Ten katalog jest pusty.</div>}</div>
  <div className="admin-note"><ShieldCheck size={17}/><span>Tryb tylko do odczytu. Dostęp jest ograniczony do katalogu skonfigurowanego przez administratora. Ukryte pliki i dowiązania poza katalogiem głównym są pomijane.</span></div>
 </section>
}


function BackupsView(){
 const [backups,setBackups]=useState([]),[canCreate,setCanCreate]=useState(false),[message,setMessage]=useState(""),[loading,setLoading]=useState(true),[busy,setBusy]=useState(false);
 const load=useCallback(async()=>{
  setLoading(true);setMessage("");
  try{
   const [br,pr]=await Promise.all([fetch("/api/system/backups",{credentials:"include"}),fetch("/api/auth/permissions",{credentials:"include"})]);
   const bd=await br.json(),pd=await pr.json();
   if(!br.ok)throw Error(bd.detail||"Nie udało się pobrać kopii");
   if(!pr.ok)throw Error(pd.detail||"Nie udało się pobrać uprawnień");
   setBackups(bd.backups||[]);setCanCreate(pd.permissions?.includes("*")||pd.permissions?.includes("backups.create"));
  }catch(e){setMessage(e.message)}finally{setLoading(false)}
 },[]);
 useEffect(()=>{load()},[load]);
 async function create(){
  setBusy(true);setMessage("");
  try{const r=await fetch("/api/system/backups",{method:"POST",credentials:"include"});const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się utworzyć kopii");setMessage("Kopia zapasowa została utworzona.");await load()}
  catch(e){setMessage(e.message)}finally{setBusy(false)}
 }
 const size=n=>n<1048576?(n/1024).toFixed(1)+" KB":n<1073741824?(n/1048576).toFixed(1)+" MB":(n/1073741824).toFixed(2)+" GB";
 return <section className="admin-view">
  <div className="admin-heading"><div><div className="eyebrow">OCHRONA DANYCH / KOPIE</div><h1>Kopie zapasowe</h1><p>Twórz i kontroluj kopie bazy danych panelu.</p></div><div className="backup-actions"><button className="refresh-btn" onClick={load}><RefreshCw size={14}/> ODŚWIEŻ</button>{canCreate&&<button className="admin-primary" disabled={busy} onClick={create}>{busy?"TWORZENIE...":"UTWÓRZ KOPIĘ"}</button>}</div></div>
  {message&&<div className="admin-message">{message}</div>}
  <div className="admin-table-wrap">{loading?<div className="admin-empty">Odczyt kopii zapasowych...</div>:<table className="admin-table"><thead><tr><th>PLIK KOPII</th><th>ROZMIAR</th><th>UTWORZONO</th><th>STATUS</th></tr></thead><tbody>{backups.map(b=><tr key={b.name}><td><b>{b.name}</b></td><td>{size(b.size)}</td><td>{new Date(b.created_at).toLocaleString("pl-PL")}</td><td><span className="status-on">GOTOWA</span></td></tr>)}</tbody></table>}{!loading&&backups.length===0&&<div className="admin-empty">Brak utworzonych kopii zapasowych.</div>}</div>
  <div className="admin-note"><ShieldCheck size={17}/><span>Kopie są zapisywane poza katalogiem publicznym, z uprawnieniami systemowymi 0600. Przywracanie kopii wymaga osobnej, potwierdzanej procedury i nie jest jeszcze dostępne.</span></div>
 </section>
}


function DomainsView(){
 const [domains,setDomains]=useState([]),[message,setMessage]=useState(""),[loading,setLoading]=useState(true);
 const load=useCallback(async()=>{
  setLoading(true);setMessage("");
  try{const r=await fetch("/api/domains",{credentials:"include"});const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się pobrać domen");setDomains(d.domains||[])}
  catch(e){setMessage(e.message)}finally{setLoading(false)}
 },[]);
 useEffect(()=>{load()},[load]);
 return <section className="admin-view">
  <div className="admin-heading"><div><div className="eyebrow">DNS / DOMENY / DOSTĘP</div><h1>Sieć i domeny</h1><p>Rejestr domen widocznych dla bieżącego konta.</p></div><button className="refresh-btn" onClick={load}><RefreshCw size={14}/> ODŚWIEŻ</button></div>
  {message&&<div className="admin-message">{message}</div>}
  <div className="admin-table-wrap">{loading?<div className="admin-empty">Odczyt domen...</div>:<table className="admin-table"><thead><tr><th>DOMENA</th><th>WITRYNA</th><th>STATUS REJESTRU</th><th>DNS / TLS</th></tr></thead><tbody>{domains.map(d=><tr key={d.id}><td><b>{d.domain}</b></td><td>{d.name}</td><td><span className="status-on">ZAREJESTROWANA</span></td><td><span className="protected-label">BRAK ODCZYTU</span></td></tr>)}</tbody></table>}{!loading&&domains.length===0&&<div className="admin-empty">Brak domen przypisanych do tego konta.</div>}</div>
  <div className="admin-note"><ShieldCheck size={17}/><span>Lista respektuje przypisane domeny. Odczyt rekordów DNS, terminów certyfikatów TLS i automatyczna kontrola dostępności będą kolejnym etapem integracji.</span></div>
 </section>
}


function DatabaseView(){
 const [data,setData]=useState(null),[message,setMessage]=useState(""),[loading,setLoading]=useState(true);
 const load=useCallback(async()=>{setLoading(true);setMessage("");try{const r=await fetch("/api/system/database",{credentials:"include"});const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się odczytać bazy");setData(d)}catch(e){setMessage(e.message)}finally{setLoading(false)}},[]);
 useEffect(()=>{load()},[load]);
 const bytes=n=>n<1024?n+" B":n<1048576?(n/1024).toFixed(1)+" KB":(n/1048576).toFixed(2)+" MB";
 return <section className="admin-view">
  <div className="admin-heading"><div><div className="eyebrow">DANE / SQLITE / ODCZYT</div><h1>Bazy danych</h1><p>Stan i metadane wewnętrznej bazy danych panelu.</p></div><button className="refresh-btn" onClick={load}><RefreshCw size={14}/> ODŚWIEŻ</button></div>
  {message&&<div className="admin-message">{message}</div>}
  {loading?<div className="admin-empty">Odczyt metadanych...</div>:data&&<><div className="database-summary"><article><small>SILNIK</small><b>{data.engine}</b></article><article><small>BAZA</small><b>{data.database}</b></article><article><small>ROZMIAR PLIKU</small><b>{bytes(data.size_bytes)}</b></article><article><small>LICZBA TABEL</small><b>{data.table_count}</b></article></div><div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>TABELA</th><th>LICZBA REKORDÓW</th></tr></thead><tbody>{data.tables.map(t=><tr key={t.name}><td><b>{t.name}</b></td><td>{t.rows.toLocaleString("pl-PL")}</td></tr>)}</tbody></table></div></>}
  <div className="admin-note"><ShieldCheck size={17}/><span>Ten widok pokazuje wyłącznie metadane bazy panelu. Dane połączeń do zewnętrznych baz oraz operacje modyfikujące zostaną dodane w osobnym etapie.</span></div>
 </section>
}


function SettingsView(){
 const [current,setCurrent]=useState(""),[next,setNext]=useState(""),[confirm,setConfirm]=useState(""),[message,setMessage]=useState(""),[busy,setBusy]=useState(false);
 async function submit(e){
  e.preventDefault();setMessage("");
  if(next!==confirm){setMessage("Nowe hasła nie są identyczne.");return}
  if(next.length<14){setMessage("Nowe hasło musi mieć co najmniej 14 znaków.");return}
  setBusy(true);
  try{const r=await fetch("/api/auth/change-password",{method:"POST",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({current_password:current,new_password:next})});const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się zmienić hasła");setCurrent("");setNext("");setConfirm("");setMessage("Hasło zostało zmienione. Pozostałe sesje zostały unieważnione.")}
  catch(e){setMessage(e.message)}finally{setBusy(false)}
 }
 return <section className="admin-view">
  <div className="admin-heading"><div><div className="eyebrow">KONTO / BEZPIECZEŃSTWO</div><h1>Ustawienia</h1><p>Zarządzaj bezpieczeństwem swojego konta.</p></div></div>
  {message&&<div className="admin-message">{message}</div>}
  <form className="role-panel settings-password" onSubmit={submit}>
   <div className="role-panel-head"><div><b>Zmiana hasła</b><small>Użyj długiego, unikalnego hasła, którego nie używasz w innych serwisach.</small></div><span className="panel-count">KONTO / 01</span></div>
   <label className="role-label">OBECNE HASŁO</label><input type="password" autoComplete="current-password" required minLength={1} value={current} onChange={e=>setCurrent(e.target.value)} placeholder="Wpisz obecne hasło"/>
   <label className="role-label">NOWE HASŁO</label><input type="password" autoComplete="new-password" required minLength={14} value={next} onChange={e=>setNext(e.target.value)} placeholder="Minimum 14 znaków"/>
   <label className="role-label">POWTÓRZ NOWE HASŁO</label><input type="password" autoComplete="new-password" required minLength={14} value={confirm} onChange={e=>setConfirm(e.target.value)} placeholder="Wpisz nowe hasło ponownie"/>
   <button className="admin-primary" disabled={busy||!current||!next||!confirm}>{busy?"ZAPISYWANIE...":"ZMIENIAM HASŁO"}</button>
  </form>
  <div className="admin-note"><ShieldCheck size={17}/><span>Po zmianie hasła bieżąca sesja pozostaje aktywna, a pozostałe sesje tego konta są unieważniane.</span></div>
 </section>
}
