// One place for all HTTP calls. Throws Error(detail) so the UI can show a useful message.
async function request(path, options = {}) {
  const res = await fetch(`/api${path}`, options);
  if (res.status === 204) return null;
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = typeof body.detail === "string" ? body.detail : `Request failed (${res.status})`;
    throw new Error(detail);
  }
  return body;
}

export const api = {
  health: () => request("/health"),
  listNotes: () => request("/notes"),
  getNote: (id) => request(`/notes/${id}`),
  deleteNote: (id) => request(`/notes/${id}`, { method: "DELETE" }),
  uploadNote: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/notes/upload", { method: "POST", body: form });
  },
  summarize: (id) => request(`/notes/${id}/summarize`, { method: "POST" }),
  ask: (id, question) =>
    request(`/notes/${id}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    }),
};
