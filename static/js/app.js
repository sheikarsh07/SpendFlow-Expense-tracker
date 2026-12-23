/**
 * SpendFlow — Expense Tracker Frontend JavaScript
 * Handles icons, responsive navigation, modals, toast notifications,
 * Chart.js visualizations, live form preview, and client-side validation.
 */

(function () {
    "use strict";

    // Helper: Format number in Indian Rupees (e.g. ₹1,25,450 or ₹1,250.50)
    const inrFormatter = new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        minimumFractionDigits: 0,
        maximumFractionDigits: 2,
    });

    function formatINR(value) {
        const num = Number(value);
        if (!Number.isFinite(num)) return "₹0";
        return inrFormatter.format(num);
    }

    function formatPrettyDate(isoDate) {
        if (!isoDate || !/^\d{4}-\d{2}-\d{2}$/.test(isoDate)) return isoDate || "—";
        const [year, month, day] = isoDate.split("-").map(Number);
        const dt = new Date(year, month - 1, day);
        return dt.toLocaleDateString("en-IN", {
            day: "2-digit",
            month: "short",
            year: "numeric",
        });
    }

    function refreshIcons() {
        if (window.lucide && typeof window.lucide.createIcons === "function") {
            window.lucide.createIcons();
        }
    }

    // -----------------------------------------------------------------------
    // Toast Notifications
    // -----------------------------------------------------------------------
    function showToast(message, type = "success") {
        const container = document.getElementById("toastContainer");
        if (!container) return;

        const toast = document.createElement("div");
        toast.className = `toast toast-${type === "error" ? "error" : "success"}`;
        toast.setAttribute("role", "alert");

        const iconName = type === "error" ? "alert-circle" : "check-circle-2";
        const iconSpan = document.createElement("span");
        iconSpan.className = "toast-icon";
        iconSpan.innerHTML = `<i data-lucide="${iconName}"></i>`;

        const msgSpan = document.createElement("span");
        msgSpan.className = "toast-message";
        msgSpan.textContent = message;

        const closeBtn = document.createElement("button");
        closeBtn.type = "button";
        closeBtn.className = "toast-close";
        closeBtn.setAttribute("aria-label", "Dismiss notification");
        closeBtn.innerHTML = `<i data-lucide="x"></i>`;

        toast.append(iconSpan, msgSpan, closeBtn);
        container.appendChild(toast);
        refreshIcons();

        const dismiss = () => {
            if (toast.classList.contains("hiding")) return;
            toast.classList.add("hiding");
            setTimeout(() => toast.remove(), 260);
        };

        closeBtn.addEventListener("click", dismiss);
        setTimeout(dismiss, 4200);
    }

    function initExistingToasts() {
        document.querySelectorAll(".toast").forEach((toast) => {
            const closeBtn = toast.querySelector(".toast-close");
            const dismiss = () => {
                if (toast.classList.contains("hiding")) return;
                toast.classList.add("hiding");
                setTimeout(() => toast.remove(), 260);
            };
            if (closeBtn) closeBtn.addEventListener("click", dismiss);
            setTimeout(dismiss, 4200);
        });
    }

    // -----------------------------------------------------------------------
    // Mobile Sidebar Navigation
    // -----------------------------------------------------------------------
    function initSidebar() {
        const sidebar = document.getElementById("sidebar");
        const backdrop = document.getElementById("sidebarBackdrop");
        const menuBtn = document.getElementById("menuBtn");
        const closeBtn = document.getElementById("sidebarCloseBtn");

        if (!sidebar || !backdrop) return;

        const open = () => {
            sidebar.classList.add("open");
            backdrop.classList.add("open");
            document.body.style.overflow = "hidden";
        };
        const close = () => {
            sidebar.classList.remove("open");
            backdrop.classList.remove("open");
            document.body.style.overflow = "";
        };

        if (menuBtn) menuBtn.addEventListener("click", open);
        if (closeBtn) closeBtn.addEventListener("click", close);
        backdrop.addEventListener("click", close);
        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape" && sidebar.classList.contains("open")) {
                close();
            }
        });
    }

    // -----------------------------------------------------------------------
    // Modal Helpers
    // -----------------------------------------------------------------------
    function openModal(modalId) {
        const modal = document.getElementById(modalId);
        if (!modal) return;
        modal.classList.add("open");
        modal.setAttribute("aria-hidden", "false");
        document.body.style.overflow = "hidden";
    }

    function closeModal(modalId) {
        const modal = document.getElementById(modalId);
        if (!modal) return;
        modal.classList.remove("open");
        modal.setAttribute("aria-hidden", "true");
        document.body.style.overflow = "";
    }

    function initModals() {
        // Close buttons
        document.querySelectorAll("[data-close-modal]").forEach((btn) => {
            btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
        });

        // Click outside modal card
        document.querySelectorAll(".modal-overlay").forEach((overlay) => {
            overlay.addEventListener("click", (e) => {
                if (e.target === overlay) closeModal(overlay.id);
            });
        });

        // Escape key closes any open modal
        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape") {
                document.querySelectorAll(".modal-overlay.open").forEach((overlay) => {
                    closeModal(overlay.id);
                });
            }
        });

        // Edit Budget Modal trigger on Dashboard
        const budgetBtn = document.getElementById("openBudgetModalBtn");
        if (budgetBtn) {
            budgetBtn.addEventListener("click", () => {
                openModal("budgetModal");
                setTimeout(() => {
                    const input = document.getElementById("monthlyBudgetInput");
                    if (input) input.focus();
                }, 100);
            });
        }
    }

    // -----------------------------------------------------------------------
    // Edit & Delete Transaction Actions (Event Delegation)
    // -----------------------------------------------------------------------
    function initTransactionActions() {
        const editForm = document.getElementById("editExpenseForm");
        const editAlert = document.getElementById("editFormAlert");
        const deleteForm = document.getElementById("deleteExpenseForm");

        document.addEventListener("click", async (e) => {
            const editBtn = e.target.closest("[data-edit-id]");
            if (editBtn && editForm) {
                const id = editBtn.dataset.editId;
                try {
                    const res = await fetch(`/api/expenses/${encodeURIComponent(id)}`);
                    if (!res.ok) throw new Error("Unable to load transaction.");
                    const tx = await res.json();

                    editForm.action = `/edit/${encodeURIComponent(tx.id)}`;
                    document.getElementById("editTitle").value = tx.title || "";
                    document.getElementById("editAmount").value = tx.amount ?? "";
                    document.getElementById("editDate").value = tx.date || "";
                    document.getElementById("editCategory").value = tx.category || "Food";
                    document.getElementById("editPayment").value = tx.payment_method || "UPI";
                    document.getElementById("editNotes").value = tx.notes || "";
                    if (editAlert) {
                        editAlert.hidden = true;
                        editAlert.textContent = "";
                    }
                    openModal("editModal");
                } catch (err) {
                    showToast("Could not load expense details. Please try again.", "error");
                }
                return;
            }

            const deleteBtn = e.target.closest("[data-delete-id]");
            if (deleteBtn && deleteForm) {
                const id = deleteBtn.dataset.deleteId;
                const title = deleteBtn.dataset.deleteTitle || "this expense";
                const amount = deleteBtn.dataset.deleteAmount || "₹0";

                deleteForm.action = `/delete/${encodeURIComponent(id)}`;
                document.getElementById("deleteExpenseName").textContent = `"${title}"`;
                document.getElementById("deleteExpenseAmount").textContent = amount;
                openModal("deleteModal");
            }
        });

        // Client-side validation for Edit modal
        if (editForm) {
            editForm.addEventListener("submit", (e) => {
                const title = document.getElementById("editTitle").value.trim();
                const amount = parseFloat(document.getElementById("editAmount").value);
                const dateVal = document.getElementById("editDate").value;

                let errorMsg = "";
                if (title.length < 2) {
                    errorMsg = "Please enter an expense title (at least 2 characters).";
                } else if (!Number.isFinite(amount) || amount <= 0) {
                    errorMsg = "Amount must be greater than ₹0.";
                } else if (!dateVal) {
                    errorMsg = "Please select a valid date.";
                }

                if (errorMsg) {
                    e.preventDefault();
                    if (editAlert) {
                        editAlert.textContent = errorMsg;
                        editAlert.hidden = false;
                    }
                }
            });
        }
    }

    // -----------------------------------------------------------------------
    // Dashboard Charts (Chart.js)
    // -----------------------------------------------------------------------
    function initDashboardCharts() {
        const dataEl = document.getElementById("initialChartData");
        if (!dataEl || typeof window.Chart === "undefined") return;

        let chartData;
        try {
            chartData = JSON.parse(dataEl.textContent);
        } catch {
            return;
        }

        Chart.defaults.font.family = '"Inter", -apple-system, BlinkMacSystemFont, sans-serif';
        Chart.defaults.color = "#64748b";

        // 1. Monthly Spending Bar Chart
        const barCanvas = document.getElementById("monthlyBarChart");
        const barEmpty = document.getElementById("monthlyChartEmpty");

        if (barCanvas) {
            const values = chartData.monthly.values || [];
            const hasMonthlyData = values.some((v) => v > 0);

            if (!hasMonthlyData) {
                barCanvas.style.display = "none";
                if (barEmpty) barEmpty.hidden = false;
            } else {
                const currentKey = chartData.monthly.current_month_key;
                const barColors = chartData.monthly.keys.map((key) =>
                    key === currentKey ? "#2563eb" : "#cbd5e1"
                );
                const hoverColors = chartData.monthly.keys.map((key) =>
                    key === currentKey ? "#1d4ed8" : "#94a3b8"
                );

                new Chart(barCanvas, {
                    type: "bar",
                    data: {
                        labels: chartData.monthly.labels,
                        datasets: [
                            {
                                label: "Monthly Expenses",
                                data: values,
                                backgroundColor: barColors,
                                hoverBackgroundColor: hoverColors,
                                borderRadius: { topLeft: 8, topRight: 8, bottomLeft: 0, bottomRight: 0 },
                                borderSkipped: "bottom",
                                maxBarThickness: 48,
                            },
                        ],
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false },
                            tooltip: {
                                backgroundColor: "#0f172a",
                                titleColor: "#e2e8f0",
                                bodyColor: "#ffffff",
                                padding: 12,
                                cornerRadius: 10,
                                displayColors: false,
                                callbacks: {
                                    label: (ctx) => `Spent: ${formatINR(ctx.parsed.y)}`,
                                },
                            },
                        },
                        scales: {
                            x: {
                                grid: { display: false },
                                border: { display: false },
                                ticks: { font: { weight: 500, size: 12 } },
                            },
                            y: {
                                beginAtZero: true,
                                border: { display: false },
                                grid: { color: "#eef2f6" },
                                ticks: {
                                    callback: (val) => {
                                        if (val >= 1000) {
                                            return `₹${(val / 1000).toFixed(val % 1000 === 0 ? 0 : 1)}k`;
                                        }
                                        return `₹${val}`;
                                    },
                                },
                            },
                        },
                    },
                });
            }
        }

        // 2. Category-wise Doughnut Chart
        const doughnutCanvas = document.getElementById("categoryDoughnutChart");
        const doughnutEmpty = document.getElementById("categoryChartEmpty");
        const doughnutCenter = document.getElementById("doughnutCenter");
        const doughnutTotalText = document.getElementById("doughnutTotalText");
        const legendList = document.getElementById("categoryLegend");
        const chartSubtitle = document.getElementById("categoryChartSubtitle");

        let doughnutChart = null;

        function renderCategoryChart(catData) {
            const labels = catData.labels || [];
            const values = catData.values || [];
            const colors = catData.colors || [];
            const total = catData.total || 0;

            if (doughnutTotalText) {
                doughnutTotalText.textContent = formatINR(total);
            }

            if (legendList) {
                legendList.innerHTML = "";
                labels.forEach((label, idx) => {
                    const amt = values[idx];
                    const pct = total > 0 ? Math.round((amt / total) * 100) : 0;

                    const li = document.createElement("li");
                    li.className = "legend-item";
                    li.innerHTML = `
                        <span class="legend-left">
                            <span class="legend-dot" style="background:${colors[idx]}"></span>
                            <span class="legend-name">${label}</span>
                        </span>
                        <span class="legend-right">
                            <span class="legend-amount">${formatINR(amt)}</span>
                            <span class="legend-pct">${pct}%</span>
                        </span>
                    `;
                    legendList.appendChild(li);
                });
            }

            if (!doughnutCanvas) return;

            if (values.length === 0 || total <= 0) {
                doughnutCanvas.style.display = "none";
                if (doughnutCenter) doughnutCenter.style.display = "none";
                if (doughnutEmpty) doughnutEmpty.hidden = false;
                if (doughnutChart) {
                    doughnutChart.destroy();
                    doughnutChart = null;
                }
                return;
            }

            doughnutCanvas.style.display = "block";
            if (doughnutCenter) doughnutCenter.style.display = "flex";
            if (doughnutEmpty) doughnutEmpty.hidden = true;

            if (doughnutChart) {
                doughnutChart.data.labels = labels;
                doughnutChart.data.datasets[0].data = values;
                doughnutChart.data.datasets[0].backgroundColor = colors;
                doughnutChart.update();
                return;
            }

            doughnutChart = new Chart(doughnutCanvas, {
                type: "doughnut",
                data: {
                    labels,
                    datasets: [
                        {
                            data: values,
                            backgroundColor: colors,
                            borderColor: "#ffffff",
                            borderWidth: 2,
                            hoverOffset: 6,
                        },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "68%",
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            backgroundColor: "#0f172a",
                            padding: 11,
                            cornerRadius: 10,
                            callbacks: {
                                label: (ctx) => {
                                    const sum = ctx.dataset.data.reduce((a, b) => a + b, 0);
                                    const pct = sum > 0 ? ((ctx.parsed / sum) * 100).toFixed(1) : "0.0";
                                    return ` ${ctx.label}: ${formatINR(ctx.parsed)} (${pct}%)`;
                                },
                            },
                        },
                    },
                },
            });
        }

        renderCategoryChart(chartData.categories);

        // Toggle between "This Month" and "All Time"
        document.querySelectorAll("[data-chart-scope]").forEach((btn) => {
            btn.addEventListener("click", async () => {
                const scope = btn.dataset.chartScope;
                document.querySelectorAll("[data-chart-scope]").forEach((b) =>
                    b.classList.toggle("active", b === btn)
                );
                if (chartSubtitle) {
                    chartSubtitle.textContent =
                        scope === "month" ? "Spending share this month" : "Spending share all time";
                }
                try {
                    const res = await fetch(`/api/dashboard-charts?scope=${encodeURIComponent(scope)}`);
                    if (!res.ok) throw new Error("Chart fetch failed");
                    const fresh = await res.json();
                    renderCategoryChart(fresh.categories);
                } catch {
                    showToast("Unable to refresh category chart.", "error");
                }
            });
        });
    }

    // -----------------------------------------------------------------------
    // Add / Edit Expense Page: Pickers, Live Preview & Validation
    // -----------------------------------------------------------------------
    function initExpenseFormPage() {
        const form = document.getElementById("expenseForm");
        if (!form) return;

        const titleInput = document.getElementById("title");
        const amountInput = document.getElementById("amount");
        const dateInput = document.getElementById("date");
        const categoryInput = document.getElementById("category");
        const notesInput = document.getElementById("notes");
        const notesCounter = document.getElementById("notesCounter");
        const pageAlert = document.getElementById("pageFormAlert");

        const categoryMeta = (window.APP_CONFIG && window.APP_CONFIG.categoryMeta) || {};

        function getSelectedPayment() {
            const checked = form.querySelector('input[name="payment_method"]:checked');
            return checked ? checked.value : "UPI";
        }

        function updatePreview() {
            const titleVal = titleInput.value.trim() || "Expense Title";
            const amountVal = parseFloat(amountInput.value);
            const dateVal = dateInput.value;
            const catVal = categoryInput.value || "Food";
            const payVal = getSelectedPayment();
            const notesVal = notesInput.value.trim();

            document.getElementById("previewTitle").textContent = titleVal;
            document.getElementById("previewMeta").textContent = `${catVal} • ${payVal}`;
            document.getElementById("previewAmount").textContent =
                Number.isFinite(amountVal) && amountVal > 0 ? `-${formatINR(amountVal)}` : "-₹0";
            document.getElementById("previewDate").textContent = formatPrettyDate(dateVal);
            document.getElementById("previewCategory").textContent = catVal;
            document.getElementById("previewPayment").textContent = payVal;
            document.getElementById("previewNotes").textContent = notesVal || "No notes added.";

            const meta = categoryMeta[catVal] || categoryMeta.Others;
            const iconWrap = document.getElementById("previewIconWrap");
            if (meta && iconWrap) {
                iconWrap.style.background = meta.bg;
                iconWrap.style.color = meta.text;
                iconWrap.innerHTML = `<i data-lucide="${meta.icon}"></i>`;
                refreshIcons();
            }

            if (notesCounter) {
                notesCounter.textContent = `${notesInput.value.length}/300`;
            }
        }

        // Category chip picker
        form.querySelectorAll("[data-category-choice]").forEach((chip) => {
            chip.addEventListener("click", () => {
                const chosen = chip.dataset.categoryChoice;
                categoryInput.value = chosen;
                form.querySelectorAll("[data-category-choice]").forEach((c) => {
                    const isSelected = c === chip;
                    c.classList.toggle("selected", isSelected);
                    c.setAttribute("aria-checked", String(isSelected));
                });
                updatePreview();
            });
        });

        // Payment method radio cards
        form.querySelectorAll('.payment-radio input[type="radio"]').forEach((radio) => {
            radio.addEventListener("change", () => {
                form.querySelectorAll(".payment-radio").forEach((lbl) => {
                    const input = lbl.querySelector("input");
                    lbl.classList.toggle("selected", input && input.checked);
                });
                updatePreview();
            });
        });

        [titleInput, amountInput, dateInput, notesInput].forEach((el) => {
            if (el) el.addEventListener("input", updatePreview);
        });

        // Clear error highlights on input
        [titleInput, amountInput, dateInput].forEach((el) => {
            if (el) {
                el.addEventListener("input", () => {
                    el.classList.remove("is-invalid");
                });
            }
        });

        // Client-side validation on submit
        form.addEventListener("submit", (e) => {
            const errors = [];
            document.getElementById("titleError").textContent = "";
            document.getElementById("amountError").textContent = "";
            document.getElementById("dateError").textContent = "";

            const title = titleInput.value.trim();
            const amount = parseFloat(amountInput.value);
            const dateVal = dateInput.value;

            if (title.length < 2) {
                document.getElementById("titleError").textContent =
                    "Title must be at least 2 characters.";
                titleInput.classList.add("is-invalid");
                errors.push("Invalid title");
            }
            if (!Number.isFinite(amount) || amount <= 0) {
                document.getElementById("amountError").textContent =
                    "Amount must be greater than ₹0.";
                amountInput.classList.add("is-invalid");
                errors.push("Invalid amount");
            }
            if (!dateVal) {
                document.getElementById("dateError").textContent = "Please choose a valid date.";
                dateInput.classList.add("is-invalid");
                errors.push("Invalid date");
            }

            if (errors.length > 0) {
                e.preventDefault();
                if (pageAlert) {
                    pageAlert.textContent = "Please fix the highlighted fields before submitting.";
                    pageAlert.hidden = false;
                }
            }
        });

        updatePreview();
    }

    // -----------------------------------------------------------------------
    // Initialize everything on DOM ready
    // -----------------------------------------------------------------------
    document.addEventListener("DOMContentLoaded", () => {
        refreshIcons();
        initExistingToasts();
        initSidebar();
        initModals();
        initTransactionActions();
        initDashboardCharts();
        initExpenseFormPage();
    });
})();
