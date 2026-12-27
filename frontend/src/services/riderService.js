import {api} from "./api.js";
const path=id=>"/api/riders/"+encodeURIComponent(id);
export const pingLocation=(id,body,token)=>api(path(id)+"/location",{method:"POST",body,token});
export const listOffers=(id,token,signal)=>api(path(id)+"/offers",{token,signal});
export const acceptOffer=(id,offer,token)=>api(path(id)+"/offers/"+encodeURIComponent(offer)+"/accept",{method:"POST",token});
