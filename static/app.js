// ===========================================================================
// MATHFEST MANAGEMENT — Strawberry Matcha Aesthetic SPA Client (Fetch API)
// ===========================================================================

const state = {
    activeTab: 'dashboard',
    globalPeriode: '',
    searchText: '',
    tableFilter: '',
    page: 1,
    perPage: 8,
    editId: null,
    editRow: null,
    options: { periode: [], lomba: [], tim: [], ruangan: [], juri: [], kriteria: [] },
    rows: [],
    pendingDelete: null,
    arsipPeriode: '',
    sidebarCollapsed: localStorage.getItem('mf_sidebar_collapsed') === '1',
    expandedGroups: {
        kelola: localStorage.getItem('mf_grp_kelola') !== '0',
        hasil: localStorage.getItem('mf_grp_hasil') !== '0',
    },
};

// ---------------------------------------------------------------------------
// Consistent Inline SVG Icons (stroke 1.8)
// ---------------------------------------------------------------------------
const ICONS = {
    dashboard: `<path stroke-linecap="round" stroke-linejoin="round" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"/>`,
    periode: `<path stroke-linecap="round" stroke-linejoin="round" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"/>`,
    lomba: `<path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4M7.835 4.697a3.42 3.42 0 001.946-.806 3.42 3.42 0 014.438 0 3.42 3.42 0 001.946.806 3.42 3.42 0 013.138 3.138 3.42 3.42 0 00.806 1.946 3.42 3.42 0 010 4.438 3.42 3.42 0 00-.806 1.946 3.42 3.42 0 01-3.138 3.138 3.42 3.42 0 00-1.946.806 3.42 3.42 0 01-4.438 0 3.42 3.42 0 00-1.946-.806 3.42 3.42 0 01-3.138-3.138 3.42 3.42 0 00-.806-1.946 3.42 3.42 0 010-4.438 3.42 3.42 0 00.806-1.946 3.42 3.42 0 013.138-3.138z"/>`,
    tim: `<path stroke-linecap="round" stroke-linejoin="round" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z"/>`,
    anggota: `<path stroke-linecap="round" stroke-linejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"/>`,
    pendaftaran: `<path stroke-linecap="round" stroke-linejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"/>`,
    jadwal: `<path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/>`,
    juri: `<path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/>`,
    kriteria: `<path stroke-linecap="round" stroke-linejoin="round" d="M4 6h16M4 10h16M4 14h10M4 18h6"/>`,
    penilaian: `<path stroke-linecap="round" stroke-linejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/>`,
    'rekap-pendaftaran': `<path stroke-linecap="round" stroke-linejoin="round" d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>`,
    'rekap-penilaian': `<path stroke-linecap="round" stroke-linejoin="round" d="M3 10h18M3 14h18m-9-4v8m-7 0h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"/>`,
    hasil: `<path stroke-linecap="round" stroke-linejoin="round" d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"/>`,
    arsip: `<path stroke-linecap="round" stroke-linejoin="round" d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"/>`,
    chevron: `<path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7"/>`,
    edit: `<path stroke-linecap="round" stroke-linejoin="round" d="M15.232 5.232l3.536 3.536M9 11l6-6 3 3-6 6H9v-3z"/>`,
    trash: `<path stroke-linecap="round" stroke-linejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/>`,
    search: `<path stroke-linecap="round" stroke-linejoin="round" d="M21 21l-4.35-4.35M17 11a6 6 0 11-12 0 6 6 0 0112 0z"/>`,
};

function icon(name, cls = 'w-[18px] h-[18px]') {
    return `<svg class="${cls} shrink-0" fill="none" stroke="currentColor" stroke-width="1.85" viewBox="0 0 24 24">${ICONS[name] || ''}</svg>`;
}

const MENU_GROUPS = [
    {
        id: 'kelola',
        label: 'KELOLA DATA',
        items: [
            { tab: 'periode', label: 'Periode Mathfest' },
            { tab: 'lomba', label: 'Data Lomba' },
            { tab: 'tim', label: 'Data Tim' },
            { tab: 'anggota', label: 'Anggota Tim' },
            { tab: 'pendaftaran', label: 'Pendaftaran' },
            { tab: 'jadwal', label: 'Jadwal' },
            { tab: 'juri', label: 'Data Juri' },
            { tab: 'kriteria', label: 'Kriteria Penilaian' },
            { tab: 'penilaian', label: 'Penilaian' },
        ],
    },
    {
        id: 'hasil',
        label: 'PERHITUNGAN & HASIL',
        items: [
            { tab: 'rekap-pendaftaran', label: 'Rekap Pendaftaran' },
            { tab: 'rekap-penilaian', label: 'Rekap Penilaian' },
            { tab: 'hasil', label: 'Hasil Lomba' },
            { tab: 'arsip', label: 'Arsip Mathfest' },
        ],
    },
];

// ---------------------------------------------------------------------------
// Utility Helpers
// ---------------------------------------------------------------------------
function esc(val) {
    if (val === null || val === undefined) return '';
    return String(val)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function fmtNum(val, dec = 2) {
    const n = Number(val);
    if (Number.isNaN(n)) return '0';
    return Number.isInteger(n) ? String(n) : n.toFixed(dec);
}

function setLoading(isLoading) {
    const bar = document.getElementById('loadingBar');
    if (!bar) return;
    bar.classList.toggle('hidden', !isLoading);
}

function renderLoadingCard(text = 'Memuat data dari database SQLite...') {
    return `
        <div class="bg-white rounded-2xl border border-cream-300 shadow-card p-10 flex items-center justify-center gap-3 text-sm text-matcha-600 animate-fade">
            <div class="spinner"></div>
            <span class="font-medium">${esc(text)}</span>
        </div>
    `;
}

function showToast(message, type = 'success') {
    const container = document.getElementById('toastContainer');
    const styles = {
        success: 'bg-matcha-50 border-matcha-200 text-matcha-800',
        error: 'bg-berry-50 border-berry-200 text-berry-700',
        warning: 'bg-amber-50 border-amber-200 text-amber-800',
    };
    const dot = {
        success: 'bg-matcha-500',
        error: 'bg-berry-500',
        warning: 'bg-amber-500',
    };
    const title = type === 'success' ? 'Berhasil' : type === 'warning' ? 'Perhatian' : 'Gagal';
    const el = document.createElement('div');
    el.className = `pointer-events-auto animate-fade rounded-2xl border px-4 py-3.5 text-xs shadow-pop flex items-start justify-between gap-3 ${styles[type] || styles.success}`;
    el.innerHTML = `
        <div class="flex items-start gap-2.5">
            <span class="w-2 h-2 rounded-full mt-1 shrink-0 ${dot[type] || dot.success}"></span>
            <div>
                <div class="font-extrabold">${title}</div>
                <div class="mt-0.5 leading-relaxed opacity-90">${esc(message)}</div>
            </div>
        </div>
        <button type="button" onclick="this.parentElement.remove()" class="opacity-50 hover:opacity-100 text-sm font-bold leading-none">&times;</button>
    `;
    container.appendChild(el);
    setTimeout(() => {
        el.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
        el.style.opacity = '0';
        el.style.transform = 'translateY(-4px)';
        setTimeout(() => el.remove(), 300);
    }, 4500);
}

async function apiFetch(url, opts = {}) {
    setLoading(true);
    try {
        const res = await fetch(url, {
            headers: { 'Content-Type': 'application/json', ...(opts.headers || {}) },
            ...opts,
        });
        const json = await res.json().catch(() => ({ ok: false, error: 'Respons server tidak valid.' }));
        if (!res.ok || json.ok === false) {
            throw new Error(json.error || `Request gagal (${res.status})`);
        }
        return json;
    } finally {
        setLoading(false);
    }
}

function periodQuery() {
    return state.globalPeriode ? `?id_periode=${encodeURIComponent(state.globalPeriode)}` : '';
}

function statusBadge(status) {
    const s = String(status || '');
    const map = {
        'Aktif': 'bg-matcha-100 text-matcha-700 border-matcha-200',
        'Selesai': 'bg-cream-200 text-matcha-800 border-cream-300',
        'Perencanaan': 'bg-sky-50 text-sky-700 border-sky-200',
        'Terverifikasi': 'bg-matcha-100 text-matcha-700 border-matcha-200',
        'Menunggu': 'bg-berry-50 text-berry-700 border-berry-200',
        'Ditolak': 'bg-rose-100 text-rose-800 border-rose-200',
        'Mengundurkan Diri': 'bg-amber-50 text-amber-800 border-amber-200',
        'Hadir': 'bg-matcha-100 text-matcha-700 border-matcha-200',
        'Tidak Hadir': 'bg-berry-100 text-berry-700 border-berry-200',
        'Izin': 'bg-cream-200 text-matcha-700 border-cream-300',
        'Belum Diisi': 'bg-cream-200 text-matcha-600 border-cream-300',
        'Belum Terdaftar': 'bg-cream-200 text-matcha-600 border-cream-300',
        'Juara 1': 'bg-berry-100 text-berry-700 border-berry-300',
        'Juara 2': 'bg-matcha-100 text-matcha-700 border-matcha-300',
        'Juara 3': 'bg-amber-100 text-amber-800 border-amber-200',
        'Peserta / Finalis': 'bg-cream-200 text-matcha-700 border-cream-300',
    };
    const cls = map[s] || 'bg-cream-200 text-matcha-700 border-cream-300';
    return `<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold border whitespace-nowrap ${cls}">${esc(s || '-')}</span>`;
}

// ---------------------------------------------------------------------------
// Sidebar Rendering, Collapse & Mobile Drawer
// ---------------------------------------------------------------------------
function renderSidebar() {
    const nav = document.getElementById('sidebarNav');
    const sidebar = document.getElementById('sidebar');
    sidebar.classList.toggle('is-collapsed', state.sidebarCollapsed);

    const collapseIcon = document.getElementById('collapseIcon');
    if (collapseIcon) {
        collapseIcon.classList.toggle('rotate-180', state.sidebarCollapsed);
    }

    const dashActive = state.activeTab === 'dashboard';
    let html = `
        <button type="button"
                onclick="switchTab('dashboard')"
                title="Dashboard"
                class="sidebar-nav-btn w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-[13px] font-semibold transition-all ${
                    dashActive
                        ? 'bg-berry-500 text-white shadow-berry'
                        : 'text-matcha-100 hover:bg-white/10 hover:text-white'
                }">
            ${icon('dashboard')}
            <span class="sidebar-label truncate">Dashboard</span>
        </button>
    `;

    MENU_GROUPS.forEach(group => {
        const isOpen = state.expandedGroups[group.id] !== false;
        html += `
            <div class="pt-1">
                <div class="sidebar-divider hidden border-t border-white/10 my-2"></div>
                <button type="button"
                        onclick="toggleMenuGroup('${group.id}')"
                        class="sidebar-group-header w-full flex items-center justify-between px-3 py-1.5 text-[10px] font-extrabold tracking-[0.12em] text-matcha-200/80 hover:text-white uppercase transition-colors">
                    <span>${esc(group.label)}</span>
                    ${icon('chevron', `w-3.5 h-3.5 transition-transform duration-200 ${isOpen ? '' : '-rotate-90'}`)}
                </button>
                <div class="sidebar-group-items mt-1 space-y-1 ${isOpen ? '' : 'hidden'}">
                    ${group.items.map(item => {
                        const active = state.activeTab === item.tab;
                        return `
                            <button type="button"
                                    onclick="switchTab('${item.tab}')"
                                    title="${esc(item.label)}"
                                    class="sidebar-nav-btn w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-[13px] font-medium transition-all ${
                                        active
                                            ? 'bg-berry-500 text-white font-semibold shadow-berry'
                                            : 'text-matcha-100/90 hover:bg-white/10 hover:text-white'
                                    }">
                                ${icon(item.tab)}
                                <span class="sidebar-label truncate">${esc(item.label)}</span>
                            </button>
                        `;
                    }).join('')}
                </div>
            </div>
        `;
    });

    nav.innerHTML = html;
}

