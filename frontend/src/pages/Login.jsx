import {useState} from "react";
import {useNavigate} from "react-router-dom";
import useAuth from "../hooks/useAuth.js";
import {createActors,register,login,getProfile} from "../services/authService.js";
import Notice from "../components/common/Notice.jsx";
export default function Login(){
 const {actor,actors,connect,logout,saveActors,clearActors}=useAuth(),navigate=useNavigate();
 const [mode,setMode]=useState("login"),[form,setForm]=useState({name:"",email:"",password:"",role:"customer"}),[busy,setBusy]=useState(false),[error,setError]=useState("");
 const [token,setToken]=useState(""),[lat,setLat]=useState("19.076"),[lng,setLng]=useState("72.8777");
 const change=(k,v)=>setForm(p=>({...p,[k]:v}));
 function switchMode(value){setMode(value);setError("");setForm(p=>({...p,password:""}));}
 async function submit(e){e.preventDefault();setBusy(true);setError("");try{
    const result=mode==="login"?await login({email:form.email,password:form.password}):await register(form);
    connect(result.token,result.user);setForm(p=>({...p,password:""}));navigate("/");
 }catch(e){setError(e.message);}finally{setBusy(false);}}
 async function select(value){setBusy(true);setError("");try{const clean=value.trim().replace(/^Bearer\s+/i,"");const profile=await getProfile(clean);connect(clean,profile);navigate("/");}catch(e){setError(e.message);}finally{setBusy(false);}}
 async function generate(e){e.preventDefault();setError("");setBusy(true);try{saveActors(await createActors({customers:1,restaurants:1,riders:1,rider_capacity:2,near:{lat:Number(lat),lng:Number(lng)}}));}catch(e){setError(e.message);}finally{setBusy(false);}}
 return <section className="panel auth-card"><h1>{mode==="login"?"Sign in":"Create your account"}</h1><p className="muted">Sign in to open your customer, restaurant, rider or administrator workspace.</p>
 {actor&&<Notice>Signed in as {actor.name||actor.role}. <button className="text-button" onClick={logout}>Sign out</button></Notice>}
 <div className="auth-tabs"><button type="button" className={mode==="login"?"selected":""} onClick={()=>switchMode("login")}>Sign in</button><button type="button" className={mode==="register"?"selected":""} onClick={()=>switchMode("register")}>Register</button></div>
 <form className="form-stack" onSubmit={submit}>
 {mode==="register"&&<><label>Name<input required minLength={2} maxLength={80} autoComplete="name" value={form.name} onChange={e=>change("name",e.target.value)}/></label><label>Account type<select value={form.role} onChange={e=>change("role",e.target.value)}><option value="customer">Customer</option><option value="restaurant">Restaurant</option><option value="rider">Delivery rider</option></select></label></>}
 <label>Email<input required type="email" autoComplete="email" value={form.email} onChange={e=>change("email",e.target.value)}/></label>
 <label>Password<input required type="password" autoComplete={mode==="login"?"current-password":"new-password"} minLength={mode==="register"?10:1} maxLength={128} value={form.password} onChange={e=>change("password",e.target.value)}/></label>
 {mode==="register"&&<p className="small muted">At least 10 characters. Use a unique password for your local account.</p>}
 <button className="button" disabled={busy}>{busy?"Please wait...":mode==="login"?"Sign in":"Create account"}</button></form>
 <Notice kind="error">{error}</Notice><p className="small muted">Administrator accounts are created by the local project operator, not by public registration.</p>
 <details className="developer-panel"><summary>Developer access and local test actors</summary><div className="form-stack"><form className="form-stack" onSubmit={e=>{e.preventDefault();select(token);}}><label>Existing bearer token<textarea required rows="2" value={token} onChange={e=>setToken(e.target.value)}/></label><button className="button secondary" disabled={busy}>Connect token</button></form><p className="muted small">Evaluation actors are optional, for local testing only.</p><form className="form-stack" onSubmit={generate}><div className="two-grid"><label>Latitude<input required type="number" step="any" min="-85" max="85" value={lat} onChange={e=>setLat(e.target.value)}/></label><label>Longitude<input required type="number" step="any" min="-180" max="180" value={lng} onChange={e=>setLng(e.target.value)}/></label></div><button className="button secondary" disabled={busy}>Create test actors</button></form>{actors.map(a=><button key={a.id} className="button secondary" disabled={busy} onClick={()=>select(a.token)}>Connect {a.role} ({a.id.slice(0,8)})</button>)}{actors.length>0&&<button className="text-button" onClick={clearActors}>Clear saved test tokens</button>}</div></details>
 </section>;
}
