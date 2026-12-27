import {useState} from "react";
import {Outlet} from "react-router-dom";
import Header from "../components/Header.jsx";
import Sidebar from "../components/Sidebar.jsx";
import Footer from "../components/Footer.jsx";
export default function MainLayout(){
  const [open,setOpen]=useState(false);
  return <div className="app-layout"><Sidebar open={open} close={()=>setOpen(false)}/>{open&&<button className="overlay" aria-label="Close menu" onClick={()=>setOpen(false)}/>}<div className="shell"><Header open={open} toggle={()=>setOpen(!open)}/><main className="main-content"><Outlet/></main><Footer/></div></div>;
}
