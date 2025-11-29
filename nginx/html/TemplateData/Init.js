Logger = {
    Common: function(str, category) {
        let timestamp = (new Date()).toISOString();
        let b = document.getElementById("logBox");
        let h = str.split('\n')[0];
        let e = `
        <details class="bg-${category}-subtle text-${category} my-1" onclick="PrepareFunctions.onClickLogMsg.call(this);">
            <summary><code>${timestamp}</code> <code class="d-inline-block text-truncate text-${category}" style="max-width: 10vw">${h}</code></summary>
            <code class="text-${category}">${str}</code>
        </details>
        `;
        b.innerHTML += e;
        b.scrollTop = b.scrollHeight;
    },

    Log: function (str) {
        this.Common(str, "info");
    },
    LogWarning: function (str) {
        this.Common(str, "warning");
    },
    LogError: function (str) {
        this.Common(str, "danger");
    },
    Clear: function() {
        document.getElementById("logBox").innerHTML = '';
    }
}

PrepareFunctions = {
    llmList: {},
    selectedLLM: {
        Single: {},
        Plan: {},
        Validation: {},
        Script: {}
    },

    UpdateLLMList: function() {
        let hostURL = document.getElementById("hostInputField").value;
        let url = new URL("/llm/available-models", hostURL);
        url.port = url.port || 8000;
        fetch(url)
        .then((response) => response.json())
        .then((result) => {
            PrepareFunctions.llmList = result;

            let providerSelect = document.getElementById("providerSelection");
            providerSelect.innerHTML = "";
            for (const provider in PrepareFunctions.llmList) {
                let e = document.createElement("option");
                e.value = provider;
                e.text = provider;
                providerSelect.appendChild(e);
            }
            PrepareFunctions.onProviderChange();

            let defaultProvider = providerSelect.value;
            let defaultModel = document.getElementById("modelSelection").value;
            PrepareFunctions.selectedLLM.Single = { provider: defaultProvider, model: defaultModel };
            PrepareFunctions.selectedLLM.Plan = { provider: defaultProvider, model: defaultModel };
            PrepareFunctions.selectedLLM.Validation = { provider: defaultProvider, model: defaultModel };
            PrepareFunctions.selectedLLM.Script = { provider: defaultProvider, model: defaultModel };
        })
        .catch((error) => {
            Logger.LogError(`Invalid URL: ${URL.href}: ${error}`);
        });
    },

    IsSingleAgentMode: function() {
        return (document.querySelector("input[name=agentMode]:checked").id == 'singleAgent');
    },

    onAgentModeChange: function() {
        let agent = "Single";
        let agentSelection = document.getElementById("agentSelection");
        
        if (PrepareFunctions.IsSingleAgentMode()) {
            agentSelection.classList.remove("show");
        } else {
            agentSelection.classList.add("show");
            let activeTab = document.querySelector(".agent-tab.active");
            agent = activeTab ? (activeTab.dataset.agent || activeTab.querySelector('.agent-tab-label').innerText) : "Plan";
        }

        let providerSelect = document.getElementById("providerSelection");
        let modelSelect = document.getElementById("modelSelection");
        
        if (PrepareFunctions.selectedLLM[agent] && PrepareFunctions.selectedLLM[agent].provider) {
            providerSelect.value = PrepareFunctions.selectedLLM[agent].provider;
            providerSelect.dispatchEvent(new Event('change'));
            modelSelect.value = PrepareFunctions.selectedLLM[agent].model;
        }
    },

    onAgentChange: function(elem) {
        document.querySelectorAll(".agent-tab").forEach((e) => {
            e.classList.remove("active");
        });
        elem.classList.add("active");

        let agent = elem.dataset.agent || elem.querySelector('.agent-tab-label').innerText;
        let providerSelect = document.getElementById("providerSelection");
        let modelSelect = document.getElementById("modelSelection");
        
        if (PrepareFunctions.selectedLLM[agent] && PrepareFunctions.selectedLLM[agent].provider) {
            providerSelect.value = PrepareFunctions.selectedLLM[agent].provider;
            providerSelect.dispatchEvent(new Event('change'));
            modelSelect.value = PrepareFunctions.selectedLLM[agent].model;
        }
    },

    onProviderChange: function() {
        let agent = "Single";
        if (!PrepareFunctions.IsSingleAgentMode()) {
            let activeTab = document.querySelector(".agent-tab.active");
            agent = activeTab ? (activeTab.dataset.agent || activeTab.querySelector('.agent-tab-label').innerText) : "Plan";
        }

        let providerSelect = document.getElementById("providerSelection");
        let modelSelect = document.getElementById("modelSelection");
        let provider = providerSelect.value;
        let previousModel = PrepareFunctions.selectedLLM[agent] ? PrepareFunctions.selectedLLM[agent].model : null;
        
        modelSelect.innerHTML = "";

        for (const model of PrepareFunctions.llmList[provider]) {
            let e = document.createElement("option");
            e.value = model;
            e.text = model;
            modelSelect.appendChild(e);
        }

        // 이전에 선택한 모델이 있고 새 프로바이더에도 존재하면 유지
        if (previousModel && Array.from(modelSelect.options).some(option => option.value === previousModel)) {
            modelSelect.value = previousModel;
        }

        if (!PrepareFunctions.selectedLLM[agent]) {
            PrepareFunctions.selectedLLM[agent] = {};
        }
        PrepareFunctions.selectedLLM[agent].provider = providerSelect.value;
        PrepareFunctions.selectedLLM[agent].model = modelSelect.value;
    },

    onModelChange: function() {
        let agent = "Single";
        if (!PrepareFunctions.IsSingleAgentMode()) {
            let activeTab = document.querySelector(".agent-tab.active");
            agent = activeTab ? (activeTab.dataset.agent || activeTab.querySelector('.agent-tab-label').innerText) : "Plan";
        }

        let providerSelect = document.getElementById("providerSelection");
        let modelSelect = document.getElementById("modelSelection");
        
        if (!PrepareFunctions.selectedLLM[agent]) {
            PrepareFunctions.selectedLLM[agent] = {};
        }
        PrepareFunctions.selectedLLM[agent].provider = providerSelect.value;
        PrepareFunctions.selectedLLM[agent].model = modelSelect.value;
    },

    onResetLevel: function() {
        UnityInstance.SendMessage("GameManager", "ResetScene");
    },

    onLevelChange: function() {
        let v = document.getElementById("levelSelection").value;
        UnityInstance.SendMessage("GameManager", "ChangeLevel", parseInt(v));
    },

    onTurnDurationChange: function() {
        let v = document.getElementById("turnTimeRange").value;
        document.getElementById("turnTimeLabel").textContent = `${v}s`;
        UnityInstance.SendMessage("GameManager", "ChangeTurnTime", parseFloat(v));
    },

    onSubmitPrompt: function() {
        UnityInstance.SendMessage("GameManager", "Post");
    },

    onClickLogMsg: function() {
        let msgHeader = this.firstElementChild.children[1];
        msgHeader.classList.toggle("d-inline-block");
        msgHeader.classList.toggle("d-none");
    },

    onClearLog: function() {
        Logger.Clear();
    },

    Init: function() {
        document.getElementById("hostInputField").value = window.location.origin;
        this.UpdateLLMList();
        let v = 0.2;
        document.getElementById("turnTimeRange").value = v;
        document.getElementById("turnTimeLabel").textContent = `${v}s`;

        document.getElementById("providerSelection").addEventListener('change', this.onProviderChange);
        document.getElementById("modelSelection").addEventListener('change', this.onModelChange);
        document.getElementById("levelSelection").addEventListener('change', this.onLevelChange);
        document.getElementById("turnTimeRange").addEventListener('change', this.onTurnDurationChange);
        document.getElementById("resetLevelBtn").addEventListener('click', this.onResetLevel);
        document.getElementById("promptSendBtn").addEventListener('click', this.onSubmitPrompt);
        document.getElementById("llmSelectionRefreshBtn").addEventListener('click', this.UpdateLLMList);
    }
}

PrepareFunctions.Init();
