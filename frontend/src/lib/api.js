// Tiny fetch wrapper. Sends the demo consumer code, turns errors into friendly messages.
const CONSUMER_KEY = "glowlab.consumer";

export const storedConsumerCode = () => localStorage.getItem(CONSUMER_KEY);
export const storeConsumerCode = (code) => (code ? localStorage.setItem(CONSUMER_KEY, code) : localStorage.removeItem(CONSUMER_KEY));

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

function friendly(detail, status) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return "Something in that answer wasn't quite right. Please check it and try again.";
  if (status >= 500) return "Something went wrong on our side. Please try again in a moment.";
  return "That didn't work. Please try again.";
}

async function request(method, path, { json, form } = {}) {
  const headers = {};
  const code = storedConsumerCode();
  if (code) headers["X-Consumer-Code"] = code;
  let body;
  if (form) body = form; // the browser sets the multipart boundary itself
  else if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  }
  let res;
  // AI answers can take a minute when Gemini is busy, so the limit is generous; a hung request still ends in a clear message.
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 150000);
  try {
    res = await fetch(`/api${path}`, { method, headers, body, signal: ctl.signal });
  } catch (e) {
    throw new ApiError(e?.name === "AbortError"
      ? "This is taking longer than expected. Please try again in a moment."
      : "Can't reach Glow Lab right now. Check your connection and try again.", 0);
  } finally {
    clearTimeout(timer);
  }
  if (res.status === 401) window.dispatchEvent(new Event("glowlab:unauthorized"));
  const data = res.headers.get("content-type")?.includes("json") ? await res.json() : null;
  if (!res.ok) throw new ApiError(friendly(data?.detail, res.status), res.status);
  return data;
}

/** Download a file the server builds (such as the PDF brief) and hand it to the browser as a save-as. */
async function download(path, fallbackName = "download") {
  let res;
  try {
    res = await fetch(`/api${path}`);
  } catch {
    throw new ApiError("Can't reach Glow Lab right now. Check your connection and try again.", 0);
  }
  if (!res.ok) {
    const data = res.headers.get("content-type")?.includes("json") ? await res.json().catch(() => null) : null;
    throw new ApiError(friendly(data?.detail, res.status), res.status);
  }
  const name = /filename="?([^";]+)"?/.exec(res.headers.get("content-disposition") || "")?.[1] || fallbackName;
  const url = URL.createObjectURL(await res.blob());
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
  return name;
}

export const api = {
  download,
  get: (path) => request("GET", path),
  put: (path, json) => request("PUT", path, { json }),
  post: (path, json) => request("POST", path, { json }),
  postForm: (path, form) => request("POST", path, { form }),
  del: (path) => request("DELETE", path),
};

// The consumer's own calendar day (not the server's), as YYYY-MM-DD
export const localDate = () => new Date().toLocaleDateString("en-CA");
