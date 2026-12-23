import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { Outlet } from "react-router-dom";
import { api, storeConsumerCode, storedConsumerCode } from "../../lib/api.js";
import ProfilePicker from "../../pages/consumer/ProfilePicker.jsx";

const Ctx = createContext(null);
export const useConsumer = () => useContext(Ctx);

/** PROTOTYPE sign-in: remembers which fictional consumer you chose (no password). */
export default function ConsumerSession() {
  const [code, setCode] = useState(storedConsumerCode);
  const [profile, setProfile] = useState(null);

  const signOut = useCallback(() => {
    storeConsumerCode(null);
    setCode(null);
    setProfile(null);
  }, []);
  const signIn = useCallback((next) => {
    storeConsumerCode(next);
    setCode(next);
  }, []);

  useEffect(() => {
    window.addEventListener("glowlab:unauthorized", signOut);
    return () => window.removeEventListener("glowlab:unauthorized", signOut);
  }, [signOut]);

  useEffect(() => {
    if (!code) return;
    let live = true;
    api.get("/consumer/me").then((p) => live && setProfile(p)).catch(() => {});
    return () => { live = false; };
  }, [code]);

  const value = useMemo(() => ({ code, profile, signIn, signOut }), [code, profile, signIn, signOut]);
  return <Ctx.Provider value={value}>{code ? <Outlet /> : <ProfilePicker />}</Ctx.Provider>;
}
