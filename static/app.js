const STEM_ICONS = {
  vocals: "🎤",
  drums: "🥁",
  bass: "🎸",
  other: "🎹",
  guitar: "🎸",
  piano: "🎹",
};

function onFileSelect(event) {
  const file = event.target.files[0];
  if (!file) return;
  document.getElementById("fileName").textContent = file.name;
  document.getElementById("startBtn").disabled = false;
}

async function uploadAndProcess() {
  console.log("uploadAndProcess called");
  const file = document.getElementById("audioFile").files[0];
  console.log("file:", file);
  if (!file) {
    alert("ファイルを選択してください");
    return;
  }

  const btn = document.getElementById("startBtn");
  btn.disabled = true;
  document.getElementById("results").innerHTML = "";

  const form = new FormData();
  form.append("file", file);

  setStatus("アップロード中...");
  const res = await fetch("/process", { method: "POST", body: form });
  const { job_id } = await res.json();

  const midi_files = await pollUntilDone(job_id);
  setStatus("変換完了！");
  renderResults(midi_files);
  btn.disabled = false;
}

async function pollUntilDone(job_id, intervalMs = 3000) {
  const statusLabels = {
    queued: "待機中...",
    separating: "楽器を分離中 (htdemucs_6s)...",
    converting: "MIDIに変換中 (Basic Pitch)...",
  };

  while (true) {
    const res = await fetch(`/status/${job_id}`);
    const data = await res.json();

    if (data.status === "done") return data.midi_files;
    if (data.status.startsWith("error")) {
      setStatus("エラーが発生しました: " + data.status);
      throw new Error(data.status);
    }

    setStatus(statusLabels[data.status] ?? data.status);
    await new Promise((r) => setTimeout(r, intervalMs));
  }
}

function renderResults(midi_files) {
  const container = document.getElementById("results");
  for (const [stem, midiUrl] of Object.entries(midi_files)) {
    const icon = STEM_ICONS[stem] ?? "🎵";
    const card = document.createElement("div");
    card.className = "stem-card";
    card.innerHTML = `
      <div style="display:flex;align-items:center">
        <span class="stem-icon">${icon}</span>
        <span class="stem-name">${stem}</span>
      </div>
      <a href="${midiUrl}" download="${stem}.mid">
        <button class="download-btn">MIDIをダウンロード</button>
      </a>
    `;
    container.appendChild(card);
  }
}

function setStatus(msg) {
  document.getElementById("status").textContent = msg;
}
