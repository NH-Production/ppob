/**
 * Admin Panel Pulsa/PPOB - Digiflazz
 * Frontend JavaScript
 */

// ==================== STATE ====================
let currentPage = 1;
let currentCategory = '';
let currentBrand = '';
let currentSearch = '';
let currentHistoryStatus = '';
let currentTransactionCategory = ''; // Store category for current transaction
let searchTimeout = null;
let pendingPollingInterval = null; // Polling interval for pending transactions

// ==================== INITIALIZATION ====================
document.addEventListener('DOMContentLoaded', () => {
    // Load initial data
    loadBalance();
    loadCategories();
    loadProducts();
    loadTransactionStats();
    loadRecentTransactions();
    loadSyncStatus();
    loadSettings();

    // Auto-refresh every 30 seconds
    setInterval(() => {
        loadBalance();
        loadTransactionStats();
        loadRecentTransactions();
    }, 30000);

    // Start polling for pending transactions every 5 seconds
    startPendingPolling();
});

// ==================== PENDING TRANSACTION POLLING ====================
function startPendingPolling() {
    // Stop existing polling if any
    if (pendingPollingInterval) {
        clearInterval(pendingPollingInterval);
    }

    // Poll every 5 seconds
    pendingPollingInterval = setInterval(async () => {
        try {
            const result = await apiPost('/api/transactions/check-pending');

            // Silently skip if error or no data
            if (!result.success) return;

            // Only show notifications if something was updated
            if (result.updated && result.updated.length > 0) {
                // Status changed, refresh UI
                loadTransactionStats();
                loadRecentTransactions();
                loadBalance(); // Saldo might have changed

                // Show notification for each update
                result.updated.forEach(update => {
                    const statusEmoji = update.new_status === 'Sukses' ? '✅' :
                        update.new_status === 'Gagal' ? '❌' : '⏳';
                    showToast(`${statusEmoji} Transaksi ${update.ref_id}: ${update.old_status} → ${update.new_status}`,
                        update.new_status === 'Sukses' ? 'success' :
                            update.new_status === 'Gagal' ? 'error' : 'info');
                });
            }
        } catch (error) {
            // Silently ignore polling errors
            console.log('Polling skipped:', error.message || 'No pending transactions');
        }
    }, 5000);
}


function stopPendingPolling() {
    if (pendingPollingInterval) {
        clearInterval(pendingPollingInterval);
        pendingPollingInterval = null;
    }
}


// ==================== API HELPERS ====================
async function apiGet(endpoint) {
    try {
        const response = await fetch(endpoint);
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        showToast('Gagal mengambil data', 'error');
        return { success: false, error: error.message };
    }
}

async function apiPost(endpoint, data = {}) {
    try {
        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        showToast('Gagal mengirim data', 'error');
        return { success: false, error: error.message };
    }
}

// ==================== FORMAT HELPERS ====================
function formatCurrency(amount) {
    return 'Rp ' + new Intl.NumberFormat('id-ID').format(amount);
}

