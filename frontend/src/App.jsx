import {useCallback,useEffect,useState} from "react";
import {Activity,Bot,ChevronRight,CircleHelp,Cpu,Database,Globe2,HardDrive,LayoutDashboard,LockKeyhole,Network,Server,Settings,ShieldCheck,TerminalSquare,LogOut,LoaderCircle,ArrowUpRight,Zap,RefreshCw,Users,Clock3,Gauge,Radio,Sparkles,Menu,X,ShieldAlert,ClipboardCheck} from "lucide-react";
const groups=[{name:"PRZEGLĄD",items:[["Pulpit",LayoutDashboard],["Monitoring",Activity]]},{name:"ZARZĄDZANIE",items:[["Asystent AI",Bot],["Terminal",TerminalSquare],["Menedżer plików",HardDrive],["Strony WWW",Globe2],["Usługi",Server],["Bazy danych",Database],["Sieć i domeny",Network]]},{name:"SYSTEM",items:[["Użytkownicy",Users],["Role i uprawnienia",ShieldCheck],["Zatwierdzenia",ClipboardCheck],["Historia działań",Clock3],["Ustawienia",Settings]]}];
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
<div className="page-content">{active==="Zatwierdzenia"?<ApprovalsView user={user}/>:active==="Role i uprawnienia"?<RoleView user={user}/>:active==="Usługi"?<ServicesView/>:active==="Monitoring"?<MonitoringView metrics={metrics} load={load}/>:active==="Użytkownicy"||active==="Historia działań"?<AdminView active={active} user={user}/>:active==="Pulpit"?<><section className="hero"><div className="hero-copy"><div className="eyebrow"><span className="eyebrow-line"/> PRZEGLĄD SYSTEMU <span className="eyebrow-index">01 — 04</span></div><h1>Twoje centrum.<br/><em>Twoje zasady.</em></h1><p>Infrastruktura pod pełną kontrolą. Monitoruj, zarządzaj i działaj bez ograniczeń.</p><div className="hero-meta"><span><span className="live-dot"/> {api}</span><span>•</span><span>{metrics?.platform||"LINUX"} / NODE</span></div></div><div className="hero-art"><div className="hero-ring ring-a"/><div className="hero-ring ring-b"/><div className="hero-ring ring-c"/><div className="hero-core"><div className="core-logo">E<span>.</span></div><small>RDZEŃ ENCIK</small></div><div className="float-chip chip-a"><Radio size={13}/> SYSTEM NA ŻYWO</div><div className="float-chip chip-b"><ShieldCheck size={13}/> BEZPIECZNY WĘZEŁ</div><div className="art-cross cross-a">+</div><div className="art-cross cross-b">+</div></div><div className="hero-index">EC<span> / </span>001</div></section>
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
   <div className="admin-table-wrap">{loading?<div className="admin-empty">Ładowanie kont...</div>:<table className="admin-table"><thead><tr><th>UŻYTKOWNIK</th><th>ROLA</th><th>STATUS</th><th>UTWORZONO</th><th>AKCJE</th></tr></thead><tbody>{users.map(u=><tr key={u.id}><td>{u.email}</td><td>{roleName(u.role)}{u.role_expires_at&&<small style={{display:"block",color:"#8290a9"}}>Do: {new Date(u.role_expires_at).toLocaleString("pl-PL")}</small>}</td><td><span className={u.active?"status-on":"status-off"}>{u.active?"Aktywne":"Zablokowane"}</span></td><td>{new Date(u.created_at).toLocaleDateString("pl-PL")}</td><td>{owner&&u.role!=="owner"?<button className="admin-action" onClick={()=>toggle(u.id)}>{u.active?"ZABLOKUJ":"ODBLOKUJ"}</button>:<span className="protected-label">CHRONIONE</span>}</td></tr>)}</tbody></table>}{!loading&&!users.length&&<div className="admin-empty">Brak kont do wyświetlenia.</div>}</div>
  </>:<div className="admin-table-wrap">{loading?<div className="admin-empty">Ładowanie historii...</div>:<table className="admin-table"><thead><tr><th>DATA</th><th>UŻYTKOWNIK</th><th>ZDARZENIE</th><th>SZCZEGÓŁY</th></tr></thead><tbody>{events.map(ev=><tr key={ev.id}><td>{new Date(ev.created_at).toLocaleString("pl-PL")}</td><td>{ev.email||"System"}</td><td>{ev.action}</td><td>{ev.detail||"—"}</td></tr>)}</tbody></table>}{!loading&&!events.length&&<div className="admin-empty">Brak zarejestrowanych zdarzeń.</div>}</div>}
  <div className="admin-note"><ShieldCheck size={17}/><span>Uprawnienia są weryfikowane przez backend. Konto właściciela jest chronione i nie może zostać zablokowane.</span></div>
 </section>
}


