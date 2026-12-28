async function checkStatus() {
  const box = document.getElementById("statusBox");
  try {
    const res = await fetch("http://127.0.0.1:8765/health");
    if (res.ok) {
      box.textContent = "● Terhubung ke Aplikasi Desktop";
      box.className = "box ok";
      return;
    }
  } catch (e) {}
  box.textContent = "○ Aplikasi Desktop Nonaktif";
  box.className = "box err";
}

checkStatus();
