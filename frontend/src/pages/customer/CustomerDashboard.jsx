import {useState} from "react";
import {Link} from "react-router-dom";
import {Search,ShoppingBag,ArrowRight,Utensils,Store} from "lucide-react";
import useAuth from "../../hooks/useAuth.js";
import usePolling from "../../hooks/usePolling.js";
import {catalog} from "../../services/catalogService.js";
import {catalogCategories} from "../../services/opsService.js";
import {useCart} from "../../context/CartContext.jsx";
import FoodImage from "../../components/catalog/FoodImage.jsx";
import QuantityControl from "../../components/catalog/QuantityControl.jsx";
import Notice from "../../components/common/Notice.jsx";
import {money} from "../../utils/formatters.js";
export default function CustomerDashboard(){
 const {actor}=useAuth(),cart=useCart(),[draft,setDraft]=useState(""),[search,setSearch]=useState(""),[category,setCategory]=useState(""),[offset,setOffset]=useState(0);
 const {data,error,loading,refresh}=usePolling(s=>catalog(actor.token,search,category,offset,s),JSON.stringify([actor.id,search,category,offset]),15000);
 const cat=usePolling(s=>catalogCategories(actor.token,s),actor.id,15000);
 function submit(e){e.preventDefault();setOffset(0);setSearch(draft.trim());refresh();}
 return <div className="role-page food-home">
 <section className="food-hero"><div><h1>What's on the menu, {actor.name||"there"}?</h1><p>Discover dishes from local restaurants and order your favourite food.</p><form className="food-search" onSubmit={submit}><Search size={21}/><input aria-label="Search dishes or restaurants" placeholder="Search pizza, biryani, restaurants…" maxLength={150} value={draft} onChange={e=>setDraft(e.target.value)}/><button className="button">Search</button></form></div><div className="food-hero-art"><Utensils size={78} strokeWidth={1.25}/></div></section>
 <section className="food-list"><div className="section-header"><h2>Explore the menu</h2><button className="text-button" onClick={refresh}>Refresh menu</button></div><div className="category-list">{["",...(cat.data?.categories||[])].map(c=><button key={c||"all"} className={"category-chip "+(category===c?"selected":"")} onClick={()=>{setCategory(c);setOffset(0);}}>{c||"All dishes"}</button>)}</div><Notice kind="error">{error}</Notice>
 {loading?<div className="empty">Loading menu…</div>:data?.items?.length?<div className="food-grid">{data.items.map(item=><article className="food-card" key={item.id}><FoodImage key={item.image_url||item.id} item={item}/><div className="food-card-body"><span className="food-category">{item.category}</span><h2>{item.name}</h2><span className="food-restaurant"><Store size={15}/>{item.restaurant_name}</span><p className="small muted">{item.description||"Available to order"}</p><div className="food-card-bottom"><strong>{money(item.price)}</strong><QuantityControl quantity={cart.lines.find(l=>l.item.id===item.id)?.quantity||0} onAdd={()=>cart.add(item)} onMinus={()=>cart.minus(item.id)}/></div></div></article>)}</div>:<div className="empty"><Utensils size={36}/>{error?"Cannot load the catalog.": "No matching dishes. Restaurants can publish items from their Menu page."}{(search||category)&&<button className="button secondary" onClick={()=>{setDraft("");setSearch("");setCategory("");setOffset(0);}}>Show all dishes</button>}</div>}
 <div className="section-header"><button className="button secondary" disabled={!offset||loading} onClick={()=>setOffset(v=>Math.max(0,v-48))}>Previous</button><span className="small muted">Page {Math.floor(offset/48)+1}</span><button className="button secondary" disabled={loading||!data||data.items.length<48} onClick={()=>setOffset(v=>v+48)}>Next</button></div></section>
 {cart.count>0&&<div className="cart-dock"><div><ShoppingBag size={21}/><strong>{cart.count} items · {money(cart.cents/100)}</strong></div><Link className="button" to="/customer/cart">View cart <ArrowRight size={17}/></Link></div>}
 </div>;
}
