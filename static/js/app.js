document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".notification-item").forEach((item) => {
        item.addEventListener("click", function () {
            this.classList.add("is-read");
        });
    });

    document.querySelectorAll("[data-save-prediction]").forEach((button) => {
        button.addEventListener("click", function () {
            this.classList.toggle("is-saved");
            this.innerHTML = this.classList.contains("is-saved")
                ? '<i class="bi bi-bookmark-fill"></i> Saved'
                : '<i class="bi bi-bookmark"></i> Save';
        });
    });

    const exportButton = document.getElementById("exportReportButton");
    const reportTable = document.getElementById("reportsTable");
    if (exportButton && reportTable) {
        exportButton.addEventListener("click", function () {
            const rows = Array.from(reportTable.querySelectorAll("tr"));
            const csv = rows.map((row) => {
                return Array.from(row.children)
                    .map((cell) => `"${cell.textContent.trim().replaceAll('"', '""')}"`)
                    .join(",");
            }).join("\n");
            const blob = new Blob([csv], { type: "text/csv" });
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = "ride-demand-report.csv";
            link.click();
            URL.revokeObjectURL(url);
        });
    }
});