const permissionOptions = [
 ["dashboard.read","Pulpit"],["monitoring.read","Monitoring"],["sites.read","Podgląd stron"],["sites.manage","Zarządzanie stronami"],
 ["services.read","Podgląd usług"],["services.manage","Zarządzanie usługami"],["databases.read","Podgląd baz danych"],["databases.manage","Zarządzanie bazami danych"],
 ["domains.read","Podgląd domen"],["domains.manage","Zarządzanie domenami"],["files.read","Odczyt plików"],["files.write","Modyfikowanie plików"],
 ["backups.read","Podgląd kopii"],["backups.create","Tworzenie kopii"],["approvals.read","Podgląd wniosków"],["approvals.request","Wysyłanie wniosków"],["approvals.manage","Rozpatrywanie wniosków"],["audit.read","Historia działań"],["users.read","Podgląd użytkowników"],["users.manage","Zarządzanie użytkownikami"]
];

const roleTemplates = [
 {name:"Webmaster",permissions:["dashboard.read","sites.read","sites.manage","domains.read"]},
 {name:"Serwisant_VPS",permissions:["dashboard.read","monitoring.read","services.read","services.manage"]},
 {name:"Grafik",permissions:["dashboard.read","files.read","files.write","sites.read"]},
 {name:"SEO_Manager",permissions:["dashboard.read","sites.read","domains.read"]}
];