function toggleMenuGroup(groupId) {
    state.expandedGroups[groupId] = !state.expandedGroups[groupId];
    localStorage.setItem(`mf_grp_${groupId}`, state.expandedGroups[groupId] ? '1' : '0');
    renderSidebar();
}

function toggleSidebarCollapse() {
    state.sidebarCollapsed = !state.sidebarCollapsed;
    localStorage.setItem('mf_sidebar_collapsed', state.sidebarCollapsed ? '1' : '0');
    renderSidebar();
}

function toggleMobileDrawer(open) {
    const sidebar = document.getElementById('sidebar');
    const backdrop = document.getElementById('mobileBackdrop');
    if (open) {
        sidebar.classList.remove('-translate-x-full');
        backdrop.classList.remove('hidden');
        document.body.classList.add('overflow-hidden');
    } else {
        sidebar.classList.add('-translate-x-full');
        backdrop.classList.add('hidden');
        document.body.classList.remove('overflow-hidden');
    }
}

function updateHeaderBreadcrumb() {
    const titleEl = document.getElementById('headerTitle');
    const bcEl = document.getElementById('headerBreadcrumb');

    let groupLabel = null;
    let pageLabel = 'Dashboard';
    if (state.activeTab !== 'dashboard') {
        for (const grp of MENU_GROUPS) {
            const found = grp.items.find(i => i.tab === state.activeTab);
            if (found) {
                groupLabel = grp.id === 'kelola' ? 'Kelola Data' : 'Perhitungan & Hasil';
                pageLabel = found.label;
                break;
            }
        }
    }

    titleEl.textContent = pageLabel;
    bcEl.innerHTML = groupLabel
        ? `<span>Mathfest Management</span><span class="opacity-40">/</span><span>${esc(groupLabel)}</span><span class="opacity-40">/</span><span class="text-berry-600 font-bold">${esc(pageLabel)}</span>`
        : `<span>Mathfest Management</span><span class="opacity-40">/</span><span class="text-berry-600 font-bold">Dashboard</span>`;
}

function updateActivePeriodBadge() {
    const badge = document.getElementById('activePeriodBadge');
    if (!badge) return;
    if (!state.globalPeriode) {
        badge.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-berry-400"></span> Semua Periode`;
        return;
    }
    const p = state.options.periode.find(x => String(x.id_periode) === String(state.globalPeriode));
    if (p) {
        const dotColor = p.status === 'Aktif' ? 'bg-matcha-500' : 'bg-berry-400';
        badge.innerHTML = `<span class="w-1.5 h-1.5 rounded-full ${dotColor}"></span> ${esc(p.nama_periode)} • ${esc(p.status)}`;
    }
}

// ---------------------------------------------------------------------------
// Delete Confirmation Modal
// ---------------------------------------------------------------------------
function askDelete(endpoint, id, label) {
    state.pendingDelete = { endpoint, id };
    document.getElementById('delName').textContent = label || `#${id}`;
    const m = document.getElementById('deleteModal');
    m.classList.remove('hidden');
    m.classList.add('flex');
}

function closeDeleteModal() {
    state.pendingDelete = null;
    const m = document.getElementById('deleteModal');
    m.classList.add('hidden');
    m.classList.remove('flex');
}

