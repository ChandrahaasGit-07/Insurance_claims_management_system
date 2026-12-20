const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

function getToken() {
  const token = localStorage.getItem("access_token");
  if (!token) throw new Error("Please login to continue.");
  return token;
}

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      Authorization: `Bearer ${getToken()}`,
      ...(options.headers || {}),
    },
  });

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    const message = typeof detail === "string" ? detail : detail?.message || "Request failed.";
    throw new Error(message);
  }
  return data;
}

export function createClaim(payload) {
  return request("/claims", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function updateClaim(claimId, payload) {
  return request(`/claims/${claimId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function getClaims(status = "") {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return request(`/claims${query}`);
}

export function getClaim(claimId) {
  return request(`/claims/${claimId}`);
}

export function validateClaim(claimId) {
  return request(`/claims/${claimId}/validate`, { method: "POST" });
}

export function submitClaim(claimId) {
  return request(`/claims/${claimId}/submit`, { method: "POST" });
}

export function respondToInformation(claimId, message) {
  return request(`/claims/${claimId}/information-response`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });
}

export function submitFeedback(claimId, payload) {
  return request(`/claims/${claimId}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function uploadDocument(claimId, documentType, file, onProgress) {
  const formData = new FormData();
  formData.append("document_type", documentType);
  formData.append("file", file);

  const xhr = new XMLHttpRequest();
  const promise = new Promise((resolve, reject) => {
    xhr.open("POST", `${API_BASE_URL}/claims/${claimId}/documents`);
    xhr.setRequestHeader("Authorization", `Bearer ${getToken()}`);
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && onProgress) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    };
    xhr.onload = () => {
      let data = null;
      try { data = JSON.parse(xhr.responseText); } catch { /* ignore */ }
      if (xhr.status >= 200 && xhr.status < 300) resolve(data);
      else {
        const detail = data?.detail;
        reject(new Error(typeof detail === "string" ? detail : detail?.message || "Upload failed."));
      }
    };
    xhr.onerror = () => reject(new Error("Unable to connect to the server."));
    xhr.send(formData);
  });
  return promise;
}

export async function downloadDocument(claimId, fileDocument) {
  const response = await fetch(
    `${API_BASE_URL}/claims/${claimId}/documents/${fileDocument.document_id}`,
    { headers: { Authorization: `Bearer ${getToken()}` } }
  );
  if (!response.ok) throw new Error("Unable to download document.");
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = fileDocument.original_file_name;
  anchor.click();
  URL.revokeObjectURL(url);
}

export async function deleteDocument(claimId, documentId) {
  return request(`/claims/${claimId}/documents/${documentId}`, { method: "DELETE" });
}