function RoleView({user}){
 const [roles,setRoles]=useState([]),[users,setUsers]=useState([]),[name,setName]=useState(""),[editingRole,setEditingRole]=useState(""),[selected,setSelected]=useState(["dashboard.read"]),[userId,setUserId]=useState(""),[assignedRole,setAssignedRole]=useState(""),[expiresAt,setExpiresAt]=useState(""),[message,setMessage]=useState(""),[busy,setBusy]=useState(false);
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
  try{const r=await fetch("/api/admin/users/"+userId+"/role",{method:"PUT",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({role:assignedRole,expires_at:expiresAt?new Date(expiresAt).toISOString():null})});const d=await r.json();if(!r.ok)throw Error(d.detail||"Błąd przypisywania roli");setMessage("Rola została przypisana.");await load()}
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
     <label className="role-label">WAŻNOŚĆ ROLI WŁASNEJ (OPCJONALNIE)</label><input className="role-name-input" type="datetime-local" value={expiresAt} onChange={e=>setExpiresAt(e.target.value)}/>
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


function ApprovalsView({user}){
 const [requests,setRequests]=useState([]),[title,setTitle]=useState(""),[operation,setOperation]=useState("service.restart"),[target,setTarget]=useState(""),[details,setDetails]=useState(""),[message,setMessage]=useState(""),[busy,setBusy]=useState(false),[loading,setLoading]=useState(true),[canDecide,setCanDecide]=useState(user.role==="owner");
 const owner=user.role==="owner";
 useEffect(()=>{fetch("/api/auth/permissions",{credentials:"include"}).then(r=>r.ok?r.json():null).then(d=>setCanDecide(!!d&&(d.permissions.includes("*")||d.permissions.includes("approvals.manage")))).catch(()=>setCanDecide(owner))},[owner]);
 const load=useCallback(async()=>{
  setLoading(true);
  try{const r=await fetch("/api/approvals",{credentials:"include"});const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się pobrać wniosków");setRequests(d.requests||[]);setMessage("")}
  catch(e){setMessage(e.message)}finally{setLoading(false)}
 },[]);
 useEffect(()=>{load()},[load]);
 async function create(e){
  e.preventDefault();setBusy(true);setMessage("");
  try{const r=await fetch("/api/approvals",{method:"POST",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({title,operation,target,details})});const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się wysłać wniosku");setTitle("");setTarget("");setDetails("");setMessage("Wniosek został zapisany i oczekuje na decyzję.");await load()}
  catch(e){setMessage(e.message)}finally{setBusy(false)}
 }
 async function decide(id,decision){
  const note=window.prompt(decision==="approved"?"Uzasadnienie zatwierdzenia (opcjonalnie):":"Powód odrzucenia:");
  if(note===null)return;
  setBusy(true);setMessage("");
  try{const r=await fetch("/api/approvals/"+id+"/decision",{method:"POST",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({decision,note})});const d=await r.json();if(!r.ok)throw Error(d.detail||"Nie udało się rozpatrzyć wniosku");setMessage(decision==="approved"?"Wniosek zatwierdzono.":"Wniosek odrzucono.");await load()}
  catch(e){setMessage(e.message)}finally{setBusy(false)}
 }
 return <section className="admin-view">
  <div className="admin-heading"><div><div className="eyebrow">BEZPIECZEŃSTWO / KONTROLA OPERACJI</div><h1>Zatwierdzenia</h1><p>Wnioski o wykonanie operacji wymagających dodatkowej zgody.</p></div><button className="refresh-btn" onClick={load}><RefreshCw size={14}/> ODŚWIEŻ</button></div>
  {message&&<div className="admin-message">{message}</div>}
  <form className="role-panel" onSubmit={create} style={{marginBottom:16}}>
   <div className="role-panel-head"><div><b>Nowy wniosek</b><small>Wniosek nie uruchamia operacji. Zapisuje ją do oceny właściciela.</small></div><span className="panel-count">NOWY</span></div>
   <label className="role-label">OPIS OPERACJI</label><input className="role-name-input" required minLength={4} maxLength={120} value={title} onChange={e=>setTitle(e.target.value)} placeholder="np. Restart serwera WWW"/>
   <label className="role-label">TYP OPERACJI</label><select className="role-name-input" value={operation} onChange={e=>setOperation(e.target.value)}><option value="service.restart">Restart usługi</option><option value="service.stop">Zatrzymanie usługi</option><option value="file.write">Zmiana pliku</option><option value="backup.restore">Przywrócenie kopii</option><option value="domain.change">Zmiana konfiguracji domeny</option><option value="terminal.command">Polecenie terminala</option></select>
   <label className="role-label">CEL OPERACJI</label><input className="role-name-input" maxLength={253} value={target} onChange={e=>setTarget(e.target.value)} placeholder="np. nginx.service"/>
   <label className="role-label">UZASADNIENIE</label><textarea className="role-name-input" rows="3" maxLength={2000} value={details} onChange={e=>setDetails(e.target.value)} placeholder="Opisz zakres i powód operacji."/>
   <button className="admin-primary" disabled={busy||!title.trim()}>WYŚLIJ DO ZATWIERDZENIA</button>
  </form>
  <div className="admin-table-wrap">{loading?<div className="admin-empty">Ładowanie wniosków...</div>:<table className="admin-table"><thead><tr><th>DATA</th><th>ZGŁASZAJĄCY</th><th>OPERACJA</th><th>CEL</th><th>STATUS</th><th>DECYZJA</th></tr></thead><tbody>{requests.map(item=><tr key={item.id}><td>{new Date(item.created_at).toLocaleString("pl-PL")}</td><td>{item.requester_email}</td><td><b>{item.title}</b><small style={{display:"block",color:"#8290a9"}}>{item.operation}</small></td><td>{item.target||"—"}</td><td><span className={item.status==="pending"?"status-off":"status-on"}>{item.status==="pending"?"Oczekuje":item.status==="approved"?"Zatwierdzono":"Odrzucono"}</span></td><td>{canDecide&&item.status==="pending"?<div className="role-actions"><button className="admin-action" disabled={busy} onClick={()=>decide(item.id,"approved")}>ZATWIERDŹ</button><button className="admin-action" disabled={busy} onClick={()=>decide(item.id,"rejected")}>ODRZUĆ</button></div>:item.decision_note||"—"}</td></tr>)}</tbody></table>}{!loading&&!requests.length&&<div className="admin-empty">Brak wniosków do wyświetlenia.</div>}</div>
  <div className="admin-note"><ShieldCheck size={17}/><span>Decyzja jest rejestrowana w dzienniku audytowym. Samo zatwierdzenie nie wykonuje jeszcze operacji na serwerze.</span></div>
 </section>
}
