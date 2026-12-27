import {api} from "./api.js";
export const createActors=body=>api("/api/eval/actors",{method:"POST",body});
export const register=body=>api("/api/auth/register",{method:"POST",body});
export const login=body=>api("/api/auth/login",{method:"POST",body});
export const getProfile=token=>api("/api/auth/me",{token});
