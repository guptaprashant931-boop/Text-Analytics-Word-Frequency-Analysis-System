/**
 * script.js
 * ---------
 * Vanilla JavaScript -- no frameworks, no build tools. Talks to the
 * Django REST Framework backend using the built-in fetch() API.
 *
 * Change API_BASE_URL if your backend runs somewhere other than
 * http://127.0.0.1:8000
 */

const API_BASE_URL = "http://127.0.0.1:8000/api";

// ---------------------------------------------------------------------
// Small DOM helpers
// ---------------------------------------------------------------------
const $ = (selector) => document.querySelector(selector);

function setStatus(message, type = "") {
  const el = $("#upload-status");
  el.textContent = message;
  el.className = `status ${type}`;
}

// ---------------------------------------------------------------------
// 1. UPLOAD FORM — sends either a file or pasted text to /documents/upload/
// ---------------------------------------------------------------------
$("#upload-form").addEventListener("submit", async (event) => {
  event.preventDefault(); // stop the browser's default full-page form submit

  const title = $("#title").value.trim();
  const fileInput = $("#file");
  const text = $("#text").value.trim();

  if (!fileInput.files.length && !text) {
    setStatus("Please upload a file or paste some text first.", "error");
    return;
  }

  // FormData lets us send a file + text fields together as
  // multipart/form-data, exactly what Django's MultiPartParser expects.
  const formData = new FormData();
  if (title) formData.append("title", title);
  if (fileInput.files.length) formData.append("uploaded_file", fileInput.files[0]);
  if (text) formData.append("text", text);

  setStatus("Analyzing...", "");

  try {
    const response = await fetch(`${API_BASE_URL}/documents/upload/`, {
      method: "POST",
      body: formData, // do NOT set Content-Type manually -- the browser
                       // sets the correct multipart boundary automatically
    });

    if (!response.ok) {
      const errBody = await response.json().catch(() => ({}));
      throw new Error(errBody.error || `Server responded with ${response.status}`);
    }

    const document_ = await response.json();
    setStatus(
      `Done! "${document_.title}" processed: ${document_.total_word_count} total words, ${document_.unique_word_count} unique.`,
      "success"
    );

    // Reset the form and refresh the document list + jump straight to
    // that document's report so the user sees the result immediately.
    $("#upload-form").reset();
    await loadDocumentList();
    await loadReport(document_.id, document_.title);

  } catch (err) {
    setStatus(`Error: ${err.message}`, "error");
  }
});

// ---------------------------------------------------------------------
// 2. DOCUMENT LIST — GET /documents/
// ---------------------------------------------------------------------
async function loadDocumentList() {
  const tbody = document.querySelector("#document-table tbody");
  tbody.innerHTML = `<tr><td colspan="7">Loading...</td></tr>`;

  try {
    const response = await fetch(`${API_BASE_URL}/documents/`);
    const docs = await response.json();

    if (!docs.length) {
      tbody.innerHTML = `<tr><td colspan="7">No documents uploaded yet.</td></tr>`;
      return;
    }

    tbody.innerHTML = docs.map((doc) => `
      <tr>
        <td>${doc.id}</td>
        <td>${escapeHtml(doc.title)}</td>
        <td>${doc.status}</td>
        <td>${doc.total_word_count}</td>
        <td>${doc.unique_word_count}</td>
        <td>${new Date(doc.uploaded_at).toLocaleString()}</td>
        <td><button class="view-btn" data-id="${doc.id}" data-title="${escapeHtml(doc.title)}">View Report</button></td>
      </tr>
    `).join("");

    // Wire up each "View Report" button.
    tbody.querySelectorAll(".view-btn").forEach((btn) => {
      btn.addEventListener("click", () => loadReport(btn.dataset.id, btn.dataset.title));
    });

  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="7">Failed to load documents: ${err.message}</td></tr>`;
  }
}

$("#refresh-list-btn").addEventListener("click", loadDocumentList);

// ---------------------------------------------------------------------
// 3. PER-DOCUMENT RANKED REPORT — GET /documents/<id>/report/
// ---------------------------------------------------------------------
async function loadReport(documentId, title) {
  const section = $("#report-section");
  const tbody = $("#report-table-body");
  section.hidden = false;
  $("#report-doc-title").textContent = title;
  tbody.innerHTML = `<tr><td colspan="3">Loading...</td></tr>`;

  try {
    const response = await fetch(`${API_BASE_URL}/documents/${documentId}/report/?top=30`);
    const data = await response.json();

    tbody.innerHTML = data.results.map((row) => `
      <tr>
        <td>#${row.rank}</td>
        <td>${escapeHtml(row.word)}</td>
        <td>${row.count}</td>
      </tr>
    `).join("");

    section.scrollIntoView({ behavior: "smooth" });

  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="3">Failed to load report: ${err.message}</td></tr>`;
  }
}

// ---------------------------------------------------------------------
// 4. CROSS-DOCUMENT ANALYTICS — GET /analytics/summary/ + /analytics/top-words/
// ---------------------------------------------------------------------
$("#load-analytics-btn").addEventListener("click", async () => {
  const summaryBox = $("#summary-box");
  const topWordsBody = $("#top-words-body");
  summaryBox.innerHTML = "Loading...";
  topWordsBody.innerHTML = `<tr><td colspan="3">Loading...</td></tr>`;

  try {
    const [summaryRes, topWordsRes] = await Promise.all([
      fetch(`${API_BASE_URL}/analytics/summary/`),
      fetch(`${API_BASE_URL}/analytics/top-words/?top=20`),
    ]);
    const summary = await summaryRes.json();
    const topWords = await topWordsRes.json();

    summaryBox.innerHTML = `
      <div class="summary-item"><div class="value">${summary.total_documents}</div><div class="label">Documents</div></div>
      <div class="summary-item"><div class="value">${summary.total_words_counted}</div><div class="label">Total Words Counted</div></div>
      <div class="summary-item"><div class="value">${summary.distinct_words_overall}</div><div class="label">Distinct Words</div></div>
      <div class="summary-item"><div class="value">${summary.most_common_word ? escapeHtml(summary.most_common_word.word) : "-"}</div><div class="label">Most Common Word</div></div>
    `;

    topWordsBody.innerHTML = topWords.results.map((row) => `
      <tr>
        <td>${escapeHtml(row.word)}</td>
        <td>${row.total_count}</td>
        <td>${row.doc_appearances}</td>
      </tr>
    `).join("");

  } catch (err) {
    summaryBox.innerHTML = `<p>Failed to load analytics: ${err.message}</p>`;
  }
});

// ---------------------------------------------------------------------
// Utility: escape user-supplied text before inserting into innerHTML,
// to avoid basic HTML/script injection from document titles or words.
// ---------------------------------------------------------------------
function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// ---------------------------------------------------------------------
// Initial load when the page opens
// ---------------------------------------------------------------------
loadDocumentList();
