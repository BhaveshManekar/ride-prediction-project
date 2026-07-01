document.addEventListener("DOMContentLoaded", function () {
    const zoneCoordinates = {
        1: { lat: 18.5204, lng: 73.8567, name: "Pune City Center" },
        2: { lat: 18.5330, lng: 73.8485, name: "Koregaon Park" },
        3: { lat: 18.6298, lng: 73.7997, name: "Balewadi Tech Hub" },
        4: { lat: 18.4386, lng: 73.8678, name: "Kondhwa Residential" },
        5: { lat: 19.0896, lng: 72.8656, name: "Mumbai CBD" }
    };

    const map = L.map("map", { zoomControl: false }).setView([18.5604, 73.8567], 11);
    L.control.zoom({ position: "bottomright" }).addTo(map);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors"
    }).addTo(map);

    const layersGroup = L.layerGroup().addTo(map);
    const errorBanner = document.getElementById("forecastError");
    const form = document.getElementById("forecastForm");
    const forecastButton = document.getElementById("forecastButton");
    const zoneInput = document.getElementById("zoneInput");

    function setText(id, value) {
        const el = document.getElementById(id);
        if (el) {
            el.textContent = value;
        }
    }

    function showError(message) {
        if (!errorBanner) {
            alert(message);
            return;
        }
        errorBanner.textContent = message;
        errorBanner.classList.remove("d-none");
    }

    function clearError() {
        if (!errorBanner) {
            return;
        }
        errorBanner.textContent = "";
        errorBanner.classList.add("d-none");
    }

    function demandColor(demand, selected) {
        if (!selected) {
            return "#3b82f6";
        }
        if (demand >= 28) {
            return "#ef4444";
        }
        if (demand >= 20) {
            return "#f59e0b";
        }
        return "#16a34a";
    }

    function renderZonesOnMap(highlightZoneId = null, demand = 0, surge = 1.0) {
        layersGroup.clearLayers();

        Object.keys(zoneCoordinates).forEach((id) => {
            const config = zoneCoordinates[id];
            const selected = Number(id) === Number(highlightZoneId);
            const colorHex = demandColor(demand, selected);
            const circle = L.circle([config.lat, config.lng], {
                color: colorHex,
                fillColor: colorHex,
                fillOpacity: selected ? 0.48 : 0.2,
                radius: selected ? 1300 + surge * 150 : 760,
                weight: selected ? 3 : 2
            });

            circle.bindPopup(`<strong>${config.name}</strong><br>Zone ${id}`);
            circle.on("click", function () {
                zoneInput.value = id;
                setText("selectedZoneName", config.name);
            });

            layersGroup.addLayer(circle);
            if (selected) {
                map.panTo([config.lat, config.lng]);
            }
        });
    }

    function setLoading(isLoading) {
        if (!forecastButton) {
            return;
        }
        forecastButton.disabled = isLoading;
        forecastButton.querySelector("span").textContent = isLoading ? "Running forecast" : "Run forecast";
    }

    function updateMetrics(data) {
        setText("weatherMetric", data.weather.condition);
        setText("tempMetric", data.weather.temp_c);
        setText("predictionMetric", data.predicted_demand);
        setText("surgeMetric", `${data.surge_multiplier}x`);
        setText("selectedZoneName", data.zone_name);
        setText("modelBadge", data.model_loaded ? "Model active" : "Fallback active");
        renderZonesOnMap(data.inputs.zone, Number(data.predicted_demand), Number(data.surge_multiplier));
    }

    document.querySelectorAll(".quick-zones button").forEach((button) => {
        button.addEventListener("click", function () {
            zoneInput.value = this.dataset.zone;
            setText("selectedZoneName", zoneCoordinates[this.dataset.zone].name);
        });
    });

    if (form) {
        form.addEventListener("submit", function (e) {
            e.preventDefault();
            clearError();
            setLoading(true);

            const formData = new FormData(this);
            const searchParams = new URLSearchParams(formData);

            fetch(`/predict?${searchParams.toString()}`)
                .then((res) => res.json().then((body) => ({ ok: res.ok, body })))
                .then(({ ok, body }) => {
                    if (!ok || body.status !== "success") {
                        showError(body.message || "Prediction service unavailable.");
                        return;
                    }
                    updateMetrics(body);
                })
                .catch(() => {
                    showError("Unable to reach prediction service. Please try again.");
                })
                .finally(() => {
                    setLoading(false);
                });
        });
    }

    renderZonesOnMap();
});
