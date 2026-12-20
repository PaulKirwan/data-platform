// BaaS web application client logic (CNT-WEBAPP.CMP-SPA).
// The exported functions are shared by the browser SPA and the Node smoke test.

const SESSION_KEY = "platform-baas-session";

export function normalizeBaseUrl(url) {
  return String(url || "").replace(/\/+$/, "");
}

export function decodeJwtPayload(token) {
  try {
    const part = String(token).split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = part + "=".repeat((4 - (part.length % 4)) % 4);
    const json = globalThis.atob(padded);
    return JSON.parse(json);
  } catch {
    return {};
  }
}

export function authHeaders(anonKey, accessToken, extra = {}) {
  return {
    apikey: anonKey,
    Authorization: `Bearer ${accessToken || anonKey}`,
    ...extra,
  };
}

async function parseResponse(response, action) {
  const text = await response.text();
  let body = null;
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = text;
    }
  }
  if (!response.ok) {
    const detail =
      body && typeof body === "object"
        ? body.msg || body.message || body.error_description || body.error || JSON.stringify(body)
        : body || response.statusText;
    throw new Error(`${action} failed (HTTP ${response.status}): ${detail}`);
  }
  return body;
}

export function extractSession(payload) {
  const session = payload && payload.session ? payload.session : payload;
  const token = session && session.access_token ? session.access_token : null;
  if (!token) return null;
  const user = (session && session.user) || (payload && payload.user) || {};
  const claims = decodeJwtPayload(token);
  return {
    accessToken: token,
    refreshToken: (session && session.refresh_token) || null,
    user: {
      id: user.id || claims.sub || "",
      email: user.email || claims.email || "",
      role: user.role || claims.role || "authenticated",
    },
    expiresAt: session && session.expires_at ? session.expires_at : claims.exp || null,
  };
}

export async function signUp(baseUrl, anonKey, email, password) {
  const response = await fetch(`${normalizeBaseUrl(baseUrl)}/auth/v1/signup`, {
    method: "POST",
    headers: authHeaders(anonKey, null, { "Content-Type": "application/json" }),
    body: JSON.stringify({ email, password }),
  });
  return parseResponse(response, "Sign up");
}

export async function signIn(baseUrl, anonKey, email, password) {
  const response = await fetch(`${normalizeBaseUrl(baseUrl)}/auth/v1/token?grant_type=password`, {
    method: "POST",
    headers: authHeaders(anonKey, null, { "Content-Type": "application/json" }),
    body: JSON.stringify({ email, password }),
  });
  return parseResponse(response, "Sign in");
}

export async function listPlatformTables(baseUrl, anonKey, accessToken = null) {
  const params = new URLSearchParams({
    select: "full_name,catalog,schema_name,table_name,table_type,data_source_format,storage_location,synced_at",
    order: "full_name.asc",
  });
  const response = await fetch(`${normalizeBaseUrl(baseUrl)}/rest/v1/platform_tables?${params}`, {
    headers: authHeaders(anonKey, accessToken, { Accept: "application/json" }),
  });
  const data = await parseResponse(response, "Catalog query");
  return Array.isArray(data) ? data : [];
}

export async function callHelloFunction(baseUrl, anonKey, accessToken = null) {
  const response = await fetch(`${normalizeBaseUrl(baseUrl)}/functions/v1/hello`, {
    headers: authHeaders(anonKey, accessToken, { Accept: "application/json" }),
  });
  return parseResponse(response, "Edge Function call");
}