function formatDateTime(isoString) {
    if (!isoString) return '-';
    const date = new Date(isoString);
    return date.toLocaleString('id-ID', {
        day: '2-digit',
        month: '2-digit',
        year: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function formatRelativeTime(isoString) {
    if (!isoString) return '-';
    const date = new Date(isoString);
    const now = new Date();
    const diff = Math.floor((now - date) / 1000);

    if (diff < 60) return 'Baru saja';
    if (diff < 3600) return `${Math.floor(diff / 60)} menit lalu`;
    if (diff < 86400) return `${Math.floor(diff / 3600)} jam lalu`;
    return `${Math.floor(diff / 86400)} hari lalu`;
}

function getStatusClass(status) {
    switch (status?.toLowerCase()) {
        case 'sukses': return 'status-sukses';
        case 'pending': return 'status-pending';
        case 'gagal': return 'status-gagal';
        default: return '';
    }
}

// ==================== BALANCE ====================
async function loadBalance() {
    const result = await apiGet('/api/balance');

    // Always fetch settings for demo_mode status (balance might fail)
    const settingsResult = await apiGet('/api/settings');
    const demoMode = settingsResult.success ? settingsResult.data.demo_mode : true;

    // Update demo badge visibility based on settings (not balance result)
    const demoBadge = document.getElementById('demoBadge');
    if (demoMode) {
        demoBadge.style.display = 'block';
    } else {
        demoBadge.style.display = 'none';
    }

    if (result.success) {
        const data = result.data;
        const balance = data.deposit || 0;
        document.getElementById('balanceAmount').textContent = formatCurrency(balance);
    } else {
        // Show Rp 0 if balance check fails (e.g., real API error)
        document.getElementById('balanceAmount').textContent = formatCurrency(0);
    }
}

// ==================== CATEGORIES & BRANDS ====================
async function loadCategories() {
    const result = await apiGet('/api/products/categories');
    if (result.success) {
        const select = document.getElementById('filterCategory');
        select.innerHTML = '<option value="">Semua Kategori</option>';
        result.data.forEach(category => {
            select.innerHTML += `<option value="${category}">${category}</option>`;
        });
    }
}

async function loadBrands(category = '') {
    const url = category ? `/api/products/brands?category=${encodeURIComponent(category)}` : '/api/products/brands';
    const result = await apiGet(url);
    if (result.success) {
        const select = document.getElementById('filterBrand');
        select.innerHTML = '<option value="">Semua Brand</option>';
        result.data.forEach(brand => {
            select.innerHTML += `<option value="${brand}">${brand}</option>`;
        });
    }
}

function onCategoryChange() {
    const category = document.getElementById('filterCategory').value;
    currentCategory = category;
    currentBrand = '';
    document.getElementById('filterBrand').value = '';
    loadBrands(category);
    loadProducts();
}

function onBrandChange() {
    const brand = document.getElementById('filterBrand').value;
    currentBrand = brand;
    loadProducts();
}

// ==================== PRODUCTS ====================
async function loadProducts(page = 1) {
    currentPage = page;

    const params = new URLSearchParams({
        page: page,
        per_page: 20
    });

    if (currentCategory) params.append('category', currentCategory);
    if (currentBrand) params.append('brand', currentBrand);
    if (currentSearch) params.append('search', currentSearch);

    const grid = document.getElementById('productsGrid');
    grid.innerHTML = `
        <div class="loading-container">
            <div class="loading-spinner"></div>
            <span>Memuat produk...</span>
        </div>
    `;

    const result = await apiGet(`/api/products?${params.toString()}`);

    if (result.success) {
        renderProducts(result.data);
        renderPagination(result.total, result.page, result.per_page, result.total_pages);
        document.getElementById('productsCountLabel').textContent = `${result.total} produk`;
    } else {
        grid.innerHTML = `
            <div class="loading-container">
                <span>Gagal memuat produk</span>
            </div>
        `;
    }
}

function renderProducts(products) {
    const grid = document.getElementById('productsGrid');

    if (products.length === 0) {
        grid.innerHTML = `
            <div class="loading-container">
                <span>Tidak ada produk ditemukan</span>
            </div>
        `;
        return;
    }

    grid.innerHTML = products.map(product => {
        // Check product status - show warning but always allow purchase
        const isSellerIssue = !product.seller_product_status;
        const isBuyerIssue = !product.buyer_product_status;

        // Status badge - warning only, don't block
        let statusBadge = '';
        if (isSellerIssue) {
            statusBadge = '<span class="product-status-badge status-gangguan">⚠️ Gangguan</span>';
        } else if (isBuyerIssue) {
            statusBadge = '<span class="product-status-badge status-gangguan">⚠️ Mungkin Gangguan</span>';
        }

        // Card classes - slight visual warning but fully clickable
        const hasIssue = isSellerIssue || isBuyerIssue;
        const cardClass = hasIssue ? 'product-card product-warning' : 'product-card';

        // ALWAYS allow clicking to buy - no blocking
        const clickHandler = `onclick="openTransactionModal('${product.buyer_sku_code}', '${escapeHtml(product.product_name)}', ${product.price}, '${escapeHtml(product.category)}')"`;

        return `
        <div class="${cardClass}" ${clickHandler}>
            ${statusBadge}
            <div class="product-header">
                <span class="product-category">${escapeHtml(product.category)}</span>
                <span class="product-brand">${escapeHtml(product.brand)}</span>
            </div>
            <h3 class="product-name">${escapeHtml(product.product_name)}</h3>
            <span class="product-sku">SKU: ${escapeHtml(product.buyer_sku_code)}</span>
            <div class="product-footer">
                <span class="product-price">${formatCurrency(product.price)}</span>
                <button class="product-btn">Beli</button>
            </div>
        </div>
    `;
    }).join('');
}

function renderPagination(total, page, perPage, totalPages) {
    const pagination = document.getElementById('pagination');

    if (totalPages <= 1) {
        pagination.innerHTML = '';
        return;
    }

    let html = '';

    // Previous button
    html += `<button class="page-btn" onclick="loadProducts(${page - 1})" ${page === 1 ? 'disabled' : ''}>←</button>`;

    // Page numbers
    const startPage = Math.max(1, page - 2);
    const endPage = Math.min(totalPages, page + 2);

    if (startPage > 1) {
        html += `<button class="page-btn" onclick="loadProducts(1)">1</button>`;
        if (startPage > 2) html += `<span class="page-btn" style="cursor: default;">...</span>`;
    }

    for (let i = startPage; i <= endPage; i++) {
        html += `<button class="page-btn ${i === page ? 'active' : ''}" onclick="loadProducts(${i})">${i}</button>`;
    }

    if (endPage < totalPages) {
        if (endPage < totalPages - 1) html += `<span class="page-btn" style="cursor: default;">...</span>`;
        html += `<button class="page-btn" onclick="loadProducts(${totalPages})">${totalPages}</button>`;
    }

    // Next button
    html += `<button class="page-btn" onclick="loadProducts(${page + 1})" ${page === totalPages ? 'disabled' : ''}>→</button>`;

    pagination.innerHTML = html;
}

function debounceSearch() {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(() => {
        currentSearch = document.getElementById('filterSearch').value;
        loadProducts(1);
    }, 300);
}

function clearFilters() {
    document.getElementById('filterCategory').value = '';
    document.getElementById('filterBrand').value = '';
    document.getElementById('filterSearch').value = '';
    currentCategory = '';
    currentBrand = '';
    currentSearch = '';
    loadBrands();
    loadProducts(1);
}

// ==================== SYNC ====================
async function loadSyncStatus() {
    const result = await apiGet('/api/sync/status');
    if (result.success) {
        const data = result.data;

        // Update product count with status info
        const countText = data.seller_issues > 0
            ? `${data.active_count}/${data.products_count} (${data.seller_issues} gangguan)`
            : data.products_count.toString();
        document.getElementById('productsCount').textContent = countText;

        // Update last sync time - use last_sync_attempt (any sync) with status indicator
        const lastAttempt = data.last_sync_attempt;
        if (lastAttempt) {
            const statusIndicator = lastAttempt.status === 'success' ? '' : ' ⚠️';
            document.getElementById('lastSync').textContent =
                formatRelativeTime(lastAttempt.created_at) + statusIndicator;
        } else {
            document.getElementById('lastSync').textContent = 'Belum pernah';
        }
    }
}

async function syncProducts() {
    const btn = document.getElementById('syncBtn');
    btn.classList.add('syncing');
    btn.disabled = true;

    showToast('Menyinkronkan produk...', 'info');

    const result = await apiPost('/api/products/sync');

    btn.classList.remove('syncing');
    btn.disabled = false;

    if (result.success) {
        showToast(`Berhasil sync ${result.count} produk`, 'success');
        loadProducts(1);
        loadCategories();
        loadBrands(currentCategory);
        loadSyncStatus();
    } else {
        showToast('Gagal menyinkronkan: ' + (result.error || 'Unknown error'), 'error');
    }
}

// ==================== TRANSACTIONS ====================
async function loadTransactionStats() {
    const result = await apiGet('/api/transactions/stats');
    if (result.success) {
        const data = result.data;
        document.getElementById('statTotal').textContent = data.total;
        document.getElementById('statSuccess').textContent = data.success;
        document.getElementById('statPending').textContent = data.pending;
        document.getElementById('statFailed').textContent = data.failed;
    }
}

async function loadRecentTransactions() {
    const result = await apiGet('/api/transactions?per_page=5');
    if (result.success) {
        const list = document.getElementById('historyList');

        if (result.data.length === 0) {
            list.innerHTML = '<div class="history-empty">Belum ada transaksi</div>';
            return;
        }

        list.innerHTML = result.data.map(trx => `
            <div class="history-item">
                <div class="history-item-info">
                    <span class="history-item-product">${escapeHtml(trx.product_name || trx.buyer_sku_code)}</span>
                    <span class="history-item-number">${escapeHtml(trx.customer_no)}</span>
                </div>
                <span class="history-item-status ${getStatusClass(trx.status)}">${trx.status}</span>
            </div>
        `).join('');
    }
}

async function loadHistoryTable(status = '') {
    currentHistoryStatus = status;
    const url = status ? `/api/transactions?status=${status}&per_page=50` : '/api/transactions?per_page=50';
    const result = await apiGet(url);

    const tbody = document.getElementById('historyTableBody');

    if (result.success) {
        if (result.data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="empty">Tidak ada transaksi</td></tr>';
            return;
        }

        tbody.innerHTML = result.data.map(trx => `
            <tr>
                <td>${formatDateTime(trx.created_at)}</td>
                <td>${escapeHtml(trx.product_name || trx.buyer_sku_code)}</td>
                <td>${escapeHtml(trx.customer_no)}</td>
                <td>${formatCurrency(trx.price)}</td>
                <td><span class="history-item-status ${getStatusClass(trx.status)}">${trx.status}</span></td>
                <td>${trx.sn || '-'}</td>
            </tr>
        `).join('');
    } else {
        tbody.innerHTML = '<tr><td colspan="6" class="empty">Gagal memuat data</td></tr>';
    }
}

function filterHistory(status) {
    // Update active button
    document.querySelectorAll('.history-filters .filter-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.status === status);
    });
    loadHistoryTable(status);
}

// ==================== TRANSACTION MODAL ====================
function openTransactionModal(sku, name, price, category = '') {
    document.getElementById('selectedSku').value = sku;
    document.getElementById('previewName').textContent = name;
    document.getElementById('previewPrice').textContent = formatCurrency(price);
    document.getElementById('customerNo').value = '';
    currentTransactionCategory = category; // Store for formatting

    // Dynamic placeholder and hint based on category
    const customerNoInput = document.getElementById('customerNo');
    const formHint = document.querySelector('#transactionForm .form-hint');

    const categoryMap = {
        'Pulsa': {
            label: 'Nomor HP',
            placeholder: '08123456789',
            hint: 'Masukkan nomor HP tujuan. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'Data': {
            label: 'Nomor HP',
            placeholder: '08123456789',
            hint: 'Masukkan nomor HP tujuan. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'PLN': {
            label: 'Nomor Meter / ID Pelanggan',
            placeholder: '123456789012',
            hint: 'Masukkan nomor meter atau ID pelanggan PLN. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'PLN Pascabayar': {
            label: 'Nomor Meter / ID Pelanggan',
            placeholder: '123456789012',
            hint: 'Masukkan nomor meter atau ID pelanggan PLN. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'PLN Nontaglis': {
            label: 'Nomor Meter',
            placeholder: '12345678901',
            hint: 'Masukkan nomor meter PLN. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'PDAM': {
            label: 'Nomor Pelanggan PDAM',
            placeholder: '12345678',
            hint: 'Masukkan nomor pelanggan PDAM. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'Games': {
            label: 'User ID + Zone ID',
            placeholder: '123456789(1234) atau 1234567891234',
            hint: 'Format: UserID(ZoneID) atau digabung. Contoh: 72637116(1234) akan otomatis diformat'
        },
        'Voucher': {
            label: 'Nomor HP / Email',
            placeholder: '08123456789',
            hint: 'Masukkan nomor HP atau email tujuan. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'E-Money': {
            label: 'Nomor HP / Nomor E-Money',
            placeholder: '08123456789',
            hint: 'Masukkan nomor HP terdaftar atau nomor e-money. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'Streaming': {
            label: 'Email / Nomor HP',
            placeholder: 'user@email.com',
            hint: 'Masukkan email atau nomor HP terdaftar. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'TV': {
            label: 'Nomor Pelanggan',
            placeholder: '1234567890',
            hint: 'Masukkan nomor pelanggan TV. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'TV Pascabayar': {
            label: 'Nomor Pelanggan',
            placeholder: '1234567890',
            hint: 'Masukkan nomor pelanggan TV. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'Internet Pascabayar': {
            label: 'Nomor Pelanggan',
            placeholder: '1234567890',
            hint: 'Masukkan nomor pelanggan internet. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'HP Pascabayar': {
            label: 'Nomor HP',
            placeholder: '08123456789',
            hint: 'Masukkan nomor HP pascabayar. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'BPJS Kesehatan': {
            label: 'Nomor Virtual Account',
            placeholder: '1234567890123',
            hint: 'Masukkan nomor virtual account BPJS Kesehatan. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'BPJS Ketenagakerjaan': {
            label: 'Nomor Virtual Account',
            placeholder: '1234567890123',
            hint: 'Masukkan nomor virtual account BPJS Ketenagakerjaan. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'Multifinance': {
            label: 'Nomor Kontrak',
            placeholder: '1234567890',
            hint: 'Masukkan nomor kontrak atau virtual account. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'PBB': {
            label: 'NOP (Nomor Objek Pajak)',
            placeholder: '12.34.567.890.123-4567.8',
            hint: 'Masukkan NOP (Nomor Objek Pajak). Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'Gas': {
            label: 'Nomor Pelanggan',
            placeholder: '12345678',
            hint: 'Masukkan nomor pelanggan gas. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'Gas Negara': {
            label: 'Nomor Pelanggan',
            placeholder: '12345678',
            hint: 'Masukkan nomor pelanggan gas negara. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        },
        'eSIM': {
            label: 'Nomor HP',
            placeholder: '08123456789',
            hint: 'Masukkan nomor HP untuk aktivasi eSIM. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
        }
    };

    // Set default
    let config = {
        label: 'Nomor Tujuan',
        placeholder: '08123456789',
        hint: 'Masukkan nomor tujuan. Test: akhiri dengan 0 (sukses), 2 (gagal), 3 (pending)'
    };

    // Override if category matches
    if (category && categoryMap[category]) {
        config = categoryMap[category];
    }

    // Update label
    const label = document.querySelector('label[for="customerNo"]');
    if (label) {
        label.textContent = config.label;
    }

    // Update input placeholder
    customerNoInput.placeholder = config.placeholder;

    // Update hint text
    if (formHint) {
        formHint.textContent = config.hint;
    }

    // Reset inquiry state
    resetInquiryState();

    openModal('transactionModal');
    setTimeout(() => customerNoInput.focus(), 100);
}

// ==================== INQUIRY SYSTEM ====================
let inquiryTimeout = null;
let lastInquiryCustomerNo = '';
let inquiryResult = null;

function resetInquiryState() {
    // Clear previous inquiry
    lastInquiryCustomerNo = '';
    inquiryResult = null;

    // Hide all inquiry sections
    document.getElementById('inquiryResult').style.display = 'none';
    document.getElementById('inquiryLoading').style.display = 'none';
    document.getElementById('inquirySuccess').style.display = 'none';
    document.getElementById('inquiryError').style.display = 'none';
    document.getElementById('inquiryWarning').style.display = 'none';
    document.getElementById('billConfirmation').style.display = 'none';
    document.getElementById('confirmGroup').style.display = 'none';

    // Reset checkbox and disable button
    document.getElementById('confirmCheckbox').checked = false;
    document.getElementById('submitBtn').disabled = true;

    // Clear timeout
    if (inquiryTimeout) {
        clearTimeout(inquiryTimeout);
        inquiryTimeout = null;
    }
}

function onCustomerNoInput() {
    const customerNo = document.getElementById('customerNo').value.trim();

    // Clear previous timeout
    if (inquiryTimeout) {
        clearTimeout(inquiryTimeout);
    }

    // Reset if input cleared
    if (!customerNo) {
        resetInquiryState();
        return;
    }

    // Format customer_no
    const formattedNo = formatCustomerNo(customerNo, currentTransactionCategory);

    // Skip if same as last inquiry
    if (formattedNo === lastInquiryCustomerNo) {
        return;
    }

    // Debounce - wait 800ms after user stops typing
    inquiryTimeout = setTimeout(() => {
        if (formattedNo.length >= 5) { // Minimum length for inquiry
            performInquiry(formattedNo);
        }
    }, 800);
}

async function performInquiry(customerNo) {
    const sku = document.getElementById('selectedSku').value;

    // Show loading
    document.getElementById('inquiryResult').style.display = 'block';
    document.getElementById('inquiryLoading').style.display = 'flex';
    document.getElementById('inquirySuccess').style.display = 'none';
    document.getElementById('inquiryError').style.display = 'none';
    document.getElementById('inquiryWarning').style.display = 'none';
    document.getElementById('billConfirmation').style.display = 'none';
    document.getElementById('confirmGroup').style.display = 'none';
    document.getElementById('submitBtn').disabled = true;

    try {
        const result = await apiPost('/api/inquiry', {
            buyer_sku_code: sku,
            customer_no: customerNo,
            category: currentTransactionCategory
        });

        lastInquiryCustomerNo = customerNo;
        inquiryResult = result;

        document.getElementById('inquiryLoading').style.display = 'none';

        if (result.success && result.data) {
            const data = result.data;

            // Check inquiry_supported FIRST before checking success
            if (!data.inquiry_supported) {
                // RC 99: Inquiry not supported for this category
                document.getElementById('inquiryWarning').style.display = 'flex';
                // Still allow transaction with manual confirmation
                document.getElementById('confirmGroup').style.display = 'block';

            } else if (data.success) {
                // RC 00: Inquiry success
                document.getElementById('inquirySuccess').style.display = 'flex';
                document.getElementById('inquiryName').textContent = data.customer_name || '-';

                // Build extra info based on category
                let extraInfo = '';
                if (data.category === 'Games' && data.zone_id) {
                    extraInfo = `User ID: ${data.user_id || customerNo.slice(0, -4)} | Zone: ${data.zone_id}`;
                } else if (data.category === 'PLN' && data.segment) {
                    extraInfo = `Segmen: ${data.segment}`;
                } else if (data.periode) {
                    extraInfo = `Periode: ${data.periode}`;
                }
                document.getElementById('inquiryExtra').textContent = extraInfo;

                // Show bill confirmation for pascabayar categories
                if (data.tagihan && data.tagihan > 0) {
                    document.getElementById('billConfirmation').style.display = 'block';
                    document.getElementById('billName').textContent = data.customer_name || '-';
                    document.getElementById('billAmount').textContent = formatCurrency(data.tagihan);

                    if (data.periode) {
                        document.getElementById('billPeriodRow').style.display = 'flex';
                        document.getElementById('billPeriod').textContent = data.periode;
                    } else {
                        document.getElementById('billPeriodRow').style.display = 'none';
                    }
                }

                // Show confirmation checkbox
                document.getElementById('confirmGroup').style.display = 'block';

            } else {
                // RC 02: ID not found or other error
                document.getElementById('inquiryError').style.display = 'flex';
                document.getElementById('inquiryMessage').textContent = data.message || 'ID Pelanggan tidak ditemukan';
                // Keep button disabled
            }
        } else {
            // API error
            document.getElementById('inquiryError').style.display = 'flex';
            document.getElementById('inquiryMessage').textContent = result.error || 'Gagal melakukan inquiry';
        }

    } catch (error) {
        document.getElementById('inquiryLoading').style.display = 'none';
        document.getElementById('inquiryError').style.display = 'flex';
        document.getElementById('inquiryMessage').textContent = 'Terjadi kesalahan jaringan';
        console.error('Inquiry error:', error);
    }
}

function onConfirmChange() {
    const isChecked = document.getElementById('confirmCheckbox').checked;
    document.getElementById('submitBtn').disabled = !isChecked;
}

function toggleSkipValidation() {
    const skipCheckbox = document.getElementById('skipValidation');
    const submitBtn = document.getElementById('submitBtn');

    if (skipCheckbox && skipCheckbox.checked) {
        // Enable submit button when skip validation is checked
        submitBtn.disabled = false;
        // Show confirmation group
        document.getElementById('confirmGroup').style.display = 'block';
        document.getElementById('confirmCheckbox').checked = true;
    } else {
        // Disable if unchecked
        submitBtn.disabled = true;
        document.getElementById('confirmGroup').style.display = 'none';
        document.getElementById('confirmCheckbox').checked = false;
    }
}

async function submitTransaction(event) {
    event.preventDefault();

    const btn = document.getElementById('submitBtn');
    const sku = document.getElementById('selectedSku').value;
    let customerNo = document.getElementById('customerNo').value.trim();

    if (!customerNo) {
        showToast('Masukkan nomor tujuan', 'warning');
        return;
    }

    // Auto-format customer_no based on category
    customerNo = formatCustomerNo(customerNo, currentTransactionCategory);

    btn.disabled = true;
    btn.innerHTML = '<span class="loading-spinner" style="width: 20px; height: 20px;"></span>';

    const result = await apiPost('/api/transactions', {
        buyer_sku_code: sku,
        customer_no: customerNo
    });

    btn.disabled = false;
    btn.innerHTML = '<span>Proses Transaksi</span>';

    closeModal('transactionModal');

    if (result.success) {
        const data = result.data;
        showTransactionResult(data);
        loadTransactionStats();
        loadRecentTransactions();
        loadBalance();
    } else {
        showToast('Transaksi gagal: ' + (result.error || 'Unknown error'), 'error');
    }
}

function showTransactionResult(data) {
    const statusIcons = {
        'Sukses': '✅',
        'Pending': '⏳',
        'Gagal': '❌'
    };

    const statusTitles = {
        'Sukses': 'Transaksi Berhasil!',
        'Pending': 'Transaksi Diproses',
        'Gagal': 'Transaksi Gagal'
    };

    document.getElementById('resultIcon').textContent = statusIcons[data.status] || '❓';
    document.getElementById('resultTitle').textContent = statusTitles[data.status] || data.status;
    document.getElementById('resultMessage').textContent = data.message || '';

    let detailsHtml = `
        <p><span>Ref ID</span><strong>${data.ref_id}</strong></p>
        <p><span>Produk</span><strong>${escapeHtml(data.product_name || data.buyer_sku_code)}</strong></p>
        <p><span>Nomor</span><strong>${escapeHtml(data.customer_no)}</strong></p>
        <p><span>Harga</span><strong>${formatCurrency(data.price)}</strong></p>
    `;

    if (data.sn) {
        detailsHtml += `<p><span>SN</span><strong>${data.sn}</strong></p>`;
    }

    document.getElementById('resultDetails').innerHTML = detailsHtml;
    openModal('resultModal');
}

// ==================== SETTINGS ====================
async function loadSettings() {
    const result = await apiGet('/api/settings');
    if (result.success) {
        document.getElementById('settingsDemoMode').checked = result.data.demo_mode;
        document.getElementById('settingsUsername').value = result.data.digiflazz_username || '';
    }
}

async function saveSettings(event) {
    event.preventDefault();

    const data = {
        demo_mode: document.getElementById('settingsDemoMode').checked,
        digiflazz_username: document.getElementById('settingsUsername').value
    };

    const apiKey = document.getElementById('settingsApiKey').value;
    if (apiKey) {
        data.digiflazz_api_key = apiKey;
    }

    const result = await apiPost('/api/settings', data);

    if (result.success) {
        showToast('Pengaturan berhasil disimpan', 'success');
        closeModal('settingsModal');
        loadBalance();

        // Refresh products if mode changed
        syncProducts();
    } else {
        showToast('Gagal menyimpan pengaturan', 'error');
    }
}

function openSettingsModal() {
    loadSettings();
    openModal('settingsModal');
}

// ==================== MODAL HELPERS ====================
function openModal(modalId) {
    document.getElementById(modalId).classList.add('active');
    document.body.style.overflow = 'hidden';

    if (modalId === 'historyModal') {
        loadHistoryTable(currentHistoryStatus);
    }
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
    document.body.style.overflow = '';
}

function openHistoryModal() {
    openModal('historyModal');
}

// Close modal on Escape key
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        document.querySelectorAll('.modal.active').forEach(modal => {
            modal.classList.remove('active');
        });
        document.body.style.overflow = '';
    }
});

