import {useState,useRef} from "react";
import {Link,useNavigate} from "react-router-dom";
import {MapPin,ShoppingBag,ArrowLeft} from "lucide-react";
import useAuth from "../../hooks/useAuth.js";
import useOrders from "../../hooks/useOrders.js";
import {useCart} from "../../context/CartContext.jsx";
import {checkout} from "../../services/catalogService.js";
import {money} from "../../utils/formatters.js";
import Notice from "../../components/common/Notice.jsx";
import QuantityControl from "../../components/catalog/QuantityControl.jsx";
import FoodImage from "../../components/catalog/FoodImage.jsx";
export default function CartPage(){
 const cart=useCart(),{actor}=useAuth(),{remember}=useOrders(),navigate=useNavigate(),retry=useRef({});
 const [address,setAddress]=useState(""),[lat,setLat]=useState(""),[lng,setLng]=useState(""),[busy,setBusy]=useState(false),[error,setError]=useState("");
 function locate(){if(!navigator.geolocation){setError("GPS is unavailable. Enter coordinates below.");return;}navigator.geolocation.getCurrentPosition(p=>{setLat(String(p.coords.latitude));setLng(String(p.coords.longitude));setError("");},e=>setError(e.message),{enableHighAccuracy:true,timeout:10000});}
 async function submit(e){e.preventDefault();setError("");if(!cart.lines.length)return; if(!lat.trim()||!lng.trim()||!Number.isFinite(Number(lat))||!Number.isFinite(Number(lng))){setError("Enter delivery coordinates or use GPS.");return;}
    const body={restaurant_id:cart.lines[0].item.restaurant_id,items:cart.lines.map(l=>({item_id:l.item.id,quantity:l.quantity})),expected_total:(cart.cents/100).toFixed(2),delivery_address:address.trim(),drop_lat:Number(lat),drop_lng:Number(lng)};
    const signature=JSON.stringify(body);if(retry.current.signature!==signature)retry.current={signature,key:crypto.randomUUID()};
    setBusy(true);try{const result=await checkout(actor.token,body,retry.current.key);remember(result);cart.clear();navigate("/customer/orders/"+result.id);}catch(e){setError(e.message);}finally{setBusy(false);}
 }
 if(!cart.lines.length)return <section className="panel"><h1>Your cart</h1><div className="empty"><ShoppingBag size={43}/>Your cart is empty.<Link className="button" to="/customer">Browse dishes</Link></div></section>;
 return <div className="role-page"><Link className="text-link" to="/customer"><ArrowLeft size={17}/>Continue shopping</Link><h1>Your cart</h1><div className="checkout-grid"><section className="role-section"><h2>{cart.lines[0].item.restaurant_name}</h2>{cart.lines.map(l=><div className="cart-line" key={l.item.id}><FoodImage item={l.item}/><div><strong>{l.item.name}</strong><p className="small muted">{money(l.item.price)} each</p></div><QuantityControl quantity={l.quantity} disabled={busy} onAdd={()=>cart.add(l.item)} onMinus={()=>cart.minus(l.item.id)}/><strong>{money(l.item.price*l.quantity)}</strong></div>)}<div className="section-header bill-total"><strong>Item total</strong><strong>{money(cart.cents/100)}</strong></div><p className="muted small">Your bill is calculated again by the server using the current menu prices. No delivery fees or taxes are modelled in this demo.</p></section>
 <section className="role-section"><h2>Delivery details</h2><form className="form-stack" onSubmit={submit}><label>Delivery address<textarea required minLength={5} maxLength={300} rows={3} placeholder="House, street, locality" value={address} onChange={e=>setAddress(e.target.value)} disabled={busy}/></label><button type="button" className="button secondary" onClick={locate} disabled={busy}><MapPin size={17}/>Use current GPS location</button><div className="two-grid"><label>Latitude<input required type="number" min="-90" max="90" step="any" value={lat} onChange={e=>setLat(e.target.value)} disabled={busy}/></label><label>Longitude<input required type="number" min="-180" max="180" step="any" value={lng} onChange={e=>setLng(e.target.value)} disabled={busy}/></label></div><p className="small muted">Coordinates are needed for dispatch and live tracking. Enter the delivery location, not the restaurant location.</p><Notice kind="error">{error}</Notice><button className="button checkout-button" disabled={busy}>{busy?"Placing order…":"Place order · "+money(cart.cents/100)}</button></form></section></div></div>;
}
