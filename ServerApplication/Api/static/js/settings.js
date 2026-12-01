const apiBaseUrl = new URL(".", window.location.href)
    .toString()
    .replace(/\/$/, "");
const settingsForm = document.getElementById("settings-form");
const settingsFields = document.getElementById("settings-fields");
const statusMessage = document.getElementById("settings-status");
const saveButton = document.getElementById("save-settings");
let settingsFormat;

function showStatus(message, isError = false) {
    statusMessage.textContent = message;
    statusMessage.setAttribute("role", isError ? "alert" : "status");
}

function formatLabel(value) {
    return value
        .replace(/_/g, " ")
        .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function createField(labelText, value, path, parent) {
    const field = document.createElement("div");
    field.className = "settings-field";

    const label = document.createElement("label");
    const input = document.createElement("input");
    const inputId = `setting-${path.join("-")}`;
    const valueType = typeof value;

    label.htmlFor = inputId;
    label.textContent = labelText;
    input.id = inputId;
    input.dataset.settingsPath = JSON.stringify(path);
    input.dataset.valueType = valueType;

    if (valueType === "boolean") {
        input.type = "checkbox";
    } else if (valueType === "number") {
        input.type = "number";
        input.step = Number.isInteger(value) ? "1" : "any";
        input.required = true;
    } else {
        input.type = "text";
        input.value = value === null ? "" : value;
        if (path.length === 1 && path[0] === "camera_name") {
            input.required = true;
            input.value = "";
            field.classList.add("settings-field-wide");
        }
    }

    field.append(label, input);
    parent.appendChild(field);
}

function createFieldset(label, parent) {
    const fieldset = document.createElement("fieldset");
    fieldset.className = "settings-fieldset";
    const legend = document.createElement("legend");
    legend.textContent = label;
    fieldset.appendChild(legend);
    parent.appendChild(fieldset);
    return fieldset;
}

function renderSettingsFields(format, parent = settingsFields, path = []) {
    for (const [key, value] of Object.entries(format)) {
        const fieldPath = [...path, key];
        const label = formatLabel(key);

        if (Array.isArray(value)) {
            const fieldset = createFieldset(label, parent);
            value.forEach((item, index) => {
                renderSettingsValue(
                    item,
                    `${label} ${index + 1}`,
                    [...fieldPath, index],
                    fieldset,
                );
            });
        } else if (value !== null && typeof value === "object") {
            const fieldset = createFieldset(label, parent);
            renderSettingsFields(value, fieldset, fieldPath);
        } else {
            createField(label, value, fieldPath, parent);
        }
    }
}

function renderSettingsValue(value, label, path, parent) {
    if (Array.isArray(value)) {
        const fieldset = createFieldset(label, parent);
        value.forEach((item, index) => {
            renderSettingsValue(item, `${label} ${index + 1}`, [...path, index], fieldset);
        });
    } else if (value !== null && typeof value === "object") {
        const fieldset = createFieldset(label, parent);
        renderSettingsFields(value, fieldset, path);
    } else {
        createField(label, value, path, parent);
    }
}

function getAtPath(object, path) {
    return path.reduce(
        (current, key) => (current == null ? undefined : current[key]),
        object,
    );
}

function setAtPath(object, path, value) {
    const parent = path.slice(0, -1).reduce((current, key) => current[key], object);
    parent[path[path.length - 1]] = value;
}

function applySettings(settings) {
    for (const input of settingsForm.querySelectorAll("[data-settings-path]")) {
        const path = JSON.parse(input.dataset.settingsPath);
        const value = getAtPath(settings, path);
        if (value === undefined) continue;

        if (input.type === "checkbox") {
            input.checked = value;
        } else {
            input.value = value;
        }
    }
}

function readFormSettings() {
    const settings = JSON.parse(JSON.stringify(settingsFormat));
    for (const input of settingsForm.querySelectorAll("[data-settings-path]")) {
        const path = JSON.parse(input.dataset.settingsPath);
        let value;
        if (input.type === "checkbox") {
            value = input.checked;
        } else if (input.type === "number") {
            value = Number(input.value);
        } else {
            value = input.value;
        }
        setAtPath(settings, path, value);
    }
    return settings;
}

document.getElementById("load-settings").addEventListener("click", async () => {
    const cameraName = document
        .getElementById("setting-camera_name")
        .value.trim();
    if (!cameraName) {
        showStatus("Enter a camera name first.", true);
        document.getElementById("setting-camera_name").focus();
        return;
    }

    try {
        const response = await fetch(
            `${apiBaseUrl}/cam-settings?camera_name=${encodeURIComponent(cameraName)}`,
        );
        if (response.status === 204) {
            showStatus("No saved settings found for this camera. You can create them here.");
            return;
        }
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.status || `HTTP error: ${response.status}`);
        }

        applySettings(await response.json());
        showStatus("Saved settings loaded. Saving will overwrite the server settings.");
    } catch (error) {
        showStatus(`Could not load settings: ${error.message}`, true);
    }
});

settingsForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!settingsForm.reportValidity()) return;

    const settings = readFormSettings();
    settings.camera_name = settings.camera_name.trim();

    try {
        const response = await fetch(`${apiBaseUrl}/send-cam-settings`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(settings),
        });
        const result = await response.json();
        if (!response.ok) {
            throw new Error(result.status || `HTTP error: ${response.status}`);
        }
        showStatus(`Settings saved for camera "${settings.camera_name}".`);
    } catch (error) {
        showStatus(`Could not save settings: ${error.message}`, true);
    }
});

async function loadSettingsFormat() {
    try {
        const response = await fetch(`${apiBaseUrl}/settings-format`, {
            cache: "no-store",
        });
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.status || `HTTP error: ${response.status}`);
        }

        settingsFormat = await response.json();
        if (
            !settingsFormat ||
            typeof settingsFormat !== "object" ||
            Array.isArray(settingsFormat) ||
            !Object.hasOwn(settingsFormat, "camera_name")
        ) {
            throw new Error("The settings format must be an object with a camera_name field.");
        }

        renderSettingsFields(settingsFormat);
        saveButton.disabled = false;
        showStatus("Settings format loaded.");
    } catch (error) {
        showStatus(`Could not load settings format: ${error.message}`, true);
    }
}

loadSettingsFormat();