// ==================== TOAST NOTIFICATIONS ====================
function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const icons = {
        success: '✅',
        error: '❌',
        warning: '⚠️',
        info: 'ℹ️'
    };

    toast.innerHTML = `
        <span class="toast-icon">${icons[type] || icons.info}</span>
        <span class="toast-message">${escapeHtml(message)}</span>
    `;

    container.appendChild(toast);

    // Auto remove after 4 seconds
    setTimeout(() => {
        toast.classList.add('toast-out');
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// ==================== UTILITY ====================

/**
 * Format customer_no based on product category
 * Cleans up input by removing unwanted characters
 */
function formatCustomerNo(input, category) {
    if (!input) return input;

    // For Games category - clean up ID format
    // Converts "72637116(1234)" or "72637116 (1234)" to "726371161234"
    if (category === 'Games') {
        // Remove all non-numeric characters (spaces, parentheses, dashes, etc.)
        return input.replace(/[^0-9]/g, '');
    }

    // For PLN - only numbers allowed
    if (category === 'PLN' || category === 'PLN Pascabayar' || category === 'PLN Nontaglis') {
        return input.replace(/[^0-9]/g, '');
    }

    // For phone-related categories - clean but keep leading zeros
    if (['Pulsa', 'Data', 'HP Pascabayar', 'E-Money'].includes(category)) {
        // Remove spaces and dashes, but keep the number format
        return input.replace(/[\s\-]/g, '');
    }

    // For other categories - just trim whitespace
    return input.trim();
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
