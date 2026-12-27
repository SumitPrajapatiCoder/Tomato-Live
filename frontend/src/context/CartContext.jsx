import {createContext,useContext,useState,useMemo} from "react";
const Cart=createContext(null);
export function CartProvider({children}){
 const [lines,setLines]=useState([]);
 const count=lines.reduce((s,l)=>s+l.quantity,0),cents=lines.reduce((s,l)=>s+Math.round(l.item.price*100)*l.quantity,0);
 function add(item){
   if(lines.length&&lines[0].item.restaurant_id!==item.restaurant_id){
      if(!window.confirm("Your cart contains food from another restaurant. Replace the current cart?"))return;
      setLines([{item,quantity:1}]);return;
   }
   setLines(old=>{const found=old.find(l=>l.item.id===item.id);return found?old.map(l=>l.item.id===item.id?{item,quantity:Math.min(99,l.quantity+1)}:l):old.length<50?[...old,{item,quantity:1}]:old;});
 }
 function minus(id){setLines(old=>old.map(l=>l.item.id===id?{...l,quantity:l.quantity-1}:l).filter(l=>l.quantity>0));}
 function clear(){setLines([]);}
 return <Cart.Provider value={{lines,count,cents,add,minus,clear}}>{children}</Cart.Provider>;
}
export const useCart=()=>useContext(Cart);
