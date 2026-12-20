// Node smoke test for the BaaS web application's shared client functions.
// Run against the live Compose network:
//   SUPABASE_URL=http://supabase-gateway:8000 \
//   SUPABASE_ANON_KEY="$SUPABASE_ANON_KEY" node smoke.mjs

import {
  callHelloFunction,
  extractSession,
  listPlatformTables,
  signIn,
  signUp,
} from "./public/app.js";

const baseUrl = (process.env.SUPABASE_URL || "http://supabase-gateway:8000").replace(/\/+$/, "");
const anonKey = process.env.SUPABASE_ANON_KEY || "";
if (!anonKey) {
  throw new Error("SUPABASE_ANON_KEY is required");
}

const suffix = `${Date.now()}-${Math.random().toString(16).slice(2, 8)}`;
const email = `webapp-smoke-${suffix}@data-platform.local`;
const password = "webapp-smoke-password-123";

const signup = await signUp(baseUrl, anonKey, email, password);
const signupSession = extractSession(signup);
if (!signupSession) {
  throw new Error("signup did not return an access token");
}

const login = await signIn(baseUrl, anonKey, email, password);
const session = extractSession(login);
if (!session || !session.accessToken) {
  throw new Error("sign-in did not return an access token");
}
if (session.user.email !== email) {
  throw new Error(`signed-in user mismatch: ${session.user.email}`);
}

const anonRows = await listPlatformTables(baseUrl, anonKey, null);
const tableNames = anonRows.map((row) => row.full_name);
if (!tableNames.includes("platform.kappa.trips")) {
  throw new Error("anon catalog query did not include platform.kappa.trips");
}

const authRows = await listPlatformTables(baseUrl, anonKey, session.accessToken);
if (authRows.length !== anonRows.length) {
  throw new Error("authenticated catalog query returned a different row count");
}

const hello = await callHelloFunction(baseUrl, anonKey, session.accessToken);
if (!hello || !String(hello.message || "").includes("Hello from Edge Functions")) {
  throw new Error("hello Edge Function returned an unexpected body");
}

console.log(`WEBAPP-SMOKE-OK tables=${authRows.length} user=${email}`);
