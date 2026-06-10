document.addEventListener("DOMContentLoaded", function () {
  const input = document.getElementById("file-input");
  const preview = document.getElementById("preview");
  const analysis = document.getElementById("analysis-container");

  input.addEventListener("change", async (ev) => {
    const f = ev.target.files && ev.target.files[0];
    if (!f) return;
    // preview
    const url = URL.createObjectURL(f);
    preview.innerHTML = `<img src="${url}" alt="preview">`;

    // encode en base64 et poster vers /api/analyze via fetch en multipart
    const form = new FormData();
    form.append("file", f);
    const res = await fetch("/api/analyze", { method: "POST", body: form });
    const html = await res.text();
    analysis.innerHTML = html;
    // after swap hooks for HTMX are handled via htmx events if needed
  });

  // gestion d'erreurs HTMX
  document.body.addEventListener("htmx:responseError", function (evt) {
    const detail = evt.detail;
    const target = document.getElementById("confirmation-container");
    if (detail && detail.xhr && detail.xhr.responseText) {
      target.innerHTML = detail.xhr.responseText;
    }
  });
});
