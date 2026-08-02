"use client";

import { useState } from "react";

export function LogoutButton() {
  const [working, setWorking] = useState(false);

  async function logout() {
    setWorking(true);
    await fetch("/api/auth/logout", { method: "POST" });
    window.location.assign("/login");
  }

  return <button type="button" onClick={logout} disabled={working} className="text-xs font-semibold text-slate-600 hover:text-slate-950 disabled:opacity-50">{working ? "Signing out" : "Sign out"}</button>;
}
