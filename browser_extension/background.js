const API_BASE = "http://127.0.0.1:8765";
const ALLOWED_EXT = [".pdf", ".docx"];

// Menyimpan daftar URL yang diizinkan user via tombol "Tetap Unduh"
const bypassedUrls = new Set();
// Menyimpan detail unduhan yang dibatalkan berdasarkan notificationId
const blockedDownloads = new Map();

function hasAllowedExtension(filename) {
  if (!filename) return false;
  const lower = filename.toLowerCase();
  return ALLOWED_EXT.some((ext) => lower.endsWith(ext));
}

async function getActiveTabTitle() {
  try {
    const tabs = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
    return tabs && tabs[0] ? tabs[0].title || "" : "";
  } catch (e) {
    return "";
  }
}

async function checkWithLocalServer(payload) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 1500);
  try {
    const res = await fetch(`${API_BASE}/check`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal: controller.signal
    });
    clearTimeout(timeoutId);
    if (!res.ok) return { decision: "ALLOW" };
    return await res.json();
  } catch (err) {
    // Jika service Python desktop sedang dimatikan, loloskan unduhan agar browser tetap normal
    clearTimeout(timeoutId);
    return { decision: "ALLOW" };
  }
}

chrome.downloads.onDeterminingFilename.addListener((downloadItem, suggest) => {
  // Lepaskan penentuan nama file standar browser terlebih dahulu
  suggest();

  const filename = downloadItem.filename || "";
  const url = downloadItem.finalUrl || downloadItem.url || "";

  if (!hasAllowedExtension(filename)) {
    return;
  }

  // Jika user sebelumnya menekan tombol "Tetap Unduh" untuk URL ini
  if (bypassedUrls.has(url)) {
    bypassedUrls.delete(url);
    checkWithLocalServer({ filename, url, tab_title: "", force_allow: true });
    return;
  }

  // 1. Tahan (pause) unduhan segera agar kuota tidak terbuang
  chrome.downloads.pause(downloadItem.id, async () => {
    const tabTitle = await getActiveTabTitle();
    const result = await checkWithLocalServer({
      filename,
      url,
      tab_title: tabTitle,
      force_allow: false
    });

    if (result.decision === "DUPLICATE") {
      // 2a. Batalkan unduhan dan hapus dari riwayat download browser
      chrome.downloads.cancel(downloadItem.id, () => {
        chrome.downloads.erase({ id: downloadItem.id });
      });

      const notifId = `dup_${Date.now()}`;
      blockedDownloads.set(notifId, { url, filename });

      chrome.notifications.create(notifId, {
        type: "basic",
        iconUrl: "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
        title: "Unduhan Duplikat Dicegah!",
        message: `Dokumen ini sudah tersimpan sebagai:\n"${result.saved_name}"`,
        buttons: [{ title: "Tetap Unduh File Ini" }],
        priority: 2
      });
    } else {
      // 2b. Dokumen baru -> lanjutkan unduhan
      chrome.downloads.resume(downloadItem.id);
    }
  });
});

// Tangani klik tombol "Tetap Unduh File Ini" pada notifikasi browser
chrome.notifications.onButtonClicked.addListener((notifId, buttonIndex) => {
  if (buttonIndex === 0 && blockedDownloads.has(notifId)) {
    const item = blockedDownloads.get(notifId);
    blockedDownloads.delete(notifId);
    chrome.notifications.clear(notifId);

    bypassedUrls.add(item.url);
    chrome.downloads.download({ url: item.url });
  }
});

chrome.notifications.onClosed.addListener((notifId) => {
  blockedDownloads.delete(notifId);
});