async function confirmDelete() {
    if (!state.pendingDelete) return;
    const { endpoint, id } = state.pendingDelete;
    closeDeleteModal();
    try {
        const res = await apiFetch(`${endpoint}/${id}`, { method: 'DELETE' });
        showToast(res.message || 'Data berhasil dihapus.', 'success');
        if (state.editId === id) {
            state.editId = null;
            state.editRow = null;
        }
        await refreshOptions();
        await renderActiveTab();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ---------------------------------------------------------------------------
// Relational Options Loader
// ---------------------------------------------------------------------------
async function refreshOptions() {
    const res = await apiFetch('/api/options');
    state.options = res.data;

    const sel = document.getElementById('globalPeriodeFilter');
    const current = state.globalPeriode;
    sel.innerHTML = `<option value="">Semua Periode</option>` +
        state.options.periode.map(p =>
            `<option value="${p.id_periode}" ${String(p.id_periode) === String(current) ? 'selected' : ''}>
                ${esc(p.nama_periode)} (${p.tahun})
            </option>`
        ).join('');
    updateActivePeriodBadge();
}

function getFilteredLombaOptions() {
    if (!state.globalPeriode) return state.options.lomba;
    return state.options.lomba.filter(l => String(l.id_periode) === String(state.globalPeriode));
}

function getFilteredTimOptions() {
    if (!state.globalPeriode) return state.options.tim;
    const allowedLomba = new Set(getFilteredLombaOptions().map(l => String(l.id_lomba)));
    return state.options.tim.filter(t => allowedLomba.has(String(t.id_lomba)));
}

// ---------------------------------------------------------------------------
// CRUD Configurations (All 9 Modules, Compact Layout + Filter + Human Names)
// ---------------------------------------------------------------------------
const CRUD_CONFIG = {
    periode: {
        title: 'Periode Mathfest',
        subtitle: 'Kelola tahun penyelenggaraan agar data arsip tetap tersimpan terpisah.',
        endpoint: '/api/periode',
        pk: 'id_periode',
        labelKey: 'nama_periode',
        filter: {
            label: 'Semua Status',
            key: 'status',
            options: () => ['Perencanaan', 'Aktif', 'Selesai'].map(v => ({ value: v, text: v })),
        },
        fields: [
            { name: 'kode_periode', label: 'Kode Periode', type: 'text', required: true, placeholder: 'MF-2027', half: true },
            { name: 'tahun', label: 'Tahun', type: 'number', required: true, default: 2026, half: true },
            { name: 'nama_periode', label: 'Nama Periode', type: 'text', required: true, placeholder: 'Mathfest 2027' },
            { name: 'tanggal_mulai', label: 'Tanggal Mulai', type: 'date', required: true, half: true },
            { name: 'tanggal_selesai', label: 'Tanggal Selesai', type: 'date', required: true, half: true },
            { name: 'status', label: 'Status Periode', type: 'select', required: true, options: () => [
                { value: 'Perencanaan', text: 'Perencanaan' },
                { value: 'Aktif', text: 'Aktif' },
                { value: 'Selesai', text: 'Selesai (Arsip)' },
            ]},
        ],
        columns: [
            { label: 'Kode', render: r => `<span class="font-mono text-xs font-bold bg-cream-200 text-matcha-800 px-2.5 py-1 rounded-lg">${esc(r.kode_periode)}</span>` },
            { label: 'Nama Periode', render: r => `<div class="font-bold text-matcha-900">${esc(r.nama_periode)}</div><div class="text-[11px] text-matcha-500 mt-0.5">${esc(r.tanggal_mulai)} s/d ${esc(r.tanggal_selesai)}</div>` },
            { label: 'Tahun', render: r => `<span class="font-extrabold text-matcha-700">${esc(r.tahun)}</span>` },
            { label: 'Ringkasan', render: r => `<span class="text-xs text-matcha-600 font-medium">${r.jumlah_lomba} lomba • ${r.jumlah_tim} tim</span>` },
            { label: 'Status', render: r => statusBadge(r.status) },
        ],
    },

    lomba: {
        title: 'Data Lomba',
        subtitle: 'Atur cabang lomba yang terhubung ke masing-masing periode Mathfest.',
        endpoint: '/api/lomba',
        pk: 'id_lomba',
        labelKey: 'nama_lomba',
        filter: {
            label: 'Semua Periode',
            key: 'id_periode',
            options: () => state.options.periode.map(p => ({ value: p.id_periode, text: p.nama_periode })),
        },
        fields: [
            { name: 'id_periode', label: 'Periode Mathfest', type: 'select', required: true, options: () =>
                state.options.periode.map(p => ({ value: p.id_periode, text: `${p.nama_periode} (${p.tahun})` })) },
            { name: 'kode_lomba', label: 'Kode Lomba', type: 'text', required: true, placeholder: 'KOMET-2027', half: true },
            { name: 'jenjang', label: 'Jenjang', type: 'text', required: true, placeholder: 'SMA/MA', half: true },
            { name: 'nama_lomba', label: 'Nama Lomba', type: 'text', required: true, placeholder: 'KOMET 2027' },
            { name: 'deskripsi', label: 'Deskripsi Singkat', type: 'textarea', placeholder: 'Penjelasan cabang lomba...' },
        ],
        columns: [
            { label: 'Kode', render: r => `<span class="font-mono text-xs font-bold bg-matcha-50 text-matcha-700 border border-matcha-200 px-2.5 py-1 rounded-lg">${esc(r.kode_lomba)}</span>` },
            { label: 'Nama Lomba', render: r => `<div class="font-bold text-matcha-900">${esc(r.nama_lomba)}</div><div class="text-[11px] text-matcha-500">${esc(r.jenjang)}</div>` },
            { label: 'Periode', render: r => `<span class="text-xs font-semibold text-matcha-700">${esc(r.nama_periode)}</span>` },
            { label: 'Tim & Juri', render: r => `<span class="text-xs text-matcha-600">${r.jumlah_tim} tim • ${r.jumlah_juri} juri</span>` },
        ],
    },

    tim: {
        title: 'Data Tim',
        subtitle: 'Kelola kelompok/tim sekolah peserta lomba beserta Grup ID e-Ujian.',
        endpoint: '/api/tim',
        pk: 'id_kelompok',
        labelKey: 'nama_kelompok',
        filter: {
            label: 'Semua Lomba',
            key: 'id_lomba',
            options: () => getFilteredLombaOptions().map(l => ({ value: l.id_lomba, text: l.nama_lomba })),
        },
        fields: [
            { name: 'id_lomba', label: 'Cabang Lomba', type: 'select', required: true, options: () =>
                getFilteredLombaOptions().map(l => ({ value: l.id_lomba, text: `${l.nama_lomba} (${l.tahun})` })) },
            { name: 'nama_sekolah', label: 'Nama Sekolah', type: 'text', required: true, placeholder: 'SMA Harapan Nusantara' },
            { name: 'nama_kelompok', label: 'Nama Tim / Kelompok', type: 'text', required: true, placeholder: 'SMA Harapan Nusantara A' },
            { name: 'grup_id', label: 'Grup ID / Jurusan ID', type: 'text', required: true, placeholder: '910001' },
        ],
        columns: [
            { label: 'Tim & Sekolah', render: r => `<div class="font-bold text-matcha-900">${esc(r.nama_kelompok)}</div><div class="text-[11px] text-matcha-500">${esc(r.nama_sekolah)}</div>` },
            { label: 'Lomba', render: r => `<span class="text-xs font-semibold text-matcha-700">${esc(r.nama_lomba)}</span>` },
            { label: 'Grup ID', render: r => `<span class="font-mono text-xs bg-cream-200 text-matcha-800 px-2 py-0.5 rounded-lg">${esc(r.grup_id)}</span>` },
            { label: 'Anggota', render: r => `<span class="text-xs font-bold text-matcha-700">${r.jumlah_anggota} orang</span>` },
            { label: 'Pendaftaran', render: r => statusBadge(r.status_pendaftaran) },
        ],
    },

    anggota: {
        title: 'Anggota Tim',
        subtitle: 'Kelola peserta per tim, nomor peserta, pembagian ruangan, dan kehadiran.',
        endpoint: '/api/anggota',
        pk: 'id_peserta',
        labelKey: 'nama_lengkap',
        filter: {
            label: 'Semua Tim',
            key: 'id_kelompok',
            options: () => getFilteredTimOptions().map(t => ({ value: t.id_kelompok, text: t.nama_kelompok })),
        },
        fields: [
            { name: 'id_kelompok', label: 'Tim / Kelompok', type: 'select', required: true, options: () =>
                getFilteredTimOptions().map(t => ({ value: t.id_kelompok, text: `${t.nama_kelompok} — ${t.nama_sekolah}` })) },
            { name: 'nama_lengkap', label: 'Nama Lengkap', type: 'text', required: true, placeholder: 'Nama anggota' },
            { name: 'email', label: 'Email Peserta', type: 'email', required: true, placeholder: 'nama@example.test' },
            { name: 'jenis_kelamin', label: 'Gender', type: 'select', half: true, options: () => [
                { value: 'L', text: 'Laki-laki' },
                { value: 'P', text: 'Perempuan' },
            ]},
            { name: 'kelas', label: 'Kelas', type: 'text', placeholder: 'XI', half: true },
            { name: 'nomor_peserta', label: 'Nomor Peserta', type: 'text', placeholder: '269016', half: true },
            { name: 'status_kehadiran', label: 'Kehadiran', type: 'select', half: true, options: () => [
                { value: 'Belum Diisi', text: 'Belum Diisi' },
                { value: 'Hadir', text: 'Hadir' },
                { value: 'Tidak Hadir', text: 'Tidak Hadir' },
                { value: 'Mengundurkan Diri', text: 'Mengundurkan Diri' },
                { value: 'Izin', text: 'Izin' },
            ]},
            { name: 'id_ruangan', label: 'Ruangan Ujian (Opsional)', type: 'select', allowEmpty: true, emptyLabel: '— Belum ditempatkan —', options: () =>
                state.options.ruangan.map(r => ({ value: r.id_ruangan, text: `${r.nama_ruangan} (${r.kode_lomba})` })) },
        ],
        columns: [
            { label: 'No. Peserta', render: r => r.nomor_peserta ? `<span class="font-mono text-xs font-bold bg-cream-200 text-matcha-800 px-2 py-0.5 rounded-lg">${esc(r.nomor_peserta)}</span>` : '<span class="text-matcha-300 text-xs">—</span>' },
            { label: 'Nama & Email', render: r => `<div class="font-bold text-matcha-900">${esc(r.nama_lengkap)}</div><div class="text-[11px] text-matcha-500 font-mono">${esc(r.email)}</div>` },
            { label: 'Tim', render: r => `<div class="text-xs font-semibold text-matcha-800">${esc(r.nama_kelompok)}</div><div class="text-[11px] text-matcha-500">Kelas ${esc(r.kelas || '-')} • ${esc(r.nama_ruangan || 'Belum ada ruang')}</div>` },
            { label: 'Kehadiran', render: r => `<div class="flex flex-col items-start gap-1">${statusBadge(r.status_kehadiran)}${r.total_penalti < 0 ? `<span class="text-[10px] font-bold text-berry-600">Penalti ${r.total_penalti}</span>` : ''}</div>` },
        ],
    },

    pendaftaran: {
        title: 'Pendaftaran',
        subtitle: 'Pantau dan verifikasi status pendaftaran setiap tim pada cabang lomba.',
        endpoint: '/api/pendaftaran',
        pk: 'id_pendaftaran',
        labelKey: 'kode_pendaftaran',
        onLombaChange: true,
        filter: {
            label: 'Semua Status',
            key: 'status_pendaftaran',
            options: () => ['Menunggu', 'Terverifikasi', 'Ditolak', 'Mengundurkan Diri'].map(v => ({ value: v, text: v })),
        },
        fields: [
            { name: 'id_lomba', label: 'Cabang Lomba', type: 'select', required: true, options: () =>
                getFilteredLombaOptions().map(l => ({ value: l.id_lomba, text: `${l.nama_lomba} (${l.tahun})` })) },
            { name: 'id_kelompok', label: 'Tim Peserta', type: 'select', required: true, dependOnLomba: true, options: (lombaId) =>
                state.options.tim.filter(t => !lombaId || String(t.id_lomba) === String(lombaId))
                    .map(t => ({ value: t.id_kelompok, text: `${t.nama_kelompok}` })) },
            { name: 'kode_pendaftaran', label: 'Kode Daftar', type: 'text', required: true, placeholder: 'REG-2026-006', half: true },
            { name: 'tanggal_daftar', label: 'Tanggal Daftar', type: 'date', required: true, default: new Date().toISOString().slice(0, 10), half: true },
            { name: 'status_pendaftaran', label: 'Status Verifikasi', type: 'select', required: true, options: () => [
                { value: 'Menunggu', text: 'Menunggu' },
                { value: 'Terverifikasi', text: 'Terverifikasi' },
                { value: 'Ditolak', text: 'Ditolak' },
                { value: 'Mengundurkan Diri', text: 'Mengundurkan Diri' },
            ]},
            { name: 'catatan', label: 'Catatan', type: 'textarea', placeholder: 'Catatan kelengkapan berkas...' },
        ],
        columns: [
            { label: 'Kode Reg.', render: r => `<span class="font-mono text-xs font-bold bg-berry-50 text-berry-700 border border-berry-200 px-2 py-0.5 rounded-lg">${esc(r.kode_pendaftaran)}</span>` },
            { label: 'Tim & Lomba', render: r => `<div class="font-bold text-matcha-900">${esc(r.nama_kelompok)}</div><div class="text-[11px] text-matcha-500">${esc(r.nama_lomba)} • ${r.jumlah_anggota} anggota</div>` },
            { label: 'Tanggal', render: r => `<span class="text-xs text-matcha-700">${esc(r.tanggal_daftar)}</span>` },
            { label: 'Status', render: r => statusBadge(r.status_pendaftaran) },
        ],
    },

    jadwal: {
        title: 'Jadwal',
        subtitle: 'Susun agenda pelaksanaan lomba, ruangan, tanggal, dan jam kegiatan.',
        endpoint: '/api/jadwal',
        pk: 'id_jadwal',
        labelKey: 'nama_kegiatan',
        onLombaChange: true,
        filter: {
            label: 'Semua Lomba',
            key: 'id_lomba',
            options: () => getFilteredLombaOptions().map(l => ({ value: l.id_lomba, text: l.nama_lomba })),
        },
        fields: [
            { name: 'id_lomba', label: 'Cabang Lomba', type: 'select', required: true, options: () =>
                getFilteredLombaOptions().map(l => ({ value: l.id_lomba, text: `${l.nama_lomba} (${l.tahun})` })) },
            { name: 'id_ruangan', label: 'Ruangan (Opsional)', type: 'select', allowEmpty: true, emptyLabel: '— Semua / Umum —', dependOnLomba: true, options: (lombaId) =>
                state.options.ruangan.filter(r => !lombaId || String(r.id_lomba) === String(lombaId))
                    .map(r => ({ value: r.id_ruangan, text: `${r.nama_ruangan}` })) },
            { name: 'nama_kegiatan', label: 'Nama Kegiatan', type: 'text', required: true, placeholder: 'Babak Semifinal' },
            { name: 'tanggal', label: 'Tanggal', type: 'date', required: true },
            { name: 'waktu_mulai', label: 'Mulai', type: 'time', required: true, half: true },
            { name: 'waktu_selesai', label: 'Selesai', type: 'time', required: true, half: true },
            { name: 'lokasi', label: 'Lokasi / Platform', type: 'text', placeholder: 'Zoom Utama / Aula' },
            { name: 'keterangan', label: 'Keterangan', type: 'textarea', placeholder: 'Catatan pelaksanaan...' },
        ],
        columns: [
            { label: 'Waktu', render: r => `<div class="text-xs font-extrabold text-matcha-900">${esc(r.tanggal)}</div><div class="text-[11px] font-mono text-berry-600 font-semibold">${esc(r.waktu_mulai)}–${esc(r.waktu_selesai)}</div>` },
            { label: 'Kegiatan', render: r => `<div class="font-bold text-matcha-900">${esc(r.nama_kegiatan)}</div><div class="text-[11px] text-matcha-500">${esc(r.nama_lomba)}${r.nama_ruangan ? ' • ' + esc(r.nama_ruangan) : ''}</div>` },
            { label: 'Lokasi', render: r => `<span class="text-xs font-medium text-matcha-700">${esc(r.lokasi || '—')}</span>` },
        ],
    },

    juri: {
        title: 'Data Juri',
        subtitle: 'Kelola dewan juri penilai untuk masing-masing cabang lomba.',
        endpoint: '/api/juri',
        pk: 'id_juri',
        labelKey: 'nama_juri',
        filter: {
            label: 'Semua Lomba',
            key: 'id_lomba',
            options: () => getFilteredLombaOptions().map(l => ({ value: l.id_lomba, text: l.nama_lomba })),
        },
        fields: [
            { name: 'id_lomba', label: 'Cabang Lomba', type: 'select', required: true, options: () =>
                getFilteredLombaOptions().map(l => ({ value: l.id_lomba, text: `${l.nama_lomba} (${l.tahun})` })) },
            { name: 'kode_juri', label: 'Kode Juri', type: 'text', required: true, placeholder: 'JR26-04', half: true },
            { name: 'no_hp', label: 'No. HP', type: 'text', placeholder: '08xxxxxxxx', half: true },
            { name: 'nama_juri', label: 'Nama Lengkap Juri', type: 'text', required: true, placeholder: 'Dr. Nama Juri' },
            { name: 'instansi', label: 'Instansi', type: 'text', placeholder: 'Universitas / Lembaga' },
            { name: 'email', label: 'Email', type: 'email', placeholder: 'juri@example.test' },
            { name: 'bidang_keahlian', label: 'Bidang Keahlian', type: 'text', placeholder: 'Aljabar & Kombinatorika' },
        ],
        columns: [
            { label: 'Kode', render: r => `<span class="font-mono text-xs font-bold bg-cream-200 text-matcha-800 px-2 py-0.5 rounded-lg">${esc(r.kode_juri)}</span>` },
            { label: 'Nama & Instansi', render: r => `<div class="font-bold text-matcha-900">${esc(r.nama_juri)}</div><div class="text-[11px] text-matcha-500">${esc(r.instansi || '—')}</div>` },
            { label: 'Lomba & Keahlian', render: r => `<div class="text-xs font-semibold text-matcha-700">${esc(r.nama_lomba)}</div><div class="text-[11px] text-matcha-500">${esc(r.bidang_keahlian || '—')}</div>` },
            { label: 'Entri Nilai', render: r => `<span class="inline-flex px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-matcha-100 text-matcha-700 border border-matcha-200">${r.jumlah_penilaian} nilai</span>` },
        ],
    },

    kriteria: {
        title: 'Kriteria Penilaian',
        subtitle: 'Atur komponen penilaian, bobot persentase, dan nilai maksimal per lomba.',
        endpoint: '/api/kriteria',
        pk: 'id_kriteria',
        labelKey: 'nama_kriteria',
        filter: {
            label: 'Semua Lomba',
            key: 'id_lomba',
            options: () => getFilteredLombaOptions().map(l => ({ value: l.id_lomba, text: l.nama_lomba })),
        },
        fields: [
            { name: 'id_lomba', label: 'Cabang Lomba', type: 'select', required: true, options: () =>
                getFilteredLombaOptions().map(l => ({ value: l.id_lomba, text: `${l.nama_lomba} (${l.tahun})` })) },
            { name: 'kode_kriteria', label: 'Kode Kriteria', type: 'text', required: true, placeholder: 'KR26-05' },
            { name: 'nama_kriteria', label: 'Nama Kriteria', type: 'text', required: true, placeholder: 'Ketepatan Analisis' },
            { name: 'bobot', label: 'Bobot (%)', type: 'number', step: '0.1', required: true, placeholder: '25', half: true },
            { name: 'nilai_maks', label: 'Nilai Maks', type: 'number', step: '0.1', required: true, default: 100, half: true },
            { name: 'deskripsi', label: 'Deskripsi', type: 'textarea', placeholder: 'Indikator penilaian...' },
        ],
        columns: [
            { label: 'Kode', render: r => `<span class="font-mono text-xs font-bold bg-cream-200 text-matcha-800 px-2 py-0.5 rounded-lg">${esc(r.kode_kriteria)}</span>` },
            { label: 'Kriteria', render: r => `<div class="font-bold text-matcha-900">${esc(r.nama_kriteria)}</div><div class="text-[11px] text-matcha-500">${esc(r.deskripsi || '—')}</div>` },
            { label: 'Lomba', render: r => `<span class="text-xs font-medium text-matcha-700">${esc(r.nama_lomba)}</span>` },
            { label: 'Bobot', render: r => `<span class="inline-flex px-2.5 py-0.5 rounded-full text-xs font-bold bg-berry-50 text-berry-700 border border-berry-200">${fmtNum(r.bobot)}%</span>` },
            { label: 'Maks', render: r => `<span class="font-bold text-matcha-800">${fmtNum(r.nilai_maks)}</span>` },
        ],
    },

    penilaian: {
        title: 'Penilaian',
        subtitle: 'Input nilai juri per tim dan kriteria. Validasi relasi dilakukan otomatis.',
        endpoint: '/api/penilaian',
        pk: 'id_penilaian',
        labelKey: 'nama_kelompok',
        onLombaChange: true,
        filter: {
            label: 'Semua Tim',
            key: 'id_kelompok',
            options: () => getFilteredTimOptions().map(t => ({ value: t.id_kelompok, text: t.nama_kelompok })),
        },
        fields: [
            { name: 'id_lomba', label: 'Cabang Lomba', type: 'select', required: true, options: () =>
                getFilteredLombaOptions().map(l => ({ value: l.id_lomba, text: `${l.nama_lomba} (${l.tahun})` })) },
            { name: 'id_kelompok', label: 'Tim Peserta', type: 'select', required: true, dependOnLomba: true, options: (lombaId) =>
                state.options.tim.filter(t => !lombaId || String(t.id_lomba) === String(lombaId))
                    .map(t => ({ value: t.id_kelompok, text: t.nama_kelompok })) },
            { name: 'id_juri', label: 'Juri Penilai', type: 'select', required: true, dependOnLomba: true, options: (lombaId) =>
                state.options.juri.filter(j => !lombaId || String(j.id_lomba) === String(lombaId))
                    .map(j => ({ value: j.id_juri, text: j.nama_juri })) },
            { name: 'id_kriteria', label: 'Kriteria Penilaian', type: 'select', required: true, dependOnLomba: true, options: (lombaId) =>
                state.options.kriteria.filter(k => !lombaId || String(k.id_lomba) === String(lombaId))
                    .map(k => ({ value: k.id_kriteria, text: `${k.nama_kriteria} (Maks ${fmtNum(k.nilai_maks)})` })) },
            { name: 'nilai', label: 'Nilai', type: 'number', step: '0.1', required: true, placeholder: '0 – 100' },
            { name: 'catatan', label: 'Catatan Juri', type: 'textarea', placeholder: 'Komentar singkat...' },
        ],
        columns: [
            { label: 'Tim Peserta', render: r => `<div class="font-bold text-matcha-900">${esc(r.nama_kelompok)}</div><div class="text-[11px] text-matcha-500">${esc(r.kode_lomba)}</div>` },
            { label: 'Juri', render: r => `<div class="text-xs font-semibold text-matcha-800">${esc(r.nama_juri)}</div>` },
            { label: 'Kriteria', render: r => `<div class="text-xs font-medium text-matcha-700">${esc(r.nama_kriteria)}</div><div class="text-[11px] text-matcha-500">Bobot ${fmtNum(r.bobot)}%</div>` },
            { label: 'Nilai', render: r => `<span class="inline-flex px-2.5 py-1 rounded-xl text-xs font-extrabold bg-matcha-100 text-matcha-700 border border-matcha-200">${fmtNum(r.nilai)}</span>` },
        ],
    },
};

// ---------------------------------------------------------------------------
// Tab Router
// ---------------------------------------------------------------------------
async function switchTab(tab) {
    state.activeTab = tab;
    state.editId = null;
    state.editRow = null;
    state.searchText = '';
    state.tableFilter = '';
    state.page = 1;

    // Auto-expand group containing the active tab
    for (const grp of MENU_GROUPS) {
        if (grp.items.some(i => i.tab === tab)) {
            state.expandedGroups[grp.id] = true;
        }
    }

    renderSidebar();
    updateHeaderBreadcrumb();
    toggleMobileDrawer(false);
    await renderActiveTab();
}

async function renderActiveTab() {
    const root = document.getElementById('appRoot');
    root.innerHTML = renderLoadingCard();
    try {
        if (state.activeTab === 'dashboard') {
            await renderDashboard(root);
        } else if (CRUD_CONFIG[state.activeTab]) {
            await renderCrudTab(root, state.activeTab);
        } else if (state.activeTab === 'rekap-pendaftaran') {
            await renderRekapPendaftaran(root);
        } else if (state.activeTab === 'rekap-penilaian') {
            await renderRekapPenilaian(root);
        } else if (state.activeTab === 'hasil') {
            await renderHasilLomba(root);
        } else if (state.activeTab === 'arsip') {
            await renderArsip(root);
        }
    } catch (err) {
        root.innerHTML = `
            <div class="bg-berry-50 border border-berry-200 rounded-2xl p-6 text-sm text-berry-700 animate-fade">
                <strong class="font-extrabold">Gagal memuat halaman:</strong> ${esc(err.message)}
            </div>
        `;
    }
}

// ---------------------------------------------------------------------------
// Dashboard View (Strawberry Matcha)
// ---------------------------------------------------------------------------
async function renderDashboard(root) {
    const res = await apiFetch(`/api/dashboard${periodQuery()}`);
    const { totals, active_periode, periode_stats, hasil_lomba, jadwal } = res.data;

    const kpis = [
        { label: 'Periode', val: totals.periode, sub: 'Aktif & arsip', ico: 'periode', bg: 'bg-matcha-100 text-matcha-700' },
        { label: 'Lomba', val: totals.lomba, sub: `${periode_stats.lomba || 0} periode ini`, ico: 'lomba', bg: 'bg-berry-100 text-berry-600' },
        { label: 'Tim', val: totals.tim, sub: `${periode_stats.tim || 0} tim terdaftar`, ico: 'tim', bg: 'bg-matcha-100 text-matcha-700' },
        { label: 'Peserta', val: totals.peserta, sub: `${periode_stats.hadir || 0} hadir`, ico: 'anggota', bg: 'bg-berry-100 text-berry-600' },
        { label: 'Hasil Nilai', val: totals.penilaian, sub: `${totals.juri} juri aktif`, ico: 'hasil', bg: 'bg-cream-200 text-matcha-800' },
    ];

    const winnerHtml = hasil_lomba.map(l => {
        const top3 = l.peringkat.filter(r => r.sudah_dinilai).slice(0, 3);
        return `
            <div class="bg-white rounded-2xl border border-cream-300 shadow-card p-5">
                <div class="flex items-start justify-between gap-3 mb-4">
                    <div>
                        <span class="inline-flex px-2.5 py-0.5 rounded-lg text-[10px] font-bold font-mono bg-berry-50 text-berry-700 border border-berry-200">${esc(l.kode_lomba)}</span>
                        <h3 class="text-base font-extrabold text-matcha-900 mt-1.5">${esc(l.nama_lomba)}</h3>
                        <p class="text-xs text-matcha-500 mt-0.5">${l.jumlah_tim} tim • ${l.jumlah_juri} juri • ${l.jumlah_kriteria} kriteria</p>
                    </div>
                    <button onclick="switchTab('hasil')" class="text-xs font-bold text-berry-600 hover:text-berry-700 bg-berry-50 hover:bg-berry-100 px-3 py-1.5 rounded-xl transition-colors shrink-0">
                        Lihat Hasil
                    </button>
                </div>
                ${top3.length ? `
                    <div class="space-y-2.5">
                        ${top3.map(t => `
                            <div class="flex items-center justify-between gap-3 rounded-2xl px-4 py-3 border ${t.peringkat === 1 ? 'bg-berry-50/70 border-berry-200' : 'bg-cream-50 border-cream-300'}">
                                <div class="min-w-0">
                                    <div class="flex items-center gap-2">
                                        ${statusBadge(t.status_pemenang)}
                                        <span class="font-bold text-sm text-matcha-900 truncate">${esc(t.nama_kelompok)}</span>
                                    </div>
                                    <div class="text-[11px] text-matcha-500 mt-0.5 truncate">${esc(t.nama_sekolah)}</div>
                                </div>
                                <div class="text-right shrink-0">
                                    <div class="text-lg font-extrabold text-matcha-900">${fmtNum(t.nilai_akhir)}</div>
                                    <div class="text-[10px] font-semibold ${t.total_penalti < 0 ? 'text-berry-600' : 'text-matcha-500'}">
                                        ${t.total_penalti < 0 ? `penalti ${t.total_penalti}` : 'skor akhir'}
                                    </div>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                ` : `<p class="text-xs text-matcha-400 italic py-4">Belum ada penilaian masuk pada lomba ini.</p>`}
            </div>
        `;
    }).join('');

    root.innerHTML = `
        <div class="animate-fade space-y-6">
            <!-- Hero Welcome Strip -->
            <div class="rounded-3xl bg-gradient-to-r from-matcha-700 via-matcha-600 to-matcha-700 text-white p-6 shadow-card flex flex-col md:flex-row md:items-center justify-between gap-4 relative overflow-hidden">
                <div class="relative z-10">
                    <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-bold bg-white/15 text-berry-100 border border-white/15">
                        ${active_periode ? `${esc(active_periode.nama_periode)} • ${esc(active_periode.status)}` : 'Semua Periode'}
                    </span>
                   <h2 class="text-3xl font-extrabold tracking-tight mt-3">
    Mathfest Management
</h2>
<p class="text-sm text-matcha-100 mt-2 max-w-2xl leading-relaxed">
    Selamat datang di pusat pengelolaan Mathfest.
    Pantau pendaftaran, jadwal kegiatan, penilaian juri,
    hingga hasil perlombaan dalam satu dashboard.
</p>
                    <p class="text-xs sm:text-sm text-matcha-100 mt-1 max-w-2xl">
                        Pantau statistik peserta, kelola penjurian &amp; kriteria, dan lihat peringkat pemenang secara otomatis dalam satu ruang kerja.
                    </p>
                </div>
                <div class="flex flex-wrap gap-2.5 relative z-10 shrink-0">
                    <button onclick="switchTab('penilaian')" class="px-4 py-2.5 rounded-xl text-xs font-bold bg-berry-500 hover:bg-berry-600 text-white shadow-berry transition-colors">
                        + Input Penilaian
                    </button>
                    <button onclick="switchTab('arsip')" class="px-4 py-2.5 rounded-xl text-xs font-bold bg-white/15 hover:bg-white/25 text-white border border-white/20 transition-colors">
                        Buka Arsip
                    </button>
                </div>
                <div class="absolute -right-10 -bottom-10 w-44 h-44 rounded-full bg-berry-400/20 blur-2xl pointer-events-none"></div>
            </div>

            <!-- 5 Statistic Cards -->
            <div class="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-5 gap-4">
                ${kpis.map(k => `
                    <div class="bg-white rounded-2xl border border-cream-300 shadow-card p-5 hover:border-berry-200 transition-colors">
                        <div class="flex items-start justify-between gap-2">
                            <div>
                                <p class="text-[11px] font-bold uppercase tracking-wider text-matcha-500">${esc(k.label)}</p>
                                <p class="text-3xl font-extrabold text-matcha-900 mt-2 tracking-tight">${k.val}</p>
                            </div>
                            <div class="w-10 h-10 rounded-xl ${k.bg} flex items-center justify-center shrink-0">
                                ${icon(k.ico, 'w-5 h-5')}
                            </div>
                        </div>
                        <p class="text-[11px] text-matcha-500 mt-3 pt-2.5 border-t border-cream-200">${esc(k.sub)}</p>
                    </div>
                `).join('')}
            </div>

            <!-- Main Dashboard Grid -->
            <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <!-- Left 2 cols: Ringkasan Lomba Aktif + Pemenang -->
                <div class="lg:col-span-2 space-y-4">
                    <div class="flex items-center justify-between">
                        <h3 class="text-sm font-extrabold text-matcha-900 uppercase tracking-wider">Ringkasan Lomba &amp; Pemenang</h3>
                        <button onclick="switchTab('lomba')" class="text-xs font-bold text-matcha-600 hover:text-berry-600">Kelola Lomba &rarr;</button>
                    </div>
                    ${winnerHtml || '<div class="bg-white rounded-2xl border border-cream-300 p-8 text-center text-xs text-matcha-500">Belum ada lomba pada periode ini.</div>'}
                </div>

                <!-- Right col: Jadwal Terdekat + Status Card -->
                <div class="space-y-5">
                    <div class="bg-white rounded-2xl border border-cream-300 shadow-card p-5">
                        <div class="flex items-center justify-between mb-4">
                            <h3 class="text-sm font-extrabold text-matcha-900">Jadwal Terdekat</h3>
                            <button onclick="switchTab('jadwal')" class="text-xs font-bold text-berry-600 hover:underline">Lihat semua</button>
                        </div>
                        <div class="space-y-3">
                            ${jadwal.length ? jadwal.map((j, i) => `
                                <div class="flex gap-3">
                                    <div class="flex flex-col items-center">
                                        <span class="w-2.5 h-2.5 rounded-full mt-1.5 ${i === 0 ? 'bg-berry-500' : 'bg-matcha-400'}"></span>
                                        ${i < jadwal.length - 1 ? '<span class="w-px flex-1 bg-cream-300 mt-1"></span>' : ''}
                                    </div>
                                    <div class="flex-1 pb-2 min-w-0">
                                        <div class="text-[11px] font-bold text-berry-600">${esc(j.tanggal)} • <span class="font-mono">${esc(j.waktu_mulai)}–${esc(j.waktu_selesai)}</span></div>
                                        <div class="text-xs font-bold text-matcha-900 mt-0.5">${esc(j.nama_kegiatan)}</div>
                                        <div class="text-[11px] text-matcha-500 truncate">${esc(j.kode_lomba)} • ${esc(j.lokasi || 'Daring')}</div>
                                    </div>
                                </div>
                            `).join('') : '<p class="text-xs text-matcha-400 italic">Belum ada jadwal terdaftar.</p>'}
                        </div>
                    </div>

                    <div class="bg-white rounded-2xl border border-cream-300 shadow-card p-5">
                        <h3 class="text-sm font-extrabold text-matcha-900 mb-3">Status Lomba Aktif</h3>
                        <div class="grid grid-cols-2 gap-3 text-xs">
                            <div class="rounded-2xl bg-matcha-50 border border-matcha-200/80 p-3.5">
                                <div class="text-matcha-600 font-semibold">Terverifikasi</div>
                                <div class="text-2xl font-extrabold text-matcha-800 mt-1">${periode_stats.terverifikasi || 0}</div>
                                <div class="text-[10px] text-matcha-500">tim siap bertanding</div>
                            </div>
                            <div class="rounded-2xl bg-berry-50 border border-berry-200/80 p-3.5">
                                <div class="text-berry-600 font-semibold">Penalti</div>
                                <div class="text-2xl font-extrabold text-berry-700 mt-1">${periode_stats.penalti_count || 0}</div>
                                <div class="text-[10px] text-berry-500">catatan pelanggaran</div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
}

// ---------------------------------------------------------------------------
// Generic CRUD View (Left Form + Right Table with Search, Filter, Pagination)
// ---------------------------------------------------------------------------
async function renderCrudTab(root, key) {
    const cfg = CRUD_CONFIG[key];
    const res = await apiFetch(`${cfg.endpoint}${periodQuery()}`);
    state.rows = res.data;

    const filterHtml = cfg.filter ? `
        <select id="crudFilter"
                class="px-3 py-2 rounded-xl border border-cream-300 bg-white text-xs font-semibold text-matcha-800">
            <option value="">${esc(cfg.filter.label)}</option>
            ${cfg.filter.options().map(o => `
                <option value="${esc(o.value)}"
                    ${String(state.tableFilter) === String(o.value) ? 'selected' : ''}>
                    ${esc(o.text)}
                </option>
            `).join('')}
        </select>
    ` : '';

    root.innerHTML = `
        <div class="animate-fade space-y-5">

            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                    <h2 class="text-xl font-extrabold text-matcha-900">
                        ${esc(cfg.title)}
                    </h2>
                    <p class="text-xs text-matcha-500 mt-1">
                        ${esc(cfg.subtitle)}
                    </p>
                </div>

                <button id="btnTambahData"
                    class="px-5 py-2.5 rounded-xl bg-berry-500 hover:bg-berry-600 text-white text-xs font-bold shadow-berry transition">
                    + Tambah Data
                </button>
            </div>

            <div class="bg-white rounded-2xl border border-cream-300 shadow-card overflow-hidden">

                <div class="px-5 py-4 border-b border-cream-200 flex flex-col sm:flex-row justify-between gap-3">
                    <input type="text" id="crudSearch"
                        value="${esc(state.searchText)}"
                        placeholder="Cari ${esc(cfg.title.toLowerCase())}..."
                        class="w-full sm:max-w-sm px-4 py-2 rounded-xl border border-cream-300 bg-cream-50 text-xs outline-none focus:border-berry-400">

                    <div class="flex items-center gap-3">
                        ${filterHtml}
                        <span class="text-xs font-bold text-matcha-600">
                            ${state.rows.length} data
                        </span>
                    </div>
                </div>

                <div class="overflow-x-auto">
                    <table class="w-full text-left text-sm min-w-[600px]">
                        <thead class="bg-cream-100 text-matcha-600 text-[11px] uppercase border-b border-cream-200">
                            <tr>
                                ${cfg.columns.map(c => `
                                    <th class="px-4 py-3 font-bold">${esc(c.label)}</th>
                                `).join('')}
                                <th class="px-4 py-3 text-right font-bold">Aksi</th>
                            </tr>
                        </thead>
                        <tbody id="crudTableBody" class="divide-y divide-cream-200"></tbody>
                    </table>
                </div>

                <div id="crudPagination"
                    class="px-5 py-4 border-t border-cream-200 bg-cream-50 flex flex-col sm:flex-row justify-between gap-3 text-xs">
                </div>
            </div>

            <!-- POPUP FORM -->
            <div id="crudModal"
                class="hidden fixed inset-0 z-50 bg-matcha-900/40 backdrop-blur-sm flex items-center justify-center p-4">

                <div class="bg-white rounded-3xl shadow-2xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">

                    <div class="px-6 py-5 border-b border-cream-200 flex items-center justify-between sticky top-0 bg-white rounded-t-3xl">
                        <div>
                            <h3 id="crudFormTitle" class="text-lg font-extrabold text-matcha-900">
                                Tambah ${esc(cfg.title)}
                            </h3>
                            <p class="text-xs text-matcha-500 mt-1">
                                Lengkapi informasi pada formulir berikut.
                            </p>
                        </div>

                        <button type="button" id="btnCloseModal"
                            class="w-9 h-9 rounded-xl bg-cream-100 hover:bg-berry-100 text-matcha-700 font-bold">
                            ✕
                        </button>
                    </div>

                    <form id="crudForm" class="p-6 space-y-4">
                        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                            ${buildFormFields(cfg, state.editRow)}
                        </div>

                        <div class="pt-4 border-t border-cream-200 flex justify-end gap-3">
                            <button type="button" id="btnCrudCancel"
                                class="px-5 py-2.5 rounded-xl bg-cream-100 hover:bg-cream-200 text-matcha-800 text-xs font-bold">
                                Batal
                            </button>

                            <button type="submit" id="btnCrudSubmit"
                                class="px-6 py-2.5 rounded-xl bg-berry-500 hover:bg-berry-600 text-white text-xs font-bold shadow-berry">
                                Simpan Data
                            </button>
                        </div>
                    </form>
                </div>
            </div>

        </div>
    `;

    renderCrudTableRows(cfg);

    const modal = document.getElementById('crudModal');

    function openModal() {
        modal.classList.remove('hidden');
    }

    function closeModal() {
        modal.classList.add('hidden');
    }

    document.getElementById('btnTambahData').addEventListener('click', () => {
        state.editId = null;
        state.editRow = null;
        document.getElementById('crudForm').reset();
        document.getElementById('crudFormTitle').textContent = `Tambah ${cfg.title}`;
        document.getElementById('btnCrudSubmit').textContent = 'Simpan Data';
        openModal();
    });

    document.getElementById('btnCloseModal').addEventListener('click', closeModal);
    document.getElementById('btnCrudCancel').addEventListener('click', closeModal);

    modal.addEventListener('click', e => {
        if (e.target === modal) closeModal();
    });

    document.getElementById('crudSearch').addEventListener('input', e => {
        state.searchText = e.target.value;
        state.page = 1;
        renderCrudTableRows(cfg);
    });

    const filterEl = document.getElementById('crudFilter');
    if (filterEl) {
        filterEl.addEventListener('change', e => {
            state.tableFilter = e.target.value;
            state.page = 1;
            renderCrudTableRows(cfg);
        });
    }

    if (cfg.onLombaChange) {
        const lombaSel = document.querySelector('#crudForm [name="id_lomba"]');
        if (lombaSel) {
            lombaSel.addEventListener('change', () => updateDependentSelects(cfg, lombaSel.value));
            updateDependentSelects(cfg, lombaSel.value, state.editRow);
        }
    }

    document.getElementById('crudForm').addEventListener('submit', async e => {
        e.preventDefault();

        const fd = new FormData(e.target);
        const payload = {};
        cfg.fields.forEach(f => {
            payload[f.name] = fd.get(f.name) ?? '';
        });

        const btn = document.getElementById('btnCrudSubmit');
        btn.disabled = true;
        btn.textContent = 'Menyimpan...';

        try {
            const isEdit = state.editId !== null;
            const url = isEdit ? `${cfg.endpoint}/${state.editId}` : cfg.endpoint;

            const res = await apiFetch(url, {
                method: isEdit ? 'PUT' : 'POST',
                body: JSON.stringify(payload)
            });

            showToast(res.message || 'Data berhasil disimpan.', 'success');

            state.editId = null;
            state.editRow = null;

            closeModal();
            await refreshOptions();
            await renderCrudTab(root, key);

        } catch (err) {
            showToast(err.message, 'error');
            btn.disabled = false;
            btn.textContent = state.editId !== null ? 'Perbarui Data' : 'Simpan Data';
        }
    });
}

function buildFormFields(cfg, rowData) {
    const selectedLombaId = rowData?.id_lomba ?? getFilteredLombaOptions()[0]?.id_lomba ?? '';
    return cfg.fields.map(f => {
        const span = f.half ? 'col-span-1' : 'col-span-2';
        const val = rowData && rowData[f.name] !== undefined && rowData[f.name] !== null
            ? rowData[f.name]
            : (f.default !== undefined ? f.default : '');
        const reqMark = f.required ? '<span class="text-berry-500">*</span>' : '';
        const reqAttr = f.required ? 'required' : '';
        const cls = 'w-full px-3 py-2 rounded-xl border border-cream-300 bg-cream-50/70 text-xs text-matcha-900 placeholder:text-matcha-400 outline-none focus:bg-white focus:border-berry-400 focus:ring-2 focus:ring-berry-200/60 transition';

        if (f.type === 'select') {
            const opts = f.options(f.dependOnLomba ? selectedLombaId : undefined);
            return `
                <div class="${span}">
                    <label class="block text-[11px] font-bold text-matcha-700 mb-1">${esc(f.label)} ${reqMark}</label>
                    <select name="${f.name}" ${reqAttr} class="${cls}">
                        ${f.allowEmpty ? `<option value="">${esc(f.emptyLabel || '— Pilih —')}</option>` : ''}
                        ${opts.map(o => `<option value="${esc(o.value)}" ${String(o.value) === String(val) ? 'selected' : ''}>${esc(o.text)}</option>`).join('')}
                    </select>
                </div>
            `;
        }
        if (f.type === 'textarea') {
            return `
                <div class="${span}">
                    <label class="block text-[11px] font-bold text-matcha-700 mb-1">${esc(f.label)} ${reqMark}</label>
                    <textarea name="${f.name}" rows="2" ${reqAttr} placeholder="${esc(f.placeholder || '')}" class="${cls} resize-y">${esc(val)}</textarea>
                </div>
            `;
        }
        return `
            <div class="${span}">
                <label class="block text-[11px] font-bold text-matcha-700 mb-1">${esc(f.label)} ${reqMark}</label>
                <input type="${f.type}" name="${f.name}" value="${esc(val)}" ${f.step ? `step="${f.step}"` : ''} ${reqAttr} placeholder="${esc(f.placeholder || '')}" class="${cls}">
            </div>
        `;
    }).join('');
}

function updateDependentSelects(cfg, lombaId, rowData = null) {
    cfg.fields.filter(f => f.dependOnLomba).forEach(f => {
        const sel = document.querySelector(`#crudForm [name="${f.name}"]`);
        if (!sel) return;
        const currentVal = rowData ? rowData[f.name] : sel.value;
        const opts = f.options(lombaId);
        sel.innerHTML = (f.allowEmpty ? `<option value="">${esc(f.emptyLabel || '— Pilih —')}</option>` : '') +
            opts.map(o => `<option value="${esc(o.value)}" ${String(o.value) === String(currentVal) ? 'selected' : ''}>${esc(o.text)}</option>`).join('');
    });
}

function getFilteredCrudRows(cfg) {
    let rows = state.rows;
    if (cfg.filter && state.tableFilter) {
        rows = rows.filter(r => String(r[cfg.filter.key] ?? '') === String(state.tableFilter));
    }
    const q = state.searchText.trim().toLowerCase();
    if (q) {
        rows = rows.filter(r => Object.values(r).some(v => String(v ?? '').toLowerCase().includes(q)));
    }
    return rows;
}

function renderCrudTableRows(cfg) {
    const tbody = document.getElementById('crudTableBody');
    const pagEl = document.getElementById('crudPagination');
    const filtered = getFilteredCrudRows(cfg);
    const total = filtered.length;

    const perPage = state.perPage;
    const totalPages = perPage === 0 ? 1 : Math.max(1, Math.ceil(total / perPage));
    state.page = Math.max(1, Math.min(state.page, totalPages));
    const startIdx = perPage === 0 ? 0 : (state.page - 1) * perPage;
    const pageRows = perPage === 0 ? filtered : filtered.slice(startIdx, startIdx + perPage);

    if (!pageRows.length) {
        tbody.innerHTML = `<tr><td colspan="${cfg.columns.length + 1}" class="px-5 py-12 text-center text-xs text-matcha-400">Tidak ada data yang sesuai pencarian atau filter.</td></tr>`;
    } else {
        tbody.innerHTML = pageRows.map(r => {
            const id = r[cfg.pk];
            const label = r[cfg.labelKey] || `#${id}`;
            const isEditing = state.editId === id;
            return `
                <tr class="hover:bg-cream-50 transition-colors ${isEditing ? 'bg-berry-50/50' : ''}">
                    ${cfg.columns.map(c => `<td class="px-4 py-3.5 align-top">${c.render(r)}</td>`).join('')}
                    <td class="px-4 py-3.5 text-right whitespace-nowrap align-top">
                        <div class="inline-flex items-center gap-1.5">
                            <button type="button" onclick="startEdit('${state.activeTab}', ${id})" title="Edit data"
                                    class="p-1.5 rounded-lg text-matcha-700 bg-matcha-50 hover:bg-matcha-100 border border-matcha-200 transition-colors">
                                ${icon('edit', 'w-3.5 h-3.5')}
                            </button>
                            <button type="button" data-label="${esc(label)}" onclick="askDelete('${cfg.endpoint}', ${id}, this.dataset.label)" title="Hapus data"
                                    class="p-1.5 rounded-lg text-berry-700 bg-berry-50 hover:bg-berry-100 border border-berry-200 transition-colors">
                                ${icon('trash', 'w-3.5 h-3.5')}
                            </button>
                        </div>
                    </td>
                </tr>
            `;
        }).join('');
    }

    // Pagination footer
    const showStart = total === 0 ? 0 : startIdx + 1;
    const showEnd = total === 0 ? 0 : startIdx + pageRows.length;
    pagEl.innerHTML = `
        <div class="flex flex-wrap items-center gap-3">
            <span>Menampilkan <strong class="text-matcha-900">${showStart}–${showEnd}</strong> dari <strong class="text-matcha-900">${total}</strong></span>
            <div class="flex items-center gap-1">
                ${[8, 12, 25, 0].map(n => `
                    <button type="button" onclick="setPerPage(${n})"
                            class="px-2 py-0.5 rounded-md font-bold text-[11px] transition-colors ${perPage === n ? 'bg-matcha-700 text-white' : 'bg-white border border-cream-300 text-matcha-600 hover:bg-cream-200'}">
                        ${n === 0 ? 'Semua' : n}
                    </button>
                `).join('')}
            </div>
        </div>
        ${totalPages > 1 ? `
            <div class="flex items-center gap-1.5">
                <button type="button" onclick="gotoPage(${state.page - 1})" ${state.page <= 1 ? 'disabled' : ''}
                        class="px-2.5 py-1 rounded-lg bg-white border border-cream-300 font-bold text-matcha-700 hover:bg-cream-200 disabled:opacity-40 disabled:cursor-not-allowed">
                    &larr;
                </button>
                <span class="px-2 font-bold text-matcha-800">${state.page} / ${totalPages}</span>
                <button type="button" onclick="gotoPage(${state.page + 1})" ${state.page >= totalPages ? 'disabled' : ''}
                        class="px-2.5 py-1 rounded-lg bg-white border border-cream-300 font-bold text-matcha-700 hover:bg-cream-200 disabled:opacity-40 disabled:cursor-not-allowed">
                    &rarr;
                </button>
            </div>
        ` : ''}
    `;
}

function setPerPage(n) {
    state.perPage = n;
    state.page = 1;
    renderCrudTableRows(CRUD_CONFIG[state.activeTab]);
}

function gotoPage(p) {
    state.page = p;
    renderCrudTableRows(CRUD_CONFIG[state.activeTab]);
}

function startEdit(tabKey, id) {
    const cfg = CRUD_CONFIG[tabKey];
    const row = state.rows.find(r => r[cfg.pk] === id);
    if (!row) return;
    state.editId = id;
    state.editRow = row;

    document.getElementById('crudFormTitle').textContent = `Edit ${cfg.title}`;
    const badge = document.getElementById('crudModeBadge');
    badge.textContent = 'Edit';
    badge.className = 'text-[10px] font-bold uppercase px-2.5 py-0.5 rounded-full bg-berry-100 text-berry-700 border border-berry-200';
    document.getElementById('btnCrudSubmit').textContent = 'Perbarui Data';
    document.getElementById('btnCrudCancel').classList.remove('hidden');

    const form = document.getElementById('crudForm');
    if (cfg.onLombaChange && row.id_lomba) {
        const ls = form.querySelector('[name="id_lomba"]');
        if (ls) ls.value = row.id_lomba;
        updateDependentSelects(cfg, row.id_lomba, row);
    }
    cfg.fields.forEach(f => {
        const el = form.querySelector(`[name="${f.name}"]`);
        if (el) el.value = row[f.name] ?? '';
    });

    renderCrudTableRows(cfg);
    form.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function resetCrudForm(tabKey) {
    state.editId = null;
    state.editRow = null;
    renderCrudTab(document.getElementById('appRoot'), tabKey);
}

// ---------------------------------------------------------------------------
// PERHITUNGAN & HASIL — 1. Rekap Pendaftaran
// ---------------------------------------------------------------------------
async function renderRekapPendaftaran(root) {
    const res = await apiFetch(`/api/rekap/pendaftaran${periodQuery()}`);
    const d = res.data;

    root.innerHTML = `
        <div class="animate-fade space-y-5">
            <div>
                <h2 class="text-xl font-extrabold text-matcha-900">Rekap Pendaftaran</h2>
                <p class="text-xs text-matcha-500 mt-0.5">Ringkasan jumlah tim, peserta, kehadiran, dan status verifikasi pendaftaran.</p>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div class="bg-white rounded-2xl border border-cream-300 shadow-card p-5">
                    <div class="text-[11px] font-bold uppercase text-matcha-500">Total Tim Terdaftar</div>
                    <div class="text-3xl font-extrabold text-matcha-800 mt-1.5">${d.total_tim}</div>
                </div>
                <div class="bg-white rounded-2xl border border-cream-300 shadow-card p-5">
                    <div class="text-[11px] font-bold uppercase text-matcha-500">Total Peserta</div>
                    <div class="text-3xl font-extrabold text-berry-600 mt-1.5">${d.total_peserta}</div>
                </div>
                <div class="bg-white rounded-2xl border border-cream-300 shadow-card p-5">
                    <div class="text-[11px] font-bold uppercase text-matcha-500">Peserta Hadir</div>
                    <div class="text-3xl font-extrabold text-matcha-600 mt-1.5">${d.total_hadir}</div>
                </div>
            </div>

            <div class="flex flex-wrap gap-2.5">
                ${Object.entries(d.status_breakdown).map(([k, v]) => `
                    <div class="inline-flex items-center gap-2 bg-white border border-cream-300 rounded-2xl px-3.5 py-2 text-xs shadow-card">
                        ${statusBadge(k)}
                        <strong class="text-matcha-900">${v} tim</strong>
                    </div>
                `).join('')}
            </div>

            <div class="bg-white rounded-2xl border border-cream-300 shadow-card overflow-hidden">
                <div class="overflow-x-auto">
                    <table class="w-full text-left text-sm min-w-[740px]">
                        <thead class="bg-cream-100 text-matcha-600 text-[11px] uppercase tracking-wider border-b border-cream-200">
                            <tr>
                                <th class="px-5 py-3 font-bold">Kode Reg.</th>
                                <th class="px-4 py-3 font-bold">Tim &amp; Sekolah</th>
                                <th class="px-4 py-3 font-bold">Lomba</th>
                                <th class="px-4 py-3 font-bold">Anggota</th>
                                <th class="px-4 py-3 font-bold">Hadir</th>
                                <th class="px-4 py-3 font-bold">Tgl Daftar</th>
                                <th class="px-5 py-3 font-bold">Status</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y divide-cream-200/80">
                            ${d.teams.map(t => `
                                <tr class="hover:bg-cream-50">
                                    <td class="px-5 py-3 font-mono text-xs font-bold text-berry-700">${esc(t.kode_pendaftaran)}</td>
                                    <td class="px-4 py-3"><div class="font-bold text-matcha-900">${esc(t.nama_kelompok)}</div><div class="text-[11px] text-matcha-500">${esc(t.nama_sekolah)}</div></td>
                                    <td class="px-4 py-3 text-xs font-semibold text-matcha-700">${esc(t.nama_lomba)}</td>
                                    <td class="px-4 py-3 text-xs font-bold text-matcha-800">${t.jumlah_peserta} org</td>
                                    <td class="px-4 py-3 text-xs font-bold text-matcha-600">${t.jumlah_hadir} / ${t.jumlah_peserta}</td>
                                    <td class="px-4 py-3 text-xs text-matcha-600">${esc(t.tanggal_daftar)}</td>
                                    <td class="px-5 py-3">${statusBadge(t.status_pendaftaran)}</td>
                                </tr>
                            `).join('') || '<tr><td colspan="7" class="p-8 text-center text-xs text-matcha-400">Belum ada data.</td></tr>'}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    `;
}

// ---------------------------------------------------------------------------
// PERHITUNGAN & HASIL — 2. Rekap Penilaian
// ---------------------------------------------------------------------------
async function renderRekapPenilaian(root) {
    const res = await apiFetch(`/api/rekap/penilaian${periodQuery()}`);
    const sections = res.data;

    root.innerHTML = `
        <div class="animate-fade space-y-5">
            <div>
                <h2 class="text-xl font-extrabold text-matcha-900">Rekap Penilaian</h2>
                <p class="text-xs text-matcha-500 mt-0.5">Nilai setiap tim berdasarkan kriteria penilaian dan masing-masing juri.</p>
            </div>

            <div class="space-y-6">
                ${sections.map(sec => `
                    <div class="bg-white rounded-2xl border border-cream-300 shadow-card overflow-hidden">
                        <div class="px-6 py-4 border-b border-cream-200 flex flex-wrap items-center justify-between gap-2">
                            <div>
                                <span class="font-mono text-[10px] font-bold text-matcha-700 bg-matcha-100 border border-matcha-200 px-2 py-0.5 rounded-lg">${esc(sec.kode_lomba)}</span>
                                <h3 class="text-base font-extrabold text-matcha-900 mt-1">${esc(sec.nama_lomba)} (${sec.tahun})</h3>
                            </div>
                            <span class="text-xs font-semibold text-matcha-600">${sec.juri.length} juri • ${sec.kriteria.length} kriteria</span>
                        </div>
                        <div class="overflow-x-auto">
                            <table class="w-full text-left text-xs min-w-[760px]">
                                <thead class="bg-cream-100 text-matcha-600 uppercase tracking-wider border-b border-cream-200">
                                    <tr>
                                        <th class="px-4 py-3 font-bold">Tim</th>
                                        <th class="px-4 py-3 font-bold">Juri</th>
                                        ${sec.kriteria.map(k => `<th class="px-3 py-3 font-bold text-center">${esc(k.nama_kriteria)}<div class="text-[10px] font-normal text-matcha-500">(${fmtNum(k.bobot)}%)</div></th>`).join('')}
                                        <th class="px-3 py-3 font-bold text-center">Subtotal</th>
                                        <th class="px-4 py-3 font-bold text-center">Rata-rata</th>
                                    </tr>
                                </thead>
                                <tbody class="divide-y divide-cream-200/80">
                                    ${sec.rows.length ? sec.rows.map(row => {
                                        if (!row.per_juri.length) {
                                            return `<tr><td class="px-4 py-3 font-bold text-matcha-900">${esc(row.nama_kelompok)}</td><td colspan="${sec.kriteria.length + 3}" class="px-4 py-3 text-matcha-400 italic">Belum ada juri/nilai</td></tr>`;
                                        }
                                        return row.per_juri.map((pj, idx) => `
                                            <tr class="${idx === 0 ? 'border-t-2 border-cream-300' : ''} hover:bg-cream-50">
                                                ${idx === 0 ? `<td rowspan="${row.per_juri.length}" class="px-4 py-3 align-top bg-cream-50/70 font-bold text-matcha-900">${esc(row.nama_kelompok)}<div class="text-[10px] font-semibold text-berry-600 mt-0.5">Total: ${fmtNum(row.total_nilai)}</div></td>` : ''}
                                                <td class="px-4 py-2.5 text-matcha-800 font-medium">${esc(pj.nama_juri)}</td>
                                                ${sec.kriteria.map(k => {
                                                    const v = pj.nilai_kriteria[String(k.id_kriteria)];
                                                    return `<td class="px-3 py-2.5 text-center font-mono ${v !== null && v !== undefined ? 'text-matcha-900 font-bold' : 'text-matcha-300'}">${v !== null && v !== undefined ? fmtNum(v) : '—'}</td>`;
                                                }).join('')}
                                                <td class="px-3 py-2.5 text-center font-bold text-matcha-700">${fmtNum(pj.subtotal)}</td>
                                                <td class="px-4 py-2.5 text-center font-bold text-berry-600">${pj.rata_rata !== null ? fmtNum(pj.rata_rata) : '—'}</td>
                                            </tr>
                                        `).join('');
                                    }).join('') : `<tr><td colspan="${sec.kriteria.length + 4}" class="p-8 text-center text-matcha-400">Belum ada tim pada lomba ini.</td></tr>`}
                                </tbody>
                            </table>
                        </div>
                    </div>
                `).join('') || '<div class="bg-white rounded-2xl border border-cream-300 p-8 text-center text-xs text-matcha-400">Belum ada data penilaian.</div>'}
            </div>
        </div>
    `;
}

// ---------------------------------------------------------------------------
// PERHITUNGAN & HASIL — 3. Hasil Lomba
// ---------------------------------------------------------------------------
async function renderHasilLomba(root) {
    const res = await apiFetch(`/api/hasil${periodQuery()}`);
    const lombas = res.data;

    root.innerHTML = `
        <div class="animate-fade space-y-5">
            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                    <h2 class="text-xl font-extrabold text-matcha-900">Hasil Lomba &amp; Peringkat</h2>
                    <p class="text-xs text-matcha-500 mt-0.5">Nilai berbobot per kriteria dikurangi penalti KOMET untuk menentukan peringkat pemenang.</p>
                </div>
                <span class="text-[11px] font-bold bg-berry-50 text-berry-700 border border-berry-200 px-3.5 py-1.5 rounded-xl self-start sm:self-auto">
                    Nilai Akhir = Berbobot (0–100) + Penalti Tim
                </span>
            </div>

            <div class="space-y-6">
                ${lombas.map(l => {
                    const top3 = l.peringkat.filter(r => r.sudah_dinilai).slice(0, 3);
                    return `
                    <div class="bg-white rounded-2xl border border-cream-300 shadow-card overflow-hidden">
                        <div class="px-6 py-4 border-b border-cream-200 flex flex-wrap items-center justify-between gap-2">
                            <div>
                                <span class="font-mono text-[10px] font-bold text-berry-700 bg-berry-50 border border-berry-200 px-2 py-0.5 rounded-lg">${esc(l.kode_lomba)}</span>
                                <h3 class="text-base font-extrabold text-matcha-900 mt-1">${esc(l.nama_lomba)} — ${esc(l.nama_periode)}</h3>
                            </div>
                            <span class="text-xs text-matcha-600">Bobot: <strong>${fmtNum(l.total_bobot)}%</strong> • ${l.jumlah_juri} juri • ${l.jumlah_tim} tim</span>
                        </div>

                        ${top3.length ? `
                        <div class="grid grid-cols-1 md:grid-cols-3 gap-4 px-6 py-5 bg-cream-50 border-b border-cream-200">
                            ${top3.map(t => `
                                <div class="rounded-2xl p-4 border ${t.peringkat === 1 ? 'bg-berry-50 border-berry-300 shadow-sm' : t.peringkat === 2 ? 'bg-matcha-50 border-matcha-200' : 'bg-white border-cream-300'}">
                                    <div class="flex items-center justify-between">
                                        ${statusBadge(t.status_pemenang)}
                                        <span class="text-xs font-extrabold text-matcha-400">#${t.peringkat}</span>
                                    </div>
                                    <div class="font-extrabold text-matcha-900 mt-2.5">${esc(t.nama_kelompok)}</div>
                                    <div class="text-[11px] text-matcha-500">${esc(t.nama_sekolah)}</div>
                                    <div class="mt-3 pt-2.5 border-t border-black/5 flex items-baseline justify-between">
                                        <span class="text-[11px] font-semibold text-matcha-600">Nilai Akhir</span>
                                        <span class="text-2xl font-extrabold text-matcha-900">${fmtNum(t.nilai_akhir)}</span>
                                    </div>
                                </div>
                            `).join('')}
                        </div>` : ''}

                        <div class="overflow-x-auto">
                            <table class="w-full text-left text-sm min-w-[820px]">
                                <thead class="bg-cream-100 text-matcha-600 text-[11px] uppercase tracking-wider border-b border-cream-200">
                                    <tr>
                                        <th class="px-5 py-3 font-bold w-20">Rank</th>
                                        <th class="px-4 py-3 font-bold">Tim &amp; Sekolah</th>
                                        <th class="px-3 py-3 font-bold text-right">Total Mentah</th>
                                        <th class="px-3 py-3 font-bold text-right">Rata-rata</th>
                                        <th class="px-3 py-3 font-bold text-right">Berbobot</th>
                                        <th class="px-3 py-3 font-bold text-right">Penalti</th>
                                        <th class="px-4 py-3 font-bold text-right">Nilai Akhir</th>
                                        <th class="px-5 py-3 font-bold">Pemenang</th>
                                    </tr>
                                </thead>
                                <tbody class="divide-y divide-cream-200/80">
                                    ${l.peringkat.map(r => `
                                        <tr class="hover:bg-cream-50 ${r.peringkat === 1 ? 'bg-berry-50/35' : ''}">
                                            <td class="px-5 py-3.5 font-extrabold text-matcha-800">${r.peringkat ? `#${r.peringkat}` : '—'}</td>
                                            <td class="px-4 py-3.5">
                                                <div class="font-bold text-matcha-900">${esc(r.nama_kelompok)}</div>
                                                <div class="text-[11px] text-matcha-500">${esc(r.nama_sekolah)} • ${r.jumlah_anggota} anggota</div>
                                            </td>
                                            <td class="px-3 py-3.5 text-right font-mono text-xs text-matcha-700">${fmtNum(r.total_nilai_mentah)}</td>
                                            <td class="px-3 py-3.5 text-right font-mono text-xs text-matcha-700">${fmtNum(r.rata_rata_mentah)}</td>
                                            <td class="px-3 py-3.5 text-right font-mono text-xs font-bold text-matcha-700">${fmtNum(r.nilai_berbobot)}</td>
                                            <td class="px-3 py-3.5 text-right font-mono text-xs font-bold ${r.total_penalti < 0 ? 'text-berry-600' : 'text-matcha-300'}">${r.total_penalti}</td>
                                            <td class="px-4 py-3.5 text-right font-mono text-sm font-extrabold text-matcha-900">${fmtNum(r.nilai_akhir)}</td>
                                            <td class="px-5 py-3.5">${statusBadge(r.status_pemenang)}</td>
                                        </tr>
                                    `).join('') || '<tr><td colspan="8" class="p-8 text-center text-xs text-matcha-400">Belum ada tim pada lomba ini.</td></tr>'}
                                </tbody>
                            </table>
                        </div>
                    </div>
                    `;
                }).join('') || '<div class="bg-white rounded-2xl border border-cream-300 p-8 text-center text-xs text-matcha-400">Belum ada lomba.</div>'}
            </div>
        </div>
    `;
}

// ---------------------------------------------------------------------------
// PERHITUNGAN & HASIL — 4. Arsip Mathfest
// ---------------------------------------------------------------------------
async function renderArsip(root) {
    const query = state.arsipPeriode ? `?id_periode=${encodeURIComponent(state.arsipPeriode)}` : '';
    const res = await apiFetch(`/api/arsip${query}`);
    const { periodes, selected, summary, hasil_lomba, jadwal, juri, penalti } = res.data;
    if (selected) state.arsipPeriode = String(selected.id_periode);

    root.innerHTML = `
        <div class="animate-fade space-y-5">
            <div class="bg-white rounded-2xl border border-cream-300 shadow-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                    <h2 class="text-xl font-extrabold text-matcha-900">Arsip Mathfest</h2>
                    <p class="text-xs text-matcha-500 mt-0.5">Riwayat lomba berdasarkan periode tahun, terisolasi tanpa tercampur periode lain.</p>
                </div>
                <div class="flex items-center gap-2.5">
                    <label for="arsipSelect" class="text-xs font-bold text-matcha-600">Periode:</label>
                    <select id="arsipSelect" class="text-xs font-bold text-matcha-900 bg-cream-100 border border-cream-300 rounded-xl px-4 py-2 outline-none focus:border-berry-400">
                        ${periodes.map(p => `<option value="${p.id_periode}" ${selected && p.id_periode === selected.id_periode ? 'selected' : ''}>${esc(p.nama_periode)} (${p.tahun} • ${esc(p.status)})</option>`).join('')}
                    </select>
                </div>
            </div>

            ${selected ? `
                <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                    <div class="bg-white rounded-2xl border border-cream-300 p-4"><div class="text-[10px] font-bold uppercase text-matcha-500">Status</div><div class="mt-1.5">${statusBadge(selected.status)}</div></div>
                    <div class="bg-white rounded-2xl border border-cream-300 p-4"><div class="text-[10px] font-bold uppercase text-matcha-500">Lomba</div><div class="text-2xl font-extrabold text-matcha-900 mt-1">${summary.jumlah_lomba}</div></div>
                    <div class="bg-white rounded-2xl border border-cream-300 p-4"><div class="text-[10px] font-bold uppercase text-matcha-500">Tim</div><div class="text-2xl font-extrabold text-matcha-700 mt-1">${summary.jumlah_tim}</div></div>
                    <div class="bg-white rounded-2xl border border-cream-300 p-4"><div class="text-[10px] font-bold uppercase text-matcha-500">Peserta</div><div class="text-2xl font-extrabold text-berry-600 mt-1">${summary.jumlah_peserta}</div></div>
                    <div class="bg-white rounded-2xl border border-cream-300 p-4"><div class="text-[10px] font-bold uppercase text-matcha-500">Juri</div><div class="text-2xl font-extrabold text-matcha-600 mt-1">${summary.jumlah_juri}</div></div>
                    <div class="bg-white rounded-2xl border border-cream-300 p-4"><div class="text-[10px] font-bold uppercase text-matcha-500">Penalti</div><div class="text-2xl font-extrabold text-berry-600 mt-1">${summary.total_penalti}</div></div>
                </div>

                ${hasil_lomba.map(l => `
                    <div class="bg-white rounded-2xl border border-cream-300 shadow-card overflow-hidden">
                        <div class="px-6 py-4 border-b border-cream-200 flex items-center justify-between">
                            <div>
                                <span class="font-mono text-[10px] font-bold bg-cream-200 text-matcha-800 px-2 py-0.5 rounded-lg">${esc(l.kode_lomba)}</span>
                                <h3 class="font-extrabold text-matcha-900 mt-1">${esc(l.nama_lomba)}</h3>
                            </div>
                            <span class="text-xs text-matcha-500">${esc(l.jenjang)}</span>
                        </div>
                        <div class="overflow-x-auto">
                            <table class="w-full text-left text-xs min-w-[600px]">
                                <thead class="bg-cream-100 text-matcha-600 uppercase border-b border-cream-200">
                                    <tr><th class="px-5 py-2.5">Rank</th><th class="px-4 py-2.5">Tim</th><th class="px-4 py-2.5 text-right">Berbobot</th><th class="px-4 py-2.5 text-right">Penalti</th><th class="px-4 py-2.5 text-right">Nilai Akhir</th><th class="px-5 py-2.5">Status</th></tr>
                                </thead>
                                <tbody class="divide-y divide-cream-200/80">
                                    ${l.peringkat.map(r => `
                                        <tr class="hover:bg-cream-50">
                                            <td class="px-5 py-2.5 font-extrabold">${r.peringkat ? `#${r.peringkat}` : '—'}</td>
                                            <td class="px-4 py-2.5"><div class="font-bold text-matcha-900">${esc(r.nama_kelompok)}</div><div class="text-[10px] text-matcha-500">${esc(r.nama_sekolah)}</div></td>
                                            <td class="px-4 py-2.5 text-right font-mono">${fmtNum(r.nilai_berbobot)}</td>
                                            <td class="px-4 py-2.5 text-right font-mono text-berry-600 font-bold">${r.total_penalti}</td>
                                            <td class="px-4 py-2.5 text-right font-mono font-extrabold text-matcha-900">${fmtNum(r.nilai_akhir)}</td>
                                            <td class="px-5 py-2.5">${statusBadge(r.status_pemenang)}</td>
                                        </tr>
                                    `).join('') || '<tr><td colspan="6" class="p-6 text-center text-matcha-400">Tidak ada peserta pada lomba ini.</td></tr>'}
                                </tbody>
                            </table>
                        </div>
                    </div>
                `).join('')}

                <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
                    <div class="bg-white rounded-2xl border border-cream-300 shadow-card p-5">
                        <h3 class="text-sm font-extrabold text-matcha-900 mb-3">Arsip Jadwal (${jadwal.length})</h3>
                        <div class="space-y-2 text-xs">
                            ${jadwal.map(j => `<div class="rounded-xl bg-cream-50 border border-cream-200 p-3 flex justify-between gap-2"><div><div class="font-bold text-matcha-900">${esc(j.nama_kegiatan)}</div><div class="text-matcha-500">${esc(j.kode_lomba)} • ${esc(j.lokasi || '—')}</div></div><div class="text-right font-mono text-berry-600 font-semibold shrink-0">${esc(j.tanggal)}<br>${esc(j.waktu_mulai)}–${esc(j.waktu_selesai)}</div></div>`).join('') || '<p class="text-matcha-400">Tidak ada jadwal.</p>'}
                        </div>
                    </div>
                    <div class="bg-white rounded-2xl border border-cream-300 shadow-card p-5">
                        <h3 class="text-sm font-extrabold text-matcha-900 mb-3">Arsip Juri (${juri.length}) &amp; Penalti (${penalti.length})</h3>
                        <div class="space-y-2 text-xs mb-4">
                            ${juri.map(j => `<div class="flex justify-between rounded-xl bg-matcha-50 px-3 py-2 border border-matcha-200/70"><span class="font-bold text-matcha-800">${esc(j.nama_juri)}</span><span class="text-matcha-600 font-mono">${esc(j.kode_lomba)}</span></div>`).join('') || '<p class="text-matcha-400">Tidak ada juri.</p>'}
                        </div>
                        ${penalti.length ? `<div class="pt-3 border-t border-cream-200 space-y-1.5 text-xs">
                            ${penalti.map(p => `<div class="rounded-xl bg-berry-50 border border-berry-200 px-3 py-2 flex justify-between gap-2"><div><strong class="text-matcha-900">${esc(p.nama_lengkap)}</strong> <span class="text-matcha-500">(${esc(p.nama_kelompok)})</span><div class="text-berry-700">${esc(p.jenis_pelanggaran)}: ${esc(p.keterangan || '')}</div></div><span class="font-mono font-extrabold text-berry-700 shrink-0">${p.poin_penalti}</span></div>`).join('')}
                        </div>` : '<p class="text-xs text-matcha-400 pt-2 border-t border-cream-200">Tidak ada catatan penalti pada periode ini.</p>'}
                    </div>
                </div>
            ` : '<div class="bg-white rounded-2xl border border-cream-300 p-8 text-center text-sm text-matcha-500">Belum ada periode Mathfest.</div>'}
        </div>
    `;

    const sel = document.getElementById('arsipSelect');
    if (sel) {
        sel.addEventListener('change', (e) => {
            state.arsipPeriode = e.target.value;
            renderArsip(root);
        });
    }
}

// ---------------------------------------------------------------------------
// Initialization
// ---------------------------------------------------------------------------
document.addEventListener('DOMContentLoaded', async () => {
    document.getElementById('btnConfirmDelete').addEventListener('click', confirmDelete);

    document.getElementById('globalPeriodeFilter').addEventListener('change', async (e) => {
        state.globalPeriode = e.target.value;
        state.editId = null;
        state.editRow = null;
        state.tableFilter = '';
        state.page = 1;
        updateActivePeriodBadge();
        await renderActiveTab();
    });

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeDeleteModal();
            toggleMobileDrawer(false);
        }
    });

    renderSidebar();
    updateHeaderBreadcrumb();

    try {
        await refreshOptions();
        const active = state.options.periode.find(p => p.status === 'Aktif');
        if (active) {
            state.globalPeriode = String(active.id_periode);
            document.getElementById('globalPeriodeFilter').value = state.globalPeriode;
            updateActivePeriodBadge();
        }
        await switchTab('dashboard');
    } catch (err) {
        showToast(err.message, 'error');
    }
});