function initUi() {
  const config = window.__PLATFORM_BAAS_CONFIG__ || {};
  const baseUrl = normalizeBaseUrl(config.supabaseUrl || "");
  const anonKey = config.supabaseAnonKey || "";
  const byId = (id) => document.getElementById(id);
  const authStatus = byId("auth-status");
  const catalogStatus = byId("catalog-status");
  const catalogBody = byId("catalog-body");
  const catalogFilter = byId("catalog-filter");
  const sessionBadge = byId("session-badge");
  const catalogRole = byId("catalog-role");
  const helloOutput = byId("hello-output");
  let session = loadSession();
  let rows = [];

  function setStatus(element, message, kind = "") {
    element.textContent = message;
    if (kind) element.dataset.kind = kind;
    else delete element.dataset.kind;
  }

  function loadSession() {
    try {
      const raw = window.localStorage.getItem(SESSION_KEY);
      if (!raw) return null;
      const stored = JSON.parse(raw);
      if (!stored || !stored.accessToken) return null;
      const claims = decodeJwtPayload(stored.accessToken);
      if (claims.exp && claims.exp * 1000 <= Date.now()) {
        window.localStorage.removeItem(SESSION_KEY);
        return null;
      }
      return stored;
    } catch {
      return null;
    }
  }

  function saveSession(next) {
    session = next;
    try {
      if (next) window.localStorage.setItem(SESSION_KEY, JSON.stringify(next));
      else window.localStorage.removeItem(SESSION_KEY);
    } catch {
      // Local storage can be unavailable in private browser modes; keep in-memory session.
    }
    renderSession();
  }

  function renderSession() {
    const signedIn = Boolean(session && session.user && session.user.email);
    byId("session-panel").classList.toggle("hidden", !signedIn);
    if (signedIn) {
      byId("session-email").textContent = session.user.email;
      byId("session-role").textContent = session.user.role || "authenticated";
      sessionBadge.textContent = `Signed in as ${session.user.email}`;
      catalogRole.textContent = "authenticated";
    } else {
      sessionBadge.textContent = "Browsing as anon";
      catalogRole.textContent = "anon";
    }
  }

  function renderCatalog() {
    const query = catalogFilter.value.trim().toLowerCase();
    const visible = query
      ? rows.filter((row) =>
          [row.full_name, row.schema_name, row.table_name, row.table_type, row.data_source_format]
            .filter(Boolean)
            .some((value) => String(value).toLowerCase().includes(query)),
        )
      : rows;
    catalogBody.replaceChildren();
    if (!visible.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 6;
      td.className = "empty";
      td.textContent = rows.length
        ? "No tables match the filter."
        : "No catalog rows available. Run src/alembic_platform/serving/supabase/sync_catalog.py to populate the mirror.";
      tr.appendChild(td);
      catalogBody.appendChild(tr);
      return;
    }
    for (const row of visible) {
      const tr = document.createElement("tr");
      const cells = [
        row.full_name,
        row.schema_name,
        row.table_name,
        row.table_type || "—",
        row.data_source_format || "—",
        row.storage_location || "—",
      ];
      cells.forEach((value, index) => {
        const td = document.createElement("td");
        if (index === 0) {
          const code = document.createElement("code");
          code.textContent = value || "—";
          td.appendChild(code);
        } else {
          td.textContent = value || "—";
        }
        tr.appendChild(td);
      });
      catalogBody.appendChild(tr);
    }
  }

  async function refreshCatalog() {
    setStatus(catalogStatus, "Loading public.platform_tables…");
    try {
      rows = await listPlatformTables(baseUrl, anonKey, session && session.accessToken);
      setStatus(catalogStatus, `${rows.length} tables loaded through PostgREST`, "ok");
      renderCatalog();
    } catch (error) {
      setStatus(catalogStatus, error.message, "error");
      rows = [];
      renderCatalog();
    }
  }

  async function refreshHello(button) {
    button.disabled = true;
    helloOutput.textContent = "Calling /functions/v1/hello…";
    try {
      const body = await callHelloFunction(baseUrl, anonKey, session && session.accessToken);
      helloOutput.textContent = JSON.stringify(body, null, 2);
    } catch (error) {
      helloOutput.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  }

  function selectTab(mode) {
    const signInMode = mode === "signin";
    byId("signin-tab").classList.toggle("active", signInMode);
    byId("signup-tab").classList.toggle("active", !signInMode);
    byId("signin-tab").setAttribute("aria-selected", String(signInMode));
    byId("signup-tab").setAttribute("aria-selected", String(!signInMode));
    byId("signin-form").classList.toggle("hidden", !signInMode);
    byId("signup-form").classList.toggle("hidden", signInMode);
  }

  async function submitAuth(event, mode) {
    event.preventDefault();
    const email = byId(`${mode}-email`).value.trim();
    const password = byId(`${mode}-password`).value;
    const button = event.currentTarget.querySelector("button[type=submit]");
    button.disabled = true;
    setStatus(authStatus, mode === "signup" ? "Creating account…" : "Signing in…");
    try {
      const payload =
        mode === "signup"
          ? await signUp(baseUrl, anonKey, email, password)
          : await signIn(baseUrl, anonKey, email, password);
      const next = extractSession(payload);
      if (next) {
        saveSession(next);
        setStatus(authStatus, mode === "signup" ? "Account created and signed in." : "Signed in.", "ok");
        event.currentTarget.reset();
        await refreshCatalog();
      } else {
        setStatus(
          authStatus,
          "Account created. Check your email to confirm before signing in.",
          "ok",
        );
      }
    } catch (error) {
      setStatus(authStatus, error.message, "error");
    } finally {
      button.disabled = false;
    }
  }

  byId("signin-tab").addEventListener("click", () => selectTab("signin"));
  byId("signup-tab").addEventListener("click", () => selectTab("signup"));
  byId("signin-form").addEventListener("submit", (event) => submitAuth(event, "signin"));
  byId("signup-form").addEventListener("submit", (event) => submitAuth(event, "signup"));
  byId("signout-button").addEventListener("click", async () => {
    saveSession(null);
    setStatus(authStatus, "Signed out. Browsing with the anon key.", "ok");
    await refreshCatalog();
  });
  catalogFilter.addEventListener("input", renderCatalog);
  byId("catalog-refresh").addEventListener("click", refreshCatalog);
  byId("hello-button").addEventListener("click", (event) => refreshHello(event.currentTarget));
  byId("config-url").textContent = baseUrl || "not configured";

  renderSession();
  refreshCatalog();
}

if (typeof document !== "undefined") {
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initUi);
  } else {
    initUi();
  }
}
