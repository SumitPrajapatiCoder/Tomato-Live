import {Routes,Route,Navigate,useLocation} from "react-router-dom";
import RoleGate from "./RoleGate.jsx";
import {roleHome,rolePath} from "../utils/roleRoutes.js";
import useAuth from "../hooks/useAuth.js";
import AuthLayout from "../layouts/AuthLayout.jsx";
import CustomerLayout from "../layouts/CustomerLayout.jsx";
import RestaurantLayout from "../layouts/RestaurantLayout.jsx";
import RiderLayout from "../layouts/RiderLayout.jsx";
import AdminLayout from "../layouts/AdminLayout.jsx";
import CustomerDashboard from "../pages/customer/CustomerDashboard.jsx";
import CartPage from "../pages/customer/CartPage.jsx";
import MenuPage from "../pages/restaurant/MenuPage.jsx";
import RestaurantDashboard from "../pages/restaurant/RestaurantDashboard.jsx";
import RiderDashboard from "../pages/rider/RiderDashboard.jsx";
import AdminDashboard from "../pages/admin/AdminDashboard.jsx";
import AdminUsers from "../pages/admin/AdminUsers.jsx";
import AdminUserDetails from "../pages/admin/AdminUserDetails.jsx";
import Login from "../pages/Login.jsx";
import Orders from "../pages/Orders.jsx";

import OrderDetails from "../pages/OrderDetails.jsx";
import LiveTracking from "../pages/LiveTracking.jsx";
import Riders from "../pages/Riders.jsx";
import Dispatch from "../pages/Dispatch.jsx";
import Payments from "../pages/Payments.jsx";
import Support from "../pages/Support.jsx";
import NotFound from "../pages/NotFound.jsx";
import Feedback from "../pages/Feedback.jsx";

function Home(){const {actor}=useAuth();return <Navigate to={actor?roleHome(actor.role):"/login"} replace/>;}
function Legacy(){const {actor}=useAuth(),loc=useLocation();return <Navigate to={actor?rolePath(actor.role,loc.pathname)+loc.search:"/login"} replace/>;}
export default function AppRoutes(){return <Routes>
  <Route index element={<Home/>}/>
  <Route element={<AuthLayout/>}><Route path="login" element={<Login/>}/></Route>

  <Route element={<RoleGate role="customer"/>}><Route path="customer" element={<CustomerLayout/>}>
    <Route index element={<CustomerDashboard/>}/>
    <Route path="orders" element={<Orders/>}/><Route path="orders/create" element={<Navigate to="/customer" replace/>}/><Route path="cart" element={<CartPage/>}/>
    <Route path="orders/:id" element={<OrderDetails/>}/><Route path="orders/:id/track" element={<LiveTracking/>}/>
    <Route path="tracking" element={<LiveTracking/>}/><Route path="payments" element={<Payments/>}/><Route path="support" element={<Support/>}/><Route path="feedback" element={<Feedback/>}/>
    <Route path="*" element={<NotFound/>}/>
  </Route></Route>
  <Route element={<RoleGate role="restaurant"/>}><Route path="restaurant" element={<RestaurantLayout/>}>
    <Route index element={<RestaurantDashboard/>}/><Route path="menu" element={<MenuPage/>}/>
    <Route path="orders" element={<Orders/>}/><Route path="orders/:id" element={<OrderDetails/>}/><Route path="orders/:id/track" element={<LiveTracking/>}/>
    <Route path="tracking" element={<LiveTracking/>}/><Route path="payments" element={<Payments/>}/><Route path="support" element={<Support/>}/><Route path="feedback" element={<Feedback/>}/>
    <Route path="*" element={<NotFound/>}/>
  </Route></Route>
  <Route element={<RoleGate role="rider"/>}><Route path="rider" element={<RiderLayout/>}>
    <Route index element={<RiderDashboard/>}/>
    <Route path="dispatch" element={<Dispatch/>}/><Route path="riders" element={<Riders/>}/>
    <Route path="orders" element={<Orders/>}/><Route path="orders/:id" element={<OrderDetails/>}/><Route path="orders/:id/track" element={<LiveTracking/>}/>
    <Route path="tracking" element={<LiveTracking/>}/><Route path="support" element={<Support/>}/><Route path="feedback" element={<Feedback/>}/>
    <Route path="*" element={<NotFound/>}/>
  </Route></Route>
  <Route element={<RoleGate role="admin"/>}><Route path="admin" element={<AdminLayout/>}>
    <Route index element={<AdminDashboard/>}/>
    <Route path="customers" element={<AdminUsers key="customer" role="customer"/>}/>
    <Route path="riders" element={<AdminUsers key="rider" role="rider"/>}/>
    <Route path="restaurants" element={<AdminUsers key="restaurant" role="restaurant"/>}/>
    <Route path="users/:id" element={<AdminUserDetails/>}/>
    <Route path="orders" element={<Orders/>}/><Route path="orders/:id" element={<OrderDetails/>}/><Route path="orders/:id/track" element={<LiveTracking/>}/>
    <Route path="tracking" element={<LiveTracking/>}/><Route path="payments" element={<Payments/>}/>
    <Route path="support" element={<Support/>}/><Route path="feedback" element={<Feedback/>}/><Route path="*" element={<NotFound/>}/>
  </Route></Route>
  {["orders","orders/create","orders/:id","orders/:id/track","tracking","riders","dispatch","payments","support"].map(path=><Route key={path} path={path} element={<Legacy/>}/>)}
  <Route path="*" element={<NotFound/>}/>
</Routes>;}
