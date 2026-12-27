import {useState} from "react";
import {isUuid} from "../../utils/formatters.js";
import Notice from "./Notice.jsx";
export default function OrderLookup({onSubmit,initial="",label="Find order",busy=false}){const [id,setId]=useState(initial),[error,setError]=useState("");return <form className="form-stack" onSubmit={e=>{e.preventDefault();if(!isUuid(id.trim())){setError("Enter a valid order UUID.");return;}setError("");onSubmit(id.trim());}}><label>Order UUID<input required value={id} onChange={e=>setId(e.target.value)} placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"/></label><Notice kind="error">{error}</Notice><button className="button" disabled={busy}>{busy?"Loading...":label}</button></form>;}
