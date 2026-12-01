// Logique client simple (aucune clé API côté navigateur — Atelier 1)

document.addEventListener("DOMContentLoaded", () => {
  chargerEtatSante();
  initialiserOnglets();
  initialiserFormulaireConstat();
  initialiserAssistant();
  initialiserHistorique();
});

async function chargerEtatSante() {
  const badge = document.getElementById("mode-badge");
  try {
    const rep = await fetch("/health");
    const data = await rep.json();
    badge.textContent = `Mode : ${data.mode.toUpperCase()} | Seuil : ${data.seuil_confiance}`;
  } catch {
    badge.textContent = "API hors ligne";
  }
}

function initialiserOnglets() {
  const tabs = document.querySelectorAll(".tab");
  const panels = document.querySelectorAll(".panel");
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const cible = tab.dataset.tab;
      tabs.forEach((t) => t.classList.remove("active"));
      panels.forEach((p) => p.classList.remove("active"));
      tab.classList.add("active");
      document.getElementById(`panel-${cible}`).classList.add("active");
      if (cible === "historique") {
        chargerHistorique();
      }
    });
  });
}

function initialiserFormulaireConstat() {
  const input = document.getElementById("input-images");
  const namesEl = document.getElementById("file-names");
  const previewsEl = document.getElementById("previews");
  const form = document.getElementById("form-constat");
  const btn = document.getElementById("btn-analyser");
  const errEl = document.getElementById("constat-erreur");
  const resEl = document.getElementById("constat-resultat");

  input.addEventListener("change", () => {
    previewsEl.innerHTML = "";
    const fichiers = Array.from(input.files || []);
    if (fichiers.length === 0) {
      namesEl.textContent = "Aucun fichier sélectionné";
      return;
    }
    namesEl.textContent = fichiers.map((f) => f.name).join(", ");
    fichiers.forEach((f) => {
      const img = document.createElement("img");
      img.alt = f.name;
      img.src = URL.createObjectURL(f);
      previewsEl.appendChild(img);
    });
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errEl.classList.add("hidden");
    resEl.classList.add("hidden");

    const fichiers = Array.from(input.files || []);
    if (fichiers.length === 0) return;

    const formData = new FormData();
    fichiers.forEach((f) => formData.append("images", f));

    btn.disabled = true;
    btn.textContent = "Analyse en cours...";
    try {
      const rep = await fetch("/constat", { method: "POST", body: formData });
      const data = await rep.json();
      if (!rep.ok) {
        throw new Error(data.detail || `Erreur HTTP ${rep.status}`);
      }
      afficherResultatConstat(data);
    } catch (err) {
      errEl.textContent = `Erreur : ${err.message}`;
      errEl.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.textContent = "Lancer l'aide au constat";
    }
  });
}

function afficherResultatConstat(data) {
  document.getElementById("res-id").textContent = data.id;

  const badge = document.getElementById("res-statut");
  badge.textContent = data.statut;
  badge.className = `badge badge-${data.statut}`;

  document.getElementById("res-raison").textContent = data.raison_statut;
  document.getElementById("res-gravite").textContent = data.gravite || "Non applicable (refus)";
  document.getElementById("res-cout").textContent = `${data.cout_estime} TND`;
  document.getElementById("res-confiance").textContent = `${Math.round(data.confiance * 100)} % (${data.confiance})`;
  document.getElementById("res-meta").textContent = `${data.provider} (${data.model}) — ${data.latency_ms} ms`;

  const liste = document.getElementById("res-degats");
  liste.innerHTML = "";
  if (!data.degats || data.degats.length === 0) {
    const li = document.createElement("li");
    li.textContent = "Aucun dégât retenu.";
    liste.appendChild(li);
  } else {
    data.degats.forEach((d) => {
      const li = document.createElement("li");
      li.textContent = `${d.zone} — ${d.type_degat}${d.description ? " : " + d.description : ""}`;
      liste.appendChild(li);
    });
  }

  document.getElementById("constat-resultat").classList.remove("hidden");
}

function initialiserAssistant() {
  const input = document.getElementById("input-question");
  const form = document.getElementById("form-assistant");
  const btn = document.getElementById("btn-assistant");
  const errEl = document.getElementById("assistant-erreur");
  const resEl = document.getElementById("assistant-resultat");

  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      input.value = chip.dataset.q;
    });
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errEl.classList.add("hidden");
    resEl.classList.add("hidden");

    btn.disabled = true;
    btn.textContent = "Réflexion en cours...";
    try {
      const rep = await fetch("/assistant", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: input.value.trim() }),
      });
      const data = await rep.json();
      if (!rep.ok) {
        throw new Error(data.detail || `Erreur HTTP ${rep.status}`);
      }
      document.getElementById("agent-reponse").textContent = data.reponse;
      document.getElementById("agent-meta").textContent =
        `${data.provider} | ${data.tours} tour(s) | ${data.latency_ms} ms`;

      const outilsEl = document.getElementById("agent-outils");
      outilsEl.innerHTML = "";
      if (!data.appels || data.appels.length === 0) {
        outilsEl.innerHTML = "<li>Aucun outil appelé.</li>";
      } else {
        data.appels.forEach((a) => {
          const li = document.createElement("li");
          li.textContent = `${a.outil}(${JSON.stringify(a.arguments)})`;
          outilsEl.appendChild(li);
        });
      }

      const sourcesEl = document.getElementById("agent-sources");
      sourcesEl.innerHTML = "";
      if (!data.sources || data.sources.length === 0) {
        sourcesEl.innerHTML = "<li>Aucune source documentaire citée.</li>";
      } else {
        data.sources.forEach((s) => {
          const li = document.createElement("li");
          li.textContent = s;
          sourcesEl.appendChild(li);
        });
      }

      resEl.classList.remove("hidden");
    } catch (err) {
      errEl.textContent = `Erreur : ${err.message}`;
      errEl.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.textContent = "Interroger l'assistant";
    }
  });
}

function initialiserHistorique() {
  document
    .getElementById("btn-refresh-historique")
    .addEventListener("click", chargerHistorique);
}

async function chargerHistorique() {
  const videEl = document.getElementById("historique-vide");
  const tableEl = document.getElementById("table-historique");
  const bodyEl = document.getElementById("historique-body");

  try {
    const rep = await fetch("/historique");
    const data = await rep.json();
    const items = data.items || [];
    bodyEl.innerHTML = "";

    if (items.length === 0) {
      videEl.classList.remove("hidden");
      tableEl.classList.add("hidden");
      return;
    }

    videEl.classList.add("hidden");
    tableEl.classList.remove("hidden");
    items.forEach((item) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><code>${item.id}</code></td>
        <td>${item.date_creation}</td>
        <td><span class="badge badge-${item.statut}">${item.statut}</span></td>
        <td>${item.gravite || "—"}</td>
        <td>${item.cout_estime}</td>
        <td>${item.confiance}</td>
        <td>${item.provider} (${item.latency_ms} ms)</td>
      `;
      bodyEl.appendChild(tr);
    });
  } catch {
    videEl.textContent = "Impossible de charger l'historique.";
    videEl.classList.remove("hidden");
  }
}
