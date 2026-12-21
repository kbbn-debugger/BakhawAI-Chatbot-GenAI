// The browser sends messages to Python. Keep API keys on the server.
const form = document.querySelector("#chat");
const input = document.querySelector("#message");
const messages = document.querySelector("#messages");
const status = document.querySelector("#status");
const reset = document.querySelector("#reset");
const send = document.querySelector("#send");
const site = document.querySelector("#site");
const sidebar = document.querySelector("#sidebar");
const speciesList = document.querySelector("#species");
const search = document.querySelector("#search");

// Same 30 profiles as knowledge/species; tests/test_app.py keeps the two in step.
const SPECIES = ["Aegiceras corniculatum", "Aegiceras floridum", "Avicennia alba", "Avicennia marina", "Avicennia officinalis", "Avicennia rumphiana", "Bruguiera cylindrica", "Bruguiera gymnorhiza", "Bruguiera parviflora", "Bruguiera sexangula", "Camptostemon philippinensis", "Ceriops decandra", "Ceriops tagal", "Excoecaria agallocha", "Heritiera littoralis", "Kandelia candel", "Lumnitzera littorea", "Lumnitzera racemosa", "Nypa fruticans", "Osbornia octodonta", "Pemphis acidula", "Rhizophora apiculata", "Rhizophora mucronata", "Rhizophora stylosa", "Scyphiphora hydrophyllacea", "Sonneratia alba", "Sonneratia caseolaris", "Sonneratia ovata", "Xylocarpus granatum", "Xylocarpus moluccensis"];
const TOOL_LABELS = {
  search_knowledge: "Knowledge search",
  recommend_species: "Species recommendation",
  planting_guide: "Planting guide",
  seedling_calculator: "Seedling calculator",
};

const LABELS = { salinity_ppt: "salinity (ppt)", tidal_zone: "tidal zone", substrate: "substrate", setting: "setting" };

function showSite(values) {
  const parts = Object.entries(LABELS)
    .filter(([key]) => values[key] !== undefined && values[key] !== null)
    .map(([key, label]) => label + ": " + String(values[key]).replace("_", " "));
  site.textContent = "Remembered site: " + parts.join(", ");
  site.hidden = parts.length === 0;
}

function setBusy(busy) {
  reset.disabled = busy;
  send.disabled = busy;
}

function addMessage(role, message) {
  const row = document.createElement("article");
  row.className = role;
  // Plain text keeps user and model text from becoming executable HTML.
  row.textContent = message;
  // Bubbles show who is speaking; screen readers get it in words.
  row.setAttribute("aria-label", (role === "user" ? "You: " : "BakhawAI: ") + message);
  messages.append(row);
  return row;
}

function showTools(tools) {
  if (!tools.length) return;
  const line = document.createElement("p");
  line.className = "used";
  line.textContent = "Used: " + [...new Set(tools)].map((name) => TOOL_LABELS[name] || name).join(", ");
  messages.append(line);
}

// Put a question in the box so the user can edit it before sending.
function fill(text) {
  input.value = text;
  input.focus();
}

async function request(path, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch(path, options);
  const result = await response.json();
  if (!response.ok) {
    throw new Error(typeof result.detail === "string" ? result.detail : "Check the request and try again.");
  }
  return result;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || send.disabled) return;
  setBusy(true);
  status.textContent = "";
  const asked = addMessage("user", message);
  const thinking = addMessage("assistant thinking", "BakhawAI is thinking…");
  thinking.scrollIntoView({ block: "nearest" });
  input.value = "";
  try {
    const result = await request("/api/chat", { message });
    thinking.remove();
    const answer = addMessage("assistant", result.answer);
    showTools(result.tools);
    showSite(result.site);
    answer.scrollIntoView({ block: "nearest" });
  } catch (error) {
    asked.remove();
    thinking.remove();
    if (!input.value) input.value = message;
    status.textContent = error.message;
  } finally {
    setBusy(false);
  }
});

input.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
  event.preventDefault();
  form.requestSubmit();
});

reset.addEventListener("click", async () => {
  setBusy(true);
  try {
    await request("/api/reset", {});
    messages.replaceChildren();
    showSite({});
    input.value = "";
    status.textContent = "New conversation started.";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    setBusy(false);
  }
});

for (const example of document.querySelectorAll("#examples button")) {
  example.addEventListener("click", () => fill(example.textContent));
}

for (const name of SPECIES) {
  const item = document.createElement("li");
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = name;
  button.addEventListener("click", () => fill("Tell me about " + name));
  item.append(button);
  speciesList.append(item);
}
document.querySelector("#count").textContent = SPECIES.length;

search.addEventListener("input", () => {
  const wanted = search.value.trim().toLowerCase();
  for (const item of speciesList.children) item.hidden = !item.textContent.toLowerCase().includes(wanted);
});

// Phones start with the sidebar folded so the chat is visible first.
const narrow = window.matchMedia("(max-width: 45rem)");
sidebar.open = !narrow.matches;
narrow.addEventListener("change", () => { sidebar.open = !narrow.matches; });

request("/api/session").then((session) => {
  for (const message of session.messages) addMessage(message.role, message.content);
  messages.scrollTop = messages.scrollHeight;
  showSite(session.site);
  status.textContent = session.configured ? "Ready" : "Add your Gemini API key to begin.";
  setBusy(false);
}).catch((error) => {
  status.textContent = error.message + " Refresh the page to reconnect.";
});
