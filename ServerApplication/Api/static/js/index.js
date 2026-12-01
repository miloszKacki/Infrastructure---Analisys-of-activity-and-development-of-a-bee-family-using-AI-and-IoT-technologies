const urlPrefix = new URL(".", window.location.href).toString().replace(/\/$/, "");

let allTimestamps = [];
let chartInstance = null;
let allValues = [];
let allDisplayLabels = [];
let currentSelected = { day: null, month: null, year: null };
let currentCamera = "default";

const startSlider = document.getElementById("rangeStart");
const endSlider = document.getElementById("rangeEnd");
const selectCamera = document.getElementById("selectCamera");

startSlider.addEventListener("input", () => {
    const start = parseInt(startSlider.value);
    const end = parseInt(endSlider.value);
    if (start >= end) {
        startSlider.value = end - 1;
    }
    updateChartRange();
});

endSlider.addEventListener("input", () => {
    const start = parseInt(startSlider.value);
    const end = parseInt(endSlider.value);
    if (end <= start) {
        endSlider.value = start + 1;
    }
    updateChartRange();
});

selectCamera.addEventListener("input", () => {
    currentCamera = selectCamera.value;
    fetchAvailableDates();
});

function updateChartRange() {
    const start = parseInt(startSlider.value);
    const end = parseInt(endSlider.value);
    updateChart(start, end);
}

document.getElementById("download-images").addEventListener("click", () => {
    const { day, month, year } = currentSelected;
    window.open(
        urlPrefix +
            `/images/download?day=${day}&month=${month}&year=${year}&selectedCamera=${currentCamera}`,
        "_blank",
    );
});

document.getElementById("download-results").addEventListener("click", () => {
    const { day, month, year } = currentSelected;
    window.open(
        urlPrefix +
            `/results/download?day=${day}&month=${month}&year=${year}&selectedCamera=${currentCamera}`,
        "_blank",
    );
});

async function fetchAndRenderTable(day, month, year) {
    try {
        currentSelected = { day, month, year };
        document
            .getElementById("download-buttons")
            .classList.add("is-visible");
        const response = await fetch(
            urlPrefix +
                `/daily?day=${day}&month=${month}&year=${year}&selectedCamera=${currentCamera}`,
        );
        if (!response.ok)
            throw new Error(`HTTP error! Status: ${response.status}`);

        const records = await response.json();
        const timestamps = Object.keys(records);
        allTimestamps = timestamps;
        allDisplayLabels = timestamps.map((ts) => {
            const date = ts.split("_")[1];
            const [hour, minute, second] = date.split("-");
            return `${hour}:${minute}:${second}`;
        });
        allValues = Object.values(records);

        startSlider.min = 0;
        endSlider.min = 1;
        startSlider.max = allDisplayLabels.length - 2;
        endSlider.max = allDisplayLabels.length - 1;

        startSlider.value = 0;
        endSlider.value = allDisplayLabels.length - 1;

        updateChartRange();
    } catch (error) {
        console.error("Error fetching or rendering chart:", error);
    }
}

async function updateChart(startIndex, endIndex) {
    const displayLabels = allDisplayLabels.slice(startIndex, endIndex);
    const values = allValues.slice(startIndex, endIndex);
    const ctx = document.getElementById("beeChart").getContext("2d");
    if (chartInstance) chartInstance.destroy();

    chartInstance = new Chart(ctx, {
        type: "line",
        data: {
            labels: displayLabels,
            datasets: [
                {
                    label: "Bees (%)",
                    data: values,
                    borderColor: "rgb(255, 193, 7)",
                    backgroundColor: "rgba(255, 193, 7, 0.2)",
                    tension: 0.3,
                    fill: true,
                    pointRadius: 3,
                },
            ],
        },
        options: {
            responsive: true,
            onClick: function (event, elements) {
                if (elements.length > 0) {
                    const index = elements[0].index;
                    const timestampKey = allTimestamps[startIndex + index];
                    fetchImage(timestampKey);
                }
            },
            scales: {
                y: {
                    min: 0,
                    max: 100,
                    title: {
                        display: true,
                        text: "% of screen occupied by bees",
                    },
                },
                x: {
                    title: {
                        display: true,
                        text: "Timestamp",
                    },
                },
            },
            plugins: {
                title: {
                    display: true,
                    text: "Bees activity over time",
                },
            },
        },
    });
}

