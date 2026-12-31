const form = document.querySelector("#generator-form");
const output = document.querySelector("#output");
const status = document.querySelector("#form-status");
const submitButton = document.querySelector("#submit-button");
const copyButton = document.querySelector("#copy-button");
const aiNote = document.querySelector("#ai-note");
let currentStory = "";

// Teks AI selalu masuk lewat textContent, jadi HTML di dalamnya tidak pernah dijalankan
function addInline(parent, text) {
  text.split(/(\*\*.+?\*\*|\*[^\s*](?:[^*]*[^\s*])?\*)/).forEach((part, index) => {
    if (!part) return;
    if (index % 2 === 0) {
      parent.append(part);
      return;
    }
    const isBold = part.startsWith("**");
    const mark = document.createElement(isBold ? "strong" : "em");
    const inner = isBold ? part.slice(2, -2) : part.slice(1, -1);
    if (isBold) addInline(mark, inner);
    else mark.textContent = inner;
    parent.append(mark);
  });
}

// shortcut: hanya judul, daftar satu tingkat, tebal, dan miring. Pakai library Markdown bila perlu lebih.
function renderStory(text) {
  const story = document.createDocumentFragment();
  let block = null;

  const addTo = (tag, line, separator) => {
    if (block?.localName !== tag) {
      block = document.createElement(tag);
      story.append(block);
    } else if (separator) {
      block.append(separator);
    }
    addInline(block, line);
  };

  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.trim();
    const heading = line.match(/^(#{1,6})\s+(.+?)\s*#*$/);
    const item = line.match(/^(?:[-*•]|(\d+)[.)])\s+(.+)$/);

    if (!line || /^[-*_|:\s]{3,}$/.test(line)) {
      // baris kosong, garis pemisah, dan garis tabel menutup paragraf, tetapi tidak memutus daftar
      if (block?.localName === "p") block = null;
    } else if (heading) {
      block = null;
      addTo(heading[1].length > 2 ? "h4" : "h3", heading[2]);
      block = null;
    } else if (item) {
      const tag = item[1] ? "ol" : "ul";
      addTo(tag, "");
      const li = document.createElement("li");
      if (item[1]) li.value = Number(item[1]);
      addInline(li, item[2]);
      block.append(li);
    } else {
      const row = line.startsWith("|") && line.endsWith("|");
      addTo("p", row ? line.slice(1, -1).trim() : line, "\n");
    }
  }
  return story;
}

function setStatus(message, isError = false) {
  status.textContent = message;
  status.classList.toggle("is-error", isError);
}

// Caption dan naskah ditempel di aplikasi yang tidak membaca Markdown
function toPlainText(text) {
  return text
    .replace(/^\s*#{1,6}\s+(.+?)\s*#*$/gm, "\n$1\n")
    .replace(/\*\*(.+?)\*\*/g, "$1")
    .replace(/\*([^\s*](?:[^*\n]*[^\s*])?)\*/g, "$1")
    .replace(/^\s*[-*_]{3,}\s*$\n?/gm, "")
    .replace(/^(\s*)[*•]\s+/gm, "$1- ")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

copyButton.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(toPlainText(currentStory));
    copyButton.textContent = "Tersalin";
    setStatus("Cerita disalin.");
    setTimeout(() => (copyButton.textContent = "Salin naskah"), 2000);
  } catch {
    copyButton.textContent = "Gagal disalin";
    setStatus("Gagal menyalin. Pilih teks ceritanya, lalu salin manual.", true);
  }
});

// Di HP hasilnya ada di bawah formulir, jadi layar digeser ke sana
function showStory() {
  const panel = output.closest(".output-panel");
  if (panel.getBoundingClientRect().top < window.innerHeight / 2) return;
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  panel.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth" });
}

async function requestStory(payload) {
  let response;
  try {
    response = await fetch("/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new Error("Tidak bisa terhubung ke server. Periksa koneksi, lalu coba lagi.");
  }
  // Proxy atau server yang bermasalah bisa membalas halaman HTML
  const data = await response.json().catch(() => ({}));
  if (!response.ok || !data.result)
    throw new Error(data.error || "Cerita belum dapat dirangkai, coba lagi nanti.");
  return data.result;
}

const root = document.documentElement;
const puppet = document.querySelector(".wayang");

// Lampu mengikuti kursor: bagian yang disinari berubah dari bayangan menjadi sisi emasnya
if (matchMedia("(hover: hover) and (prefers-reduced-motion: no-preference)").matches) {
  addEventListener("pointermove", (event) => {
    const box = puppet.getBoundingClientRect();
    const x = event.clientX - box.left;
    const y = event.clientY - box.top;
    // Di luar wayang, lampu kembali menyinari wajahnya
    const inside = x > 0 && y > 0 && x < box.width && y < box.height;
    puppet.style.setProperty("--x", inside ? `${x}px` : "");
    puppet.style.setProperty("--y", inside ? `${y}px` : "");
  });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  submitButton.disabled = true;
  setStatus("Dalang sedang menyusun naskah...");
  root.classList.add("is-loading");

  const payload = Object.fromEntries(new FormData(form));

  try {
    const story = await requestStory(payload);
    output.replaceChildren(renderStory(story));
    currentStory = story;
    output.closest(".output-panel").hidden = false;
    root.classList.add("has-story");
    copyButton.textContent = "Salin naskah";
    copyButton.hidden = false;
    aiNote.hidden = false;
    setStatus("Naskah siap dibaca.");
    showStory();
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    submitButton.disabled = false;
    root.classList.remove("is-loading");
  }
});
