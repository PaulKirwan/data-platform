// Minimal Edge Function used by the local reference verification.
// The reference stack disables JWT verification on the gateway edge runtime
// (FUNCTIONS_VERIFY_JWT=false), so this endpoint returns a deterministic JSON
// response to prove the /functions/v1 route end to end.
Deno.serve(() => Response.json({ message: "Hello from Edge Functions!" }));
