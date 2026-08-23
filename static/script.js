const form = document.querySelector("#generator-form");
const output = document.querySelector("#output");
const status = document.querySelector("#form-status");
const submitButton = document.querySelector("#submit-button");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  submitButton.disabled = true;
  status.textContent = "Sedang merangkai...";

  const payload = Object.fromEntries(new FormData(form));

  try {
    const response = await fetch("/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();

    if (!response.ok)
      throw new Error(data.error || "Cerita belum dapat dirangkai.");
    output.textContent = data.result;
    status.textContent = "Cerita siap dibaca.";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    submitButton.disabled = false;
  }
});
