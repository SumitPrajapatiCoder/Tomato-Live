import {Outlet,Link} from "react-router-dom";
import {Home,ShoppingBag,MapPin,MessageCircle,CreditCard,Plus} from "lucide-react";
import Brand from "../components/Brand.jsx";
import RoleNav from "../components/role/RoleNav.jsx";
import AccountMenu from "../components/role/AccountMenu.jsx";
import useAuth from "../hooks/useAuth.js";
import {CartProvider,useCart} from "../context/CartContext.jsx";
const nav=[{to:"/customer",label:"Home",icon:Home,end:true},{to:"/customer/orders",label:"My orders",icon:ShoppingBag},{to:"/customer/tracking",label:"Track",icon:MapPin},{to:"/customer/payments",label:"Payments",icon:CreditCard},{to:"/customer/feedback",label:"Feedback",icon:MessageCircle},{to:"/customer/support",label:"Support",icon:MessageCircle}];
export default function CustomerLayout(){const {actor}=useAuth();return <CartProvider key={actor.id}><CustomerShell/></CartProvider>;}
function CustomerShell(){const cart=useCart();return <div className="customer-shell">
 <header className="customer-top"><div className="customer-top-inner"><Brand/><Link className="button cart-header-link" to="/customer/cart"><ShoppingBag size={18}/>Cart ({cart.count})</Link><AccountMenu/></div><RoleNav items={nav} className="customer-nav"/></header>
 <main className="customer-main"><Outlet/></main><footer className="role-footer">Tomato Live <span>Customer workspace</span></footer>
 </div>;}
