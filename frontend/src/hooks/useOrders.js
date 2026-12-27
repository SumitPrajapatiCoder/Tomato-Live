import {useContext} from "react";
import {OrderContext} from "../context/OrderContext.jsx";
export default function useOrders(){return useContext(OrderContext);}
