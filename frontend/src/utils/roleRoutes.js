const known=new Set(["customer","restaurant","rider","admin"]);
export const roleHome=role=>known.has(role)?"/"+role:"/login";
export const rolePath=(role,path="")=>roleHome(role)+(path?"/"+path.replace(/^\//,""):"");
