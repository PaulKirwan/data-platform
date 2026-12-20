// Minimal Edge Function used by the local reference verification and the BaaS
// web app. The Envoy gateway intentionally leaves CORS to user functions, so
// this function returns CORS headers and handles preflight requests itself.
const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Content-Type": "application/json",
};

Deno.serve((request) => {
  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: CORS_HEADERS });
  }
  return Response.json({ message: "Hello from Edge Functions!" }, { headers: CORS_HEADERS });
});
