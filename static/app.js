(() => {
  const STORAGE_KEY = "animation-pipeline-settings";

  const state = {
    runId: null,
    uploadedFile: null,
    sourceAnalysis: null,
    style: null,
    aspectRatio: "1:1",
    imageModel: null,
    promptModel: "mimo-v2-omni",
    videoModel: null,
    videoAspectRatio: "16:9",
    videoDuration: 8,
    videoResolution: "1080p",
    enhancedPrompt: null,
    refImage: null,
    videoPrompt: null,
    autoConfirm: false,
    config: null,
    editingStep1: false,
    editingStep3: false,
    activeStage: "source",
  };

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => document.querySelectorAll(sel);

  // ── Logging ──

  function log(msg, type = "info") {
    const entries = $("#logEntries");
    const time = new Date().toLocaleTimeString();
    const cls = type === "success" ? "log-success" : type === "error" ? "log-error" : "log-info";
    const div = document.createElement("div");
    div.className = "log-entry";
    div.innerHTML = `<span class="log-time">${time}</span><span class="${cls}">${msg}</span>`;
    entries.appendChild(div);
    entries.scrollTop = entries.scrollHeight;
  }

  // ── API helper ──

  async function api(url, options = {}) {
    const resp = await fetch(url, {
      headers: { "Content-Type": "application/json", ...options.headers },
      ...options,
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || `HTTP ${resp.status}`);
    return data;
  }

  // ── DOM helpers ──

  function showSection(id) {
    $(id).classList.remove("hidden");
    $(id).scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function hideSection(id) {
    $(id).classList.add("hidden");
  }

  function setLoading(id, loading) {
    const el = $(id);
    if (loading) el.classList.remove("hidden");
    else el.classList.add("hidden");
  }

  function populateSelect(sel, items, selectedValue) {
    const el = typeof sel === "string" ? $(sel) : sel;
    el.innerHTML = Object.entries(items)
      .map(([k, v]) => `<option value="${k}">${v}</option>`)
      .join("");
    if (selectedValue && items[selectedValue] !== undefined) {
      el.value = selectedValue;
    }
  }

  function setStage(stage, status = "active") {
    state.activeStage = stage;
    $$("#stageList .stage-item").forEach((item) => {
      const isCurrent = item.dataset.stage === stage;
      item.classList.toggle("active", isCurrent);
      if (isCurrent && status === "complete") item.classList.add("complete");
    });
  }

  function completeStage(stage) {
    const item = $(`#stageList .stage-item[data-stage="${stage}"]`);
    if (item) item.classList.add("complete");
  }

  function resetDownstream(fromStage) {
    const order = ["analysis", "style", "reference", "motion", "video"];
    const start = order.indexOf(fromStage);
    if (start < 0) return;
    order.slice(start).forEach((stage) => {
      const item = $(`#stageList .stage-item[data-stage="${stage}"]`);
      if (item) item.classList.remove("complete", "active");
    });
  }

  // ── Button groups ──

  function setupButtonGroups() {
    $$(".btn-group").forEach((group) => {
      group.querySelectorAll(".btn-option").forEach((btn) => {
        btn.addEventListener("click", () => {
          group.querySelectorAll(".btn-option").forEach((b) => b.classList.remove("active"));
          btn.classList.add("active");
        });
      });
    });
  }

  function getGroupValue(groupId) {
    const active = $(`#${groupId} .btn-option.active`);
    return active ? active.dataset.value : null;
  }

  function setGroupValue(groupId, value) {
    const group = $(`#${groupId}`);
    if (!group) return;
    group.querySelectorAll(".btn-option").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.value === value);
    });
  }

  // ── Markdown ──

  function renderMarkdown(text) {
    if (typeof marked !== "undefined" && marked.parse) {
      return marked.parse(text);
    }
    return text.replace(/\n/g, "<br>");
  }

  function setPromptView(viewId, textareaId, text, stateKey) {
    const view = $(viewId);
    const ta = $(textareaId);
    view.innerHTML = renderMarkdown(text);
    ta.value = text;
    view.classList.remove("hidden");
    ta.classList.add("hidden");
    state[stateKey] = false;
  }

  function toggleEdit(viewId, textareaId, btnId, stateKey) {
    const view = $(viewId);
    const ta = $(textareaId);
    const btn = $(btnId);
    if (!state[stateKey]) {
      view.classList.add("hidden");
      ta.classList.remove("hidden");
      ta.focus();
      btn.textContent = "Save";
      state[stateKey] = true;
    } else {
      if (stateKey === "editingStep1") state.enhancedPrompt = ta.value;
      if (stateKey === "editingStep3") state.videoPrompt = ta.value;
      view.innerHTML = renderMarkdown(ta.value);
      view.classList.remove("hidden");
      ta.classList.add("hidden");
      btn.textContent = "Edit";
      state[stateKey] = false;
    }
  }

  // ── Settings persistence (localStorage) ──

  function loadSettings() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
      if (saved.style) {
        const sel = $("#styleSelect");
        if (sel) sel.value = saved.style;
      }
      if (saved.aspectRatio) setGroupValue("aspectRatioGroup", saved.aspectRatio);
      if (saved.imageModel) {
        const sel = $("#imageModel");
        if (sel) sel.value = saved.imageModel;
      }
      if (saved.promptModel) state.promptModel = saved.promptModel;
      if (saved.videoModel) {
        const sel = $("#videoModel");
        if (sel) sel.value = saved.videoModel;
      }
      if (saved.videoAspectRatio) setGroupValue("videoAspectGroup", saved.videoAspectRatio);
      if (saved.videoDuration) setGroupValue("durationGroup", String(saved.videoDuration));
      if (saved.videoResolution) setGroupValue("resolutionGroup", saved.videoResolution);
      if (saved.autoConfirm !== undefined) {
        state.autoConfirm = saved.autoConfirm;
        $("#autoConfirm").checked = saved.autoConfirm;
      }
    } catch (e) {
      // ignore
    }
  }

  function saveSettings() {
    const settings = {
      style: $("#defaultStyle")?.value || $("#styleSelect")?.value,
      aspectRatio: $("#defaultAspectRatio")?.value || getGroupValue("aspectRatioGroup"),
      imageModel: $("#defaultImageModel")?.value || $("#imageModel")?.value,
      promptModel: $("#defaultPromptModel")?.value || state.promptModel,
      videoModel: $("#defaultVideoModel")?.value || $("#videoModel")?.value,
      videoAspectRatio: $("#defaultVideoAspect")?.value || getGroupValue("videoAspectGroup"),
      videoDuration: parseInt($("#defaultDuration")?.value || getGroupValue("durationGroup")),
      videoResolution: $("#defaultResolution")?.value || getGroupValue("resolutionGroup"),
      autoConfirm: state.autoConfirm,
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    return settings;
  }

  function applySettings(settings) {
    if (settings.style) {
      const sel = $("#styleSelect");
      if (sel) sel.value = settings.style;
    }
    if (settings.aspectRatio) setGroupValue("aspectRatioGroup", settings.aspectRatio);
    if (settings.imageModel) {
      const sel = $("#imageModel");
      if (sel) sel.value = settings.imageModel;
    }
    if (settings.promptModel) state.promptModel = settings.promptModel;
    if (settings.videoModel) {
      const sel = $("#videoModel");
      if (sel) sel.value = settings.videoModel;
    }
    if (settings.videoAspectRatio) setGroupValue("videoAspectGroup", settings.videoAspectRatio);
    if (settings.videoDuration) setGroupValue("durationGroup", String(settings.videoDuration));
    if (settings.videoResolution) setGroupValue("resolutionGroup", settings.videoResolution);
    if (settings.autoConfirm !== undefined) {
      state.autoConfirm = settings.autoConfirm;
      $("#autoConfirm").checked = settings.autoConfirm;
    }
  }

  function populateSettingsModal() {
    if (state.config) {
      populateSelect("#defaultImageModel", state.config.image_models);
      populateSelect("#defaultVideoModel", state.config.video_models);
      populateSelect("#defaultStyle", state.config.styles);
    }
    // Sync current values into settings modal
    if ($("#defaultStyle")) $("#defaultStyle").value = $("#styleSelect").value;
    if ($("#defaultImageModel")) $("#defaultImageModel").value = $("#imageModel").value;
    if ($("#defaultVideoModel")) $("#defaultVideoModel").value = $("#videoModel").value;
    if ($("#defaultPromptModel")) $("#defaultPromptModel").value = state.promptModel;
    if ($("#defaultAspectRatio")) $("#defaultAspectRatio").value = getGroupValue("aspectRatioGroup");
    if ($("#defaultVideoAspect")) $("#defaultVideoAspect").value = getGroupValue("videoAspectGroup");
    if ($("#defaultDuration")) $("#defaultDuration").value = getGroupValue("durationGroup");
    if ($("#defaultResolution")) $("#defaultResolution").value = getGroupValue("resolutionGroup");
  }

  // ── Load config from server ──

  async function loadConfig() {
    try {
      state.config = await api("/api/config");

      populateSelect("#styleSelect", state.config.styles);
      populateSelect("#imageModel", state.config.image_models);
      populateSelect("#videoModel", state.config.video_models);

      if (!state.config.has_opencode_key || !state.config.has_openrouter_key) {
        log("API keys not configured. Open Settings to add your keys.", "error");
      }

      // Apply saved settings after config loads
      loadSettings();
    } catch (e) {
      log("Failed to load config: " + e.message, "error");
    }
  }

  // ── File upload ──

  function setupUpload() {
    const dropZone = $("#dropZone");
    const fileInput = $("#fileInput");

    dropZone.addEventListener("click", () => fileInput.click());

    dropZone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropZone.classList.add("dragover");
    });

    dropZone.addEventListener("dragleave", () => {
      dropZone.classList.remove("dragover");
    });

    dropZone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropZone.classList.remove("dragover");
      if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
    });

    fileInput.addEventListener("change", () => {
      if (fileInput.files.length) handleFile(fileInput.files[0]);
    });
  }

  async function handleFile(file) {
    const formData = new FormData();
    formData.append("image", file);

    try {
      const data = await fetch("/api/upload", { method: "POST", body: formData }).then((r) => r.json());
      if (data.error) throw new Error(data.error);

      state.runId = data.run_id;
      state.uploadedFile = data.filename;
      state.sourceAnalysis = null;
      state.enhancedPrompt = null;
      state.refImage = null;
      state.videoPrompt = null;
      const preview = $("#previewImage");
      preview.src = data.url;
      preview.classList.remove("hidden");
      $("#uploadPlaceholder").classList.add("hidden");
      $("#startBtn").disabled = false;
      $("#runBadge").textContent = `Run ${data.run_id.slice(0, 8)}`;
      setStage("source");
      resetDownstream("analysis");

      log(`Image uploaded: ${data.width}x${data.height}`, "success");
    } catch (e) {
      log("Upload failed: " + e.message, "error");
    }
  }

  // ── Settings modal ──

  function setupSettings() {
    const modal = $("#settingsModal");

    $("#settingsBtn").addEventListener("click", () => {
      populateSettingsModal();
      modal.classList.remove("hidden");
      loadKeyStatus();
    });

    $("#closeSettingsBtn").addEventListener("click", () => modal.classList.add("hidden"));
    $("#cancelSettingsBtn").addEventListener("click", () => modal.classList.add("hidden"));

    modal.addEventListener("click", (e) => {
      if (e.target === modal) modal.classList.add("hidden");
    });

    $("#saveSettingsBtn").addEventListener("click", async () => {
      // Save API keys to server
      try {
        const data = await api("/api/settings", {
          method: "POST",
          body: JSON.stringify({
            opencode_key: $("#opencodeKey").value,
            openrouter_key: $("#openrouterKey").value,
          }),
        });
        updateKeyStatus(data);
      } catch (e) {
        log("Failed to save API keys: " + e.message, "error");
      }

      // Save all defaults to localStorage and apply to main UI
      const settings = saveSettings();
      applySettings(settings);
      modal.classList.add("hidden");
      log("Settings saved", "success");
    });
  }

  async function loadKeyStatus() {
    try {
      const data = await api("/api/config");
      updateKeyStatus(data);
    } catch (e) {
      // ignore
    }
  }

  function updateKeyStatus(data) {
    const status = $("#keyStatus");
    const oc = data.has_opencode_key ? "OpenCode: configured" : "OpenCode: NOT SET";
    const or = data.has_openrouter_key ? "OpenRouter: configured" : "OpenRouter: NOT SET";
    const cls = data.has_opencode_key && data.has_openrouter_key ? "log-success" : "log-error";
    status.innerHTML = `<span class="${cls}">${oc} | ${or}</span>`;
  }

  // ── Pipeline steps ──

  function captureConfig() {
    state.style = $("#styleSelect").value;
    state.aspectRatio = getGroupValue("aspectRatioGroup") || "1:1";
    state.imageModel = $("#imageModel").value;
    state.videoModel = $("#videoModel").value;
    state.videoAspectRatio = getGroupValue("videoAspectGroup") || "16:9";
    state.videoDuration = parseInt(getGroupValue("durationGroup") || "8");
    state.videoResolution = getGroupValue("resolutionGroup") || "1080p";
  }

  async function step0_AnalyzeSource() {
    captureConfig();
    resetDownstream("analysis");
    setStage("analysis");
    showSection("#analysisSection");
    setLoading("#analysisLoading", true);
    hideSection("#analysisResult");

    log(`Stage 2: Analyzing source with ${state.promptModel}...`);

    try {
      const data = await api("/api/analyze-source", {
        method: "POST",
        body: JSON.stringify({
          run_id: state.runId,
          filename: state.uploadedFile,
          user_prompt: $("#userPrompt").value,
          model: state.promptModel,
        }),
      });

      if (data.error) throw new Error(data.error);

      state.sourceAnalysis = data.analysis;
      $("#sourceAnalysisView").innerHTML = renderMarkdown(data.analysis);
      setLoading("#analysisLoading", false);
      showSection("#analysisResult");
      completeStage("analysis");
      log("Stage 2: Source analysis ready", "success");

      if (state.autoConfirm) {
        log("Auto-run: accepting source analysis", "info");
        setTimeout(() => step1_EnhancePrompt(), 300);
      }
    } catch (e) {
      setLoading("#analysisLoading", false);
      log("Stage 2 failed: " + e.message, "error");
    }
  }

  async function step1_EnhancePrompt() {
    captureConfig();
    resetDownstream("style");
    setStage("style");
    showSection("#step1Section");
    setLoading("#step1Loading", true);
    hideSection("#step1Result");

    log(`Stage 3: Building style prompt with ${state.promptModel} (${state.style})...`);

    try {
      const data = await api("/api/enhance-prompt", {
        method: "POST",
        body: JSON.stringify({
          run_id: state.runId,
          filename: state.uploadedFile,
          style: state.style,
          user_prompt: $("#userPrompt").value,
          model: state.promptModel,
          source_analysis: state.sourceAnalysis,
        }),
      });

      if (data.error) throw new Error(data.error);

      state.enhancedPrompt = data.prompt;
      setPromptView("#enhancedPromptView", "#enhancedPrompt", data.prompt, "editingStep1");
      setLoading("#step1Loading", false);
      showSection("#step1Result");
      completeStage("style");

      log("Stage 3: Style prompt ready", "success");

      if (state.autoConfirm) {
        log("Auto-run: accepting style prompt", "info");
        setTimeout(() => step2_GenerateImage(), 300);
      }
    } catch (e) {
      setLoading("#step1Loading", false);
      log("Stage 3 failed: " + e.message, "error");
    }
  }

  async function step2_GenerateImage() {
    resetDownstream("reference");
    setStage("reference");
    showSection("#step2Section");
    setLoading("#step2Loading", true);
    hideSection("#step2Result");

    log(`Stage 4: Generating reference with ${state.imageModel} (${state.aspectRatio})...`);

    try {
      const data = await api("/api/generate-image", {
        method: "POST",
        body: JSON.stringify({
          run_id: state.runId,
          prompt: state.enhancedPrompt,
          model: state.imageModel,
          aspect_ratio: state.aspectRatio,
        }),
      });

      if (data.error) throw new Error(data.error);

      state.refImage = data.filename;
      $("#refImage").src = data.url;
      $("#step2ModelBadge").textContent = state.imageModel.split("/").pop();
      setLoading("#step2Loading", false);
      showSection("#step2Result");
      completeStage("reference");

      log("Stage 4: Reference image ready", "success");

      if (state.autoConfirm) {
        log("Auto-run: accepting reference image", "info");
        setTimeout(() => step3_GenerateVideoPrompt(), 300);
      }
    } catch (e) {
      setLoading("#step2Loading", false);
      log("Stage 4 failed: " + e.message, "error");
    }
  }

  async function step3_GenerateVideoPrompt() {
    resetDownstream("motion");
    setStage("motion");
    showSection("#step3Section");
    setLoading("#step3Loading", true);
    hideSection("#step3Result");

    log("Stage 5: Building motion plan from accepted artifacts...");

    try {
      const data = await api("/api/generate-video-prompt", {
        method: "POST",
        body: JSON.stringify({
          run_id: state.runId,
          ref_image_filename: state.refImage,
          style: state.style,
          user_prompt: $("#userPrompt").value,
          source_analysis: state.sourceAnalysis,
          enhanced_prompt: state.enhancedPrompt,
          duration: state.videoDuration,
          resolution: state.videoResolution,
          aspect_ratio: state.videoAspectRatio,
          video_model: state.videoModel,
          model: state.promptModel,
        }),
      });

      if (data.error) throw new Error(data.error);

      state.videoPrompt = data.video_prompt;
      setPromptView("#videoPromptView", "#videoPrompt", data.video_prompt, "editingStep3");
      setLoading("#step3Loading", false);
      showSection("#step3Result");
      completeStage("motion");

      log("Stage 5: Motion plan ready", "success");

      if (state.autoConfirm) {
        log("Auto-run: reviewing render settings", "info");
        setTimeout(() => {
          step4_ShowVideoSummary();
          step4_GenerateVideo();
        }, 300);
      }
    } catch (e) {
      setLoading("#step3Loading", false);
      log("Stage 5 failed: " + e.message, "error");
    }
  }

  function step4_ShowVideoSummary() {
    setStage("video");
    showSection("#step4Section");

    const summary = $("#videoSummary");
    summary.innerHTML = `
      <strong>Model:</strong> ${state.videoModel} &nbsp;|&nbsp;
      <strong>Duration:</strong> ${state.videoDuration}s &nbsp;|&nbsp;
      <strong>Resolution:</strong> ${state.videoResolution} &nbsp;|&nbsp;
      <strong>Aspect:</strong> ${state.videoAspectRatio}
    `;
    $("#step4ModelBadge").textContent = state.videoModel.split("/").pop();
    log("Stage 6: Render settings ready", "success");
  }

  async function step4_GenerateVideo() {
    step4_ShowVideoSummary();

    log(`Stage 6: Submitting video job (${state.videoDuration}s, ${state.videoResolution}, ${state.videoAspectRatio})...`);

    $("#generateVideoBtn").disabled = true;
    setLoading("#step4Loading", true);
    hideSection("#step4Result");
    $("#videoProgress").style.width = "5%";
    $("#videoStatus").textContent = "Submitting video job...";

    try {
      const data = await api("/api/generate-video", {
        method: "POST",
        body: JSON.stringify({
          run_id: state.runId,
          video_prompt: state.videoPrompt,
          ref_image_filename: state.refImage,
          duration: state.videoDuration,
          resolution: state.videoResolution,
          aspect_ratio: state.videoAspectRatio,
          model: state.videoModel,
        }),
      });

      if (data.error) throw new Error(data.error);

      const jobId = data.job_id;
      log(`Stage 6: Job submitted (${jobId})`, "success");

      pollVideo(jobId);
    } catch (e) {
      setLoading("#step4Loading", false);
      $("#generateVideoBtn").disabled = false;
      log("Stage 6 failed: " + e.message, "error");
    }
  }

  function pollVideo(jobId) {
    const evtSource = new EventSource(`/api/video-stream/${jobId}`);
    let progress = 10;

    evtSource.onmessage = (event) => {
      const data = JSON.parse(event.data);

      if (data.status === "downloaded") {
        progress = 100;
        $("#videoProgress").style.width = "100%";
        $("#videoStatus").textContent = "Video ready!";

        if (data.video_url) {
          const player = $("#videoPlayer");
          player.src = data.video_url;
          player.load();
          player.play().catch(() => {});
          $("#downloadVideoBtn").href = data.video_url;
          setLoading("#step4Loading", false);
          showSection("#step4Result");
          completeStage("video");
          log("Stage 6: Video completed", "success");
        }

        evtSource.close();
        $("#generateVideoBtn").disabled = false;
      } else if (data.status === "completed") {
        // Server is still downloading the video file
        progress = 95;
        $("#videoProgress").style.width = "95%";
        $("#videoStatus").textContent = "Downloading video...";
      } else if (data.status === "failed" || data.status === "cancelled" || data.status === "expired" || data.status === "timeout") {
        setLoading("#step4Loading", false);
        $("#generateVideoBtn").disabled = false;
        log(`Stage 6: Video ${data.status}: ${data.error || ""}`, "error");
        evtSource.close();
      } else {
        progress = Math.min(progress + 3, 90);
        $("#videoProgress").style.width = `${progress}%`;
        const elapsed = data.elapsed || 0;
        $("#videoStatus").textContent = `Rendering... (${elapsed}s elapsed)`;
      }
    };

    evtSource.onerror = () => {
      setTimeout(() => {
        setLoading("#step4Loading", false);
        $("#generateVideoBtn").disabled = false;
        log("Stage 6: Connection lost", "error");
        evtSource.close();
      }, 3000);
    };
  }

  // ── Event listeners ──

  function setupEventListeners() {
    // Start pipeline
    $("#startBtn").addEventListener("click", () => {
      if (!state.uploadedFile) return;
      step0_AnalyzeSource();
    });

    $("#confirmAnalysisBtn").addEventListener("click", () => step1_EnhancePrompt());
    $("#regenAnalysisBtn").addEventListener("click", () => step0_AnalyzeSource());

    // Step 1
    $("#confirmPromptBtn").addEventListener("click", () => {
      state.enhancedPrompt = state.editingStep1 ? $("#enhancedPrompt").value : state.enhancedPrompt;
      step2_GenerateImage();
    });
    $("#editPromptBtn").addEventListener("click", () => {
      toggleEdit("#enhancedPromptView", "#enhancedPrompt", "#editPromptBtn", "editingStep1");
    });
    $("#regenPromptBtn").addEventListener("click", () => step1_EnhancePrompt());

    // Step 2
    $("#confirmImageBtn").addEventListener("click", () => step3_GenerateVideoPrompt());
    $("#regenImageBtn").addEventListener("click", () => step2_GenerateImage());

    // Step 3
    $("#confirmVideoPromptBtn").addEventListener("click", () => {
      state.videoPrompt = state.editingStep3 ? $("#videoPrompt").value : state.videoPrompt;
      step4_ShowVideoSummary();
    });
    $("#editVideoPromptBtn").addEventListener("click", () => {
      toggleEdit("#videoPromptView", "#videoPrompt", "#editVideoPromptBtn", "editingStep3");
    });

    // Step 4
    $("#generateVideoBtn").addEventListener("click", () => step4_GenerateVideo());
    $("#regenVideoBtn").addEventListener("click", () => step4_GenerateVideo());

    // Auto-confirm
    $("#autoConfirm").addEventListener("change", (e) => {
      state.autoConfirm = e.target.checked;
      saveSettings();
      log(`Auto-confirm ${state.autoConfirm ? "enabled" : "disabled"}`, "info");
    });

    // Clear log
    $("#clearLogBtn").addEventListener("click", () => {
      $("#logEntries").innerHTML = "";
    });
  }

  // ── Init ──

  document.addEventListener("DOMContentLoaded", async () => {
    await loadConfig();
    setupUpload();
    setupButtonGroups();
    setupSettings();
    setupEventListeners();
    log("Pipeline ready. Upload an image to begin.");
  });
})();