async function fetchAvailableDates() {
    try {
        const response = await fetch(
            urlPrefix + `/all-dates?selectedCamera=${currentCamera}`,
        );
        if (!response.ok)
            throw new Error(`HTTP error! Status: ${response.status}`);
        const records = await response.json();
        const ulBody = document.getElementById("ul-body");
        ulBody.innerHTML = "";

        if (records.length === 0) {
            currentSelected = { day: null, month: null, year: null };
            allTimestamps = [];
            allValues = [];
            allDisplayLabels = [];
            if (chartInstance) {
                chartInstance.destroy();
                chartInstance = null;
            }
            document
                .getElementById("download-buttons")
                .classList.remove("is-visible");
            document.getElementById("beeImage").classList.remove("is-visible");
            return;
        }

        [
            currentSelected.day,
            currentSelected.month,
            currentSelected.year,
        ] = Object.entries(records)[0][1].split("-");

        const dateDivs = [];

        for (const [_, date] of Object.entries(records)) {
            const div = document.createElement("div");
            div.innerText = date;
            const [year, month, day] = date.split("-");

            div.addEventListener("click", () => {
                document
                    .querySelectorAll("#ul-body div")
                    .forEach((el) => el.classList.remove("selected-date"));
                div.classList.add("selected-date");
                fetchAndRenderTable(day, month, year);
            });

            ulBody.appendChild(div);
            dateDivs.push(div);
        }

        if (dateDivs.length > 0) {
            dateDivs[0].click();
        }
    } catch (error) {
        console.error("Error fetching or rendering dates:", error);
    }
}

async function fetchAndRenderCameraNames() {
    const response = await fetch(urlPrefix + `/cam-names`);
    if (!response.ok)
        throw new Error(`HTTP error! Status: ${response.status}`);
    const camNameList = await response.json();
    const cameraSelect = document.getElementById("selectCamera");
    const existingCameraNames = Array.from(
        cameraSelect.options,
        (option) => option.value,
    );
    const namesChanged =
        existingCameraNames.length !== camNameList.length ||
        existingCameraNames.some((name, index) => name !== camNameList[index]);
    if (!namesChanged) return false;

    const previousCamera = currentCamera;
    cameraSelect.replaceChildren();
    for (let i = 0; i < camNameList.length; i++) {
        const option = document.createElement("option");
        option.value = camNameList[i];
        option.text = camNameList[i];
        cameraSelect.add(option);
    }

    if (camNameList.includes(previousCamera)) {
        cameraSelect.value = previousCamera;
    }
    currentCamera = cameraSelect.value || "default";
    return currentCamera !== previousCamera;
}

function fetchImage(timestampKey) {
    const filename = convertTimestampToFilename(timestampKey);
    const url =
        urlPrefix +
        `/images/${filename}?selectedCamera=${encodeURIComponent(currentCamera)}`;
    const imgElement = document.getElementById("beeImage");
    imgElement.src = url;
    imgElement.classList.add("is-visible");
}

function convertTimestampToFilename(timestampKey) {
    const [date, time] = timestampKey.split("_");
    const formattedDate = date.replace(/-/g, "");
    const formattedTime = time.replace(/-/g, "");
    return `${formattedDate}_${formattedTime}.png`;
}

async function initialLoad() {
    await fetchAndRenderCameraNames();
    await fetchAvailableDates();
}

initialLoad();

window.setInterval(async () => {
    try {
        const cameraChanged = await fetchAndRenderCameraNames();
        if (cameraChanged) await fetchAvailableDates();
    } catch (error) {
        console.error("Error refreshing camera names:", error);
    }
}, 10000);
