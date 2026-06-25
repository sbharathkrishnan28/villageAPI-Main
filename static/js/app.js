
    // ═══════════════════════════════════════════════
    // STATE & CONFIG
    // ═══════════════════════════════════════════════
    let allUsersCache = [];
    let dbSearchPage = 1;
    let dbSearchQ = '';
    let dbSearchState = '';

    // ═══════════════════════════════════════════════
    // SCREEN MANAGEMENT
    // ═══════════════════════════════════════════════
    function showScreen(id) {
      document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
      document.getElementById('screen-' + id).classList.add('active');
    }

    function showLogin(role) {
      showScreen('login');
      if (role === 'admin') {
        fillDemo('admin@villageapi.in', 'admin123');
      }
    }

    function showRegister() { showScreen('register'); }

    function goToPricing() {
      if (session.user) { showPage('pricing'); showScreen('app'); }
      else { showScreen('login'); }
    }

    // Helpers moved to api.js and auth.js

    // ═══════════════════════════════════════════════
    // APP SETUP
    // ═══════════════════════════════════════════════
    function enterApp() {
      const u = session.user;
      const greetingName = u.display_name || u.name || u.email;
      document.getElementById('userName').textContent = greetingName;
      document.getElementById('userPlan').textContent = u.plan;
      document.getElementById('userAvatar').textContent = greetingName[0].toUpperCase();

      // Start SSE Notifications
      startNotificationStream();

      // Star Rating Logic
      setupStarRating();

      // Fill settings fields pre-emptively
      if (document.getElementById('settingsName')) document.getElementById('settingsName').value = u.name || '';
      if (document.getElementById('settingsCompany')) document.getElementById('settingsCompany').value = u.company || '';
      if (document.getElementById('settingsDisplayName')) document.getElementById('settingsDisplayName').value = u.display_name || '';

      if (u.role === 'admin') {
        document.getElementById('nav-client').style.display = 'none';
        document.getElementById('nav-admin').style.display = 'block';
        showScreen('app');
        showPage('admin-dashboard');
      } else {
        document.getElementById('nav-client').style.display = 'block';
        document.getElementById('nav-admin').style.display = 'none';
        showScreen('app');
        showPage('overview');
      }
    }

    // ═══════════════════════════════════════════════
    // NOTIFICATIONS (SSE)
    // ═══════════════════════════════════════════════
    let sseSource = null;
    function startNotificationStream() {
      if (sseSource) sseSource.close();
      sseSource = new EventSource(`${API_BASE}/notifications/stream?api_key=${session.apiKey}`);
      sseSource.onmessage = (e) => {
        const data = JSON.parse(e.data);
        if (data.type === 'system') return; // Silent heartbeat
        toast(data.message, data.type || 'info');
      };
      sseSource.onerror = () => {
        console.error('SSE connection lost. Retrying in 10s…');
        sseSource.close();
        setTimeout(startNotificationStream, 10000);
      };
    }

    // ═══════════════════════════════════════════════
    // FEEDBACK
    // ═══════════════════════════════════════════════
    function setupStarRating() {
      const stars = document.querySelectorAll('#feedbackStars span');
      stars.forEach(s => {
        s.onclick = () => {
          const val = parseInt(s.dataset.val);
          document.getElementById('feedbackRating').value = val;
          stars.forEach((st, idx) => {
            st.classList.toggle('active', idx < val);
          });
        };
      });
      // Initial state
      stars.forEach((st, idx) => st.classList.toggle('active', idx < 5));
    }

    async function submitFeedback() {
      const rating = document.getElementById('feedbackRating').value;
      const message = document.getElementById('feedbackMessage').value;
      const page = document.querySelector('.nav-item.active')?.dataset.page || 'general';
      
      if (!message) return toast('Please enter a message', 'error');
      
      const res = await apiPost('/feedback', { rating, message, endpoint: page });
      if (res.ok) {
        toast('Thank you for your feedback!', 'success');
        closeModal('feedbackModal');
        document.getElementById('feedbackMessage').value = '';
      } else {
        toast('Failed to submit feedback', 'error');
      }
    }

    // ═══════════════════════════════════════════════
    // PAGE ROUTING
    // ═══════════════════════════════════════════════
    function showPage(pageId) {
      document.querySelectorAll('.page').forEach(p => p.style.display = 'none');
      const el = document.getElementById('page-' + pageId);
      if (el) el.style.display = 'block';

      document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
      document.querySelectorAll(`[data-page="${pageId}"]`).forEach(n => n.classList.add('active'));

      // Lazy-load page data
      const loaders = {
        'overview': loadOverview,
        'api-explorer': setupExplorer,
        'geo-explorer': loadGeoExplorer,
        'api-keys': loadApiKeys,
        'settings': loadSettings,
        'admin-dashboard': loadAdminDashboard,
        'admin-users': loadAdminUsers,
        'admin-analytics': loadAdminAnalytics,
        'admin-feedback': loadAdminFeedback,
        'admin-data': loadAdminData,
      };
      if (loaders[pageId]) loaders[pageId]();
    }

    // API helpers moved to api.js

    // ═══════════════════════════════════════════════
    // PAGE: OVERVIEW
    // ═══════════════════════════════════════════════
    async function loadOverview() {
      document.getElementById('overviewDate').textContent = new Date().toLocaleDateString('en-IN', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });

      try {
        const res = await apiGet('/profile');
        const d = await res.json();
        const usage = d.usage;

        document.getElementById('statToday').textContent = usage.today;
        document.getElementById('statTotal').textContent = usage.total;
        document.getElementById('statLimit').textContent = usage.daily_limit === -1 ? '∞' : usage.daily_limit.toLocaleString();
        document.getElementById('overviewApiKey').textContent = session.apiKey;

        const pct = usage.daily_limit === -1 ? 10 : Math.min(100, (usage.today / usage.daily_limit) * 100);
        document.getElementById('usageBarFill').style.width = pct + '%';
        document.getElementById('usageFraction').textContent = `${usage.today} / ${usage.daily_limit === -1 ? '∞' : usage.daily_limit}`;
        document.getElementById('usageRemain').textContent = usage.remaining === -1 ? 'Unlimited remaining' : `${usage.remaining} calls remaining`;
      } catch (e) { }

      const key = session.apiKey;
      document.getElementById('qsCurl').textContent = `curl -X GET "${API_BASE}/villages/autocomplete?q=Koyambedu" \\
  -H "X-API-Key: ${key}"`;

      document.getElementById('qsJs').textContent = `const res = await fetch(
  "${API_BASE}/villages/autocomplete?q=Koyambedu",
  { headers: { "X-API-Key": "${key}" } }
);
const data = await res.json();
console.log(data.suggestions);`;

      document.getElementById('qsPython').textContent = `import requests

response = requests.get(
  "${API_BASE}/villages/autocomplete",
  params={"q": "Koyambedu"},
  headers={"X-API-Key": "${key}"}
)
print(response.json())`;
    }

    function switchQSTab(el, tabId) {
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      document.querySelectorAll('.qs-tab').forEach(t => t.style.display = 'none');
      el.classList.add('active');
      document.getElementById('qs-' + tabId).style.display = 'block';
    }

    // ═══════════════════════════════════════════════
    // PAGE: API EXPLORER
    // ═══════════════════════════════════════════════
    const ENDPOINTS = [
      { label: 'Get All States', method: 'GET', path: '/states', params: [] },
      { label: 'Districts by State', method: 'GET', path: '/states/{state_id}/districts', params: [{ name: 'state_id', label: 'State ID', default: '27', tip: '27 = Tamil Nadu' }] },
      { label: 'Subdistricts', method: 'GET', path: '/districts/{district_id}/subdistricts', params: [{ name: 'district_id', label: 'District ID', default: '283', tip: 'Use an ID from districts call' }] },
      { label: 'Village Search', method: 'GET', path: '/villages/search', params: [{ name: 'q', label: 'Query', default: 'Chennai', tip: 'Min 2 chars' }] },
      { label: 'Autocomplete', method: 'GET', path: '/villages/autocomplete', params: [{ name: 'q', label: 'Query', default: 'Mum', tip: 'Min 2 chars' }, { name: 'limit', label: 'Limit', default: '10', tip: 'Max 20' }] },
      { label: 'Village Detail', method: 'GET', path: '/villages/{id}', params: [{ name: 'id', label: 'Village ID', default: '1', tip: 'Use an ID from search results' }] },
      { label: 'My Profile', method: 'GET', path: '/profile', params: [] },
      { label: 'Health Check', method: 'GET', path: '/health', params: [] },
    ];

    let activeEndpoint = 0;

    function setupExplorer() {
      const list = document.getElementById('endpointList');
      list.innerHTML = ENDPOINTS.map((ep, i) => `
    <div class="endpoint-item ${i === 0 ? 'active' : ''}" onclick="selectEndpoint(${i})">
      <span class="method-badge method-${ep.method.toLowerCase()}">${ep.method}</span>
      <span class="endpoint-path">${ep.path.replace(/{.*?}/g, m => '<span style="color:var(--saffron)">' + m + '</span>')}</span>
    </div>
  `).join('');
      selectEndpoint(0);
    }

    function selectEndpoint(i) {
      activeEndpoint = i;
      document.querySelectorAll('.endpoint-item').forEach((el, j) => el.classList.toggle('active', i === j));
      const ep = ENDPOINTS[i];
      const paramsEl = document.getElementById('explorerParams');
      if (ep.params.length === 0) {
        paramsEl.innerHTML = '<p class="text-sm text-dim mb-16">No parameters required.</p>';
      } else {
        paramsEl.innerHTML = ep.params.map(p => `
      <div class="form-group">
        <label class="form-label">${p.label} <span style="color:var(--slate);font-size:10px">${p.tip || ''}</span></label>
        <input class="form-input" id="exp-${p.name}" value="${p.default || ''}">
      </div>
    `).join('');
      }
    }

    async function runExplorer() {
      const ep = ENDPOINTS[activeEndpoint];
      let path = ep.path;
      const queryParams = {};

      for (const p of ep.params) {
        const val = document.getElementById('exp-' + p.name)?.value || p.default || '';
        if (path.includes('{' + p.name + '}')) {
          path = path.replace('{' + p.name + '}', val);
        } else {
          queryParams[p.name] = val;
        }
      }

      const qs = Object.keys(queryParams).length ? '?' + new URLSearchParams(queryParams) : '';
      const fullPath = path + qs;

      document.getElementById('explorerStatus').textContent = '⏳';
      document.getElementById('explorerMs').textContent = '';
      document.getElementById('explorerResponse').textContent = 'Loading…';

      const t0 = Date.now();
      try {
        const res = await apiGet(fullPath);
        const ms = Date.now() - t0;
        const data = await res.json();
        document.getElementById('explorerStatus').textContent = res.ok ? '✓ ' + res.status + ' OK' : '✗ ' + res.status;
        document.getElementById('explorerStatus').style.color = res.ok ? '#4ADE80' : '#FF4545';
        document.getElementById('explorerMs').textContent = ms + 'ms';
        document.getElementById('explorerResponse').textContent = JSON.stringify(data, null, 2);
      } catch (e) {
        document.getElementById('explorerStatus').textContent = '✗ Error';
        document.getElementById('explorerResponse').textContent = 'Request failed: ' + e.message + '\n\nMake sure the API server is running on localhost:5000';
      }
    }

    // ═══════════════════════════════════════════════
    // PAGE: GEOGRAPHIC EXPLORER
    // ═══════════════════════════════════════════════
    let explorerPath = []; // [{type, id, name}]

    async function loadGeoExplorer() {
      if (explorerPath.length === 0) {
        exploreRoot();
      }
      setupGlobalSearch();
    }

    function exploreRoot() {
      explorerPath = [];
      updateBreadcrumbs();
      renderExplorerGrid('States of India', '/states', 'states', 'state');
    }

    async function renderExplorerGrid(title, path, dataKey, type) {
      document.getElementById('explorerTitle').textContent = title;
      document.getElementById('explorerGrid').innerHTML = '<div class="text-center w-full py-40">Loading…</div>';
      document.getElementById('explorerTableContainer').style.display = 'none';
      document.getElementById('explorerGrid').style.display = 'grid';

      try {
        const res = await apiGet(path);
        const data = await res.json();
        const items = data[dataKey] || data.data || [];
        
        document.getElementById('explorerCount').textContent = `${items.length} ${type}s`;
        document.getElementById('explorerGrid').innerHTML = items.map(item => `
          <div class="explorer-item" onclick="drillDown('${type}', '${item.id || item.code}', '${item.name.replace(/'/g, "\\'")}')">
            <div class="explorer-item-icon">${type === 'state' ? '🏛️' : type === 'district' ? '🏙️' : '🏘️'}</div>
            <div class="explorer-item-name">${item.name}</div>
            ${item.subdistricts ? `<div class="explorer-item-meta">${item.subdistricts} districts</div>` : ''}
          </div>
        `).join('') || '<div class="text-dim text-center w-full">No items found</div>';
      } catch (e) {
        document.getElementById('explorerGrid').innerHTML = '<div class="error-msg">Failed to load data</div>';
      }
    }

    function drillDown(type, id, name) {
      explorerPath.push({ type, id, name });
      updateBreadcrumbs();

      if (type === 'state') {
        renderExplorerGrid(`Districts of ${name}`, `/states/${id}/districts`, 'data', 'district');
      } else if (type === 'district') {
        renderExplorerGrid(`Sub-districts of ${name}`, `/districts/${id}/subdistricts`, 'data', 'subdistrict');
      } else if (type === 'subdistrict') {
        renderVillagesTable(id, name);
      }
    }

    async function renderVillagesTable(subid, name) {
      document.getElementById('explorerTitle').textContent = `Villages in ${name}`;
      document.getElementById('explorerGrid').style.display = 'none';
      document.getElementById('explorerTableContainer').style.display = 'block';
      document.getElementById('explorerVillagesTable').innerHTML = '<tr><td colspan="4" class="text-center">Loading…</td></tr>';

      const res = await apiGet(`/subdistricts/${subid}/villages?per_page=50`);
      const data = await res.json();
      const villages = data.data || [];
      
      document.getElementById('explorerCount').textContent = `${villages.length} villages`;
      document.getElementById('explorerVillagesTable').innerHTML = villages.map(v => `
        <tr>
          <td style="font-weight:500">${v.name}</td>
          <td class="text-dim">${v.subdistrict}</td>
          <td class="text-dim">${v.district}</td>
          <td><button class="btn btn-ghost btn-sm" onclick="copyText('${v.formatted_address.replace(/'/g, "\\'")}')">📋 Copy</button></td>
        </tr>
      `).join('') || '<tr><td colspan="4" class="text-center">No villages found</td></tr>';
    }

    function updateBreadcrumbs() {
      const el = document.getElementById('explorerBreadcrumbs');
      let html = '<span onclick="exploreRoot()">India</span>';
      explorerPath.forEach((p, i) => {
        html += `<span onclick="jumpToBreadcrumb(${i})">${p.name}</span>`;
      });
      el.innerHTML = html;
    }

    function jumpToBreadcrumb(index) {
      const p = explorerPath[index];
      explorerPath = explorerPath.slice(0, index + 1);
      explorerPath.pop(); // Remove it so drillDown can re-add it
      drillDown(p.type, p.id, p.name);
    }

    function setupGlobalSearch() {
      const input = document.getElementById('globalSearchInput');
      const results = document.getElementById('globalSearchResults');

      input.addEventListener('input', async function() {
        const q = this.value.trim();
        if (q.length < 2) { results.classList.remove('open'); return; }
        
        const res = await apiGet(`/villages/autocomplete?q=${encodeURIComponent(q)}&limit=8`);
        const data = await res.json();
        
        if (!data.suggestions?.length) { results.classList.remove('open'); return; }
        
        results.innerHTML = data.suggestions.map(s => `
          <div class="autocomplete-item" onclick="copyText('${s.formatted_address.replace(/'/g, "\\'")}'); toast('Address copied!', 'success');">
            <div class="autocomplete-item-name">${s.label}</div>
            <div class="autocomplete-item-addr">${s.district}, ${s.state}</div>
          </div>
        `).join('');
        results.classList.add('open');
      });

      document.addEventListener('click', e => {
        if (!e.target.closest('.demo-container')) results.classList.remove('open');
      });
    }

    // ═══════════════════════════════════════════════
    // PAGE: API KEYS
    // ═══════════════════════════════════════════════
    async function loadApiKeys() {
      const res = await apiGet('/profile');
      const d = await res.json();
      document.getElementById('keysApiKey').textContent = d.api_key || session.apiKey;

      // Get secret from session data
      const secretEl = document.getElementById('keysApiSecret');
      secretEl.dataset.val = session.user.api_secret || '(login again to view)';

      document.getElementById('keysExamples').textContent =
        `# cURL
curl -H "X-API-Key: ${session.apiKey}" \\
  "${API_BASE}/villages/search?q=Nagar"

# JavaScript
fetch("${API_BASE}/villages/autocomplete?q=Delhi", {
  headers: { "X-API-Key": "${session.apiKey}" }
}).then(r => r.json()).then(console.log);

# Python
import requests
r = requests.get("${API_BASE}/states",
  headers={"X-API-Key": "${session.apiKey}"})
print(r.json())`;
    }

    function toggleSecret(el) {
      el.style.filter = el.style.filter ? '' : 'blur(4px)';
      if (!el.style.filter) el.textContent = el.dataset.val || '(not available)';
      else el.textContent = '••••••••••••••••••••••••••••••••';
    }

    async function rotateApiKey() {
      if (!confirm('This will invalidate your current API key immediately. Continue?')) return;
      const res = await apiPost('/keys/rotate', {});
      const d = await res.json();
      session.apiKey = d.new_api_key;
      toast('API key rotated!', 'success');
      if (document.getElementById('page-api-keys').style.display !== 'none') loadApiKeys();
      if (document.getElementById('page-overview').style.display !== 'none') loadOverview();
    }

    // ═══════════════════════════════════════════════
    // PAGE: SETTINGS
    // ═══════════════════════════════════════════════
    async function loadSettings() {
      const res = await apiGet('/profile');
      const d = await res.json();
      document.getElementById('settingsName').value = d.name || '';
      document.getElementById('settingsCompany').value = d.company || '';
      document.getElementById('settingsDisplayName').value = d.display_name || '';
      document.getElementById('settingsNotifPrefs').value = d.notification_prefs || 'all';
      document.getElementById('settingsPageSize').value = d.default_page_size || '10';
      document.getElementById('settingsMaskedKey').textContent = (d.api_key || '••••').slice(0, 8) + '••••••••';
      document.getElementById('settingsLastLogin').textContent = d.last_login ? `Last login: ${new Date(d.last_login).toLocaleString()}` : 'Last login: Just now';
    }

    async function updateProfile() {
      const name = document.getElementById('settingsName').value;
      const company = document.getElementById('settingsCompany').value;
      const display_name = document.getElementById('settingsDisplayName').value;
      
      const res = await apiPut('/profile', { name, company, display_name });
      if (res.ok) {
        session.user.name = name;
        session.user.company = company;
        session.user.display_name = display_name;
        document.getElementById('userName').textContent = display_name || name || session.user.email;
        toast('Profile updated!', 'success');
      } else {
        toast('Failed to update profile', 'error');
      }
    }

    async function updatePreferences() {
      const notification_prefs = document.getElementById('settingsNotifPrefs').value;
      const default_page_size = parseInt(document.getElementById('settingsPageSize').value);
      
      const res = await apiPut('/profile', { notification_prefs, default_page_size });
      if (res.ok) {
        session.user.notification_prefs = notification_prefs;
        session.user.default_page_size = default_page_size;
        toast('Preferences saved!', 'success');
      } else {
        toast('Failed to save preferences', 'error');
      }
    }

    function exportLogs() {
      window.open(`${API_BASE}/logs/export?api_key=${session.apiKey}`, '_blank');
    }

    // ═══════════════════════════════════════════════
    // PAGE: ADMIN DASHBOARD
    // ═══════════════════════════════════════════════
    async function loadAdminDashboard() {
      try {
        const res = await adminGet('/admin/dashboard');
        const data = await res.json();
        const { overview, analytics } = data;

        document.getElementById('adm-villages').textContent = "564,398";
        document.getElementById('adm-users').textContent = overview.total_users;
        document.getElementById('adm-today').textContent = overview.requests_today;
        document.getElementById('adm-total').textContent = overview.total_requests;
        document.getElementById('adm-states').textContent = "29";
        document.getElementById('adm-districts').textContent = "530";

        // Daily chart
        renderBarChart('dailyChart', analytics.daily_requests, 'day', 'count');

        // Top endpoints
        document.getElementById('topEndpointsTable').innerHTML = analytics.top_endpoints.map(e => `
      <tr>
        <td class="mono" style="font-size:12px">${e.endpoint}</td>
        <td>${e.count}</td>
        <td>${Math.round(e.avg_ms)}ms</td>
      </tr>
    `).join('') || '<tr><td colspan="3" class="text-center">No data yet</td></tr>';
      } catch (e) {
        console.error('Admin dashboard error:', e);
      }
    }

    function renderBarChart(containerId, data, labelKey, valueKey) {
      const container = document.getElementById(containerId);
      if (!data || !data.length) { container.innerHTML = '<span class="text-dim text-sm">No data</span>'; return; }
      const max = Math.max(...data.map(d => d[valueKey]));
      container.innerHTML = data.map(d => {
        const pct = max > 0 ? Math.max(4, (d[valueKey] / max) * 100) : 4;
        const label = d[labelKey]?.slice(-5) || d[labelKey];
        return `
      <div class="bar-col">
        <div class="bar-val">${d[valueKey]}</div>
        <div class="bar" style="height:${pct}%" title="${d[labelKey]}: ${d[valueKey]}"></div>
        <div class="bar-label">${label}</div>
      </div>
    `;
      }).join('');
    }

    // ═══════════════════════════════════════════════
    // PAGE: ADMIN USERS
    // ═══════════════════════════════════════════════
    async function loadAdminUsers() {
      const res = await adminGet('/admin/users?per_page=50');
      const data = await res.json();
      allUsersCache = data.data || [];
      renderUsersTable(allUsersCache);
    }

    function renderUsersTable(users) {
      document.getElementById('usersTableBody').innerHTML = users.map(u => `
    <tr>
      <td>
        <div style="font-weight:500">${u.name || '—'}</div>
        <div style="font-size:11px;color:var(--slate)">${u.email}</div>
      </td>
      <td>${u.company || '—'}</td>
      <td><span class="badge badge-${u.plan}">${u.plan}</span></td>
      <td><span class="badge ${u.is_active ? 'badge-active' : 'badge-inactive'}">${u.is_active ? 'Active' : 'Suspended'}</span></td>
      <td class="mono">${u.requests_today || 0}</td>
      <td class="mono">${u.requests_total || 0}</td>
      <td>
        <button class="btn btn-ghost btn-sm" onclick='openEditUser(${JSON.stringify(u)})'>Edit</button>
      </td>
    </tr>
  `).join('') || '<tr><td colspan="7" style="text-align:center;color:var(--slate);padding:40px">No users found</td></tr>';
    }

    function filterUsers(q) {
      const filtered = allUsersCache.filter(u =>
        (u.email || '').toLowerCase().includes(q.toLowerCase()) ||
        (u.name || '').toLowerCase().includes(q.toLowerCase()) ||
        (u.company || '').toLowerCase().includes(q.toLowerCase())
      );
      renderUsersTable(filtered);
    }

    function openEditUser(user) {
      document.getElementById('editUserId').value = user.id;
      document.getElementById('editName').value = user.name || '';
      document.getElementById('editPlan').value = user.plan;
      document.getElementById('editStatus').value = user.is_active;
      openModal('editUserModal');
    }

    async function saveUser() {
      const id = document.getElementById('editUserId').value;
      const plan = document.getElementById('editPlan').value;
      const is_active = parseInt(document.getElementById('editStatus').value);
      const name = document.getElementById('editName').value;

      const res = await fetch(API_BASE + `/admin/users/${id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + session.adminToken },
        body: JSON.stringify({ plan, is_active, name })
      });

      if (res.ok) {
        toast('User updated successfully', 'success');
        closeModal('editUserModal');
        loadAdminUsers();
      } else {
        toast('Failed to update user', 'error');
      }
    }

    // ═══════════════════════════════════════════════
    // PAGE: ADMIN ANALYTICS
    // ═══════════════════════════════════════════════
    async function loadAdminFeedback() {
      const res = await apiGet('/admin/feedback');
      const data = await res.json();
      const tbody = document.getElementById('adminFeedbackTable');
      tbody.innerHTML = data.feedback.map(f => `
        <tr>
          <td><div class="text-sm font-medium">${f.name}</div><div class="text-xs text-dim">${f.email}</div></td>
          <td>${'⭐'.repeat(f.rating)}</td>
          <td style="max-width:300px; white-space:normal">${f.message}</td>
          <td class="text-xs text-dim">${f.endpoint}</td>
          <td class="text-xs">${new Date(f.created_at).toLocaleDateString()}</td>
        </tr>
      `).join('') || '<tr><td colspan="5" class="text-center">No feedback yet</td></tr>';
    }

    async function sendBroadcast() {
      const message = document.getElementById('broadcastMessage').value;
      if (!message) return toast('Please enter a message', 'error');
      
      const res = await apiPost('/admin/broadcast', { message });
      if (res.ok) {
        toast('Broadcast sent successfully!', 'success');
        document.getElementById('broadcastMessage').value = '';
      } else {
        toast('Failed to send broadcast', 'error');
      }
    }

    async function loadAdminAnalytics() {
      const res = await adminGet('/admin/analytics');
      const data = await res.json();

      renderBarChart('analyticsChart', data.daily_requests, 'day', 'count');

      document.getElementById('topUsersTable').innerHTML = (data.top_users || []).map(u => `
    <tr>
      <td style="font-size:12px">${u.email}</td>
      <td><span class="badge badge-${u.plan}">${u.plan}</span></td>
      <td class="mono">${u.requests_total}</td>
    </tr>
  `).join('') || '<tr><td colspan="3" style="text-align:center;color:var(--slate)">No data</td></tr>';

      document.getElementById('endpointPerfTable').innerHTML = (data.top_endpoints || []).map(e => {
        const health = e.avg_ms < 50 ? '🟢 Fast' : e.avg_ms < 150 ? '🟡 OK' : '🔴 Slow';
        return `<tr>
      <td class="mono" style="font-size:12px">${e.endpoint}</td>
      <td>${e.count}</td>
      <td>${Math.round(e.avg_ms)}ms</td>
      <td>${health}</td>
    </tr>`;
      }).join('');
    }

    // ═══════════════════════════════════════════════
    // PAGE: ADMIN DATA BROWSER
    // ═══════════════════════════════════════════════
    async function loadAdminData() {
      // Load states for filter dropdown
      try {
        const res = await apiGet('/states');
        const data = await res.json();
        const dbSel = document.getElementById('dataBrowserState');
        dbSel.innerHTML = '<option value="">All States</option>';
        data.data.forEach(s => dbSel.innerHTML += `<option value="${s.id}">${s.name}</option>`);
      } catch (e) { }
    }

    async function dataBrowserSearch(page = 1) {
      dbSearchPage = page;
      dbSearchQ = document.getElementById('dataBrowserQ').value.trim();
      dbSearchState = document.getElementById('dataBrowserState').value;

      if (dbSearchQ.length < 2) { toast('Enter at least 2 characters', 'error'); return; }

      const params = new URLSearchParams({ q: dbSearchQ, page, per_page: 20 });
      if (dbSearchState) params.append('state_id', dbSearchState);

      const res = await apiGet(`/villages/search?${params}`);
      const data = await res.json();

      document.getElementById('dataBrowserResults').innerHTML = data.data.map((v, i) => `
    <tr>
      <td class="mono text-dim" style="font-size:11px">${(page - 1) * 20 + i + 1}</td>
      <td style="font-weight:500">${v.name}</td>
      <td>${v.subdistrict}</td>
      <td>${v.district}</td>
      <td>${v.state}</td>
      <td style="font-size:12px;color:var(--slate)">${v.formatted_address}</td>
    </tr>
  `).join('') || '<tr><td colspan="6" style="text-align:center;color:var(--slate);padding:32px">No results</td></tr>';

      const pg = data.pagination;
      document.getElementById('dataBrowserPagination').innerHTML = `
    <span>${pg.total} results found</span>
    <div style="display:flex;gap:8px">
      ${pg.has_prev ? `<button class="btn btn-ghost btn-sm" onclick="dataBrowserSearch(${page - 1})">← Prev</button>` : ''}
      <span>Page ${pg.page} / ${pg.total_pages}</span>
      ${pg.has_next ? `<button class="btn btn-ghost btn-sm" onclick="dataBrowserSearch(${page + 1})">Next →</button>` : ''}
    </div>
  `;
    }

    // ═══════════════════════════════════════════════
    // MODAL HELPERS
    // ═══════════════════════════════════════════════
    function openModal(id) { document.getElementById(id).classList.add('open'); }
    function closeModal(id) { document.getElementById(id).classList.remove('open'); }

    // ═══════════════════════════════════════════════
    // TOAST
    // ═══════════════════════════════════════════════
    function toast(msg, type = 'info') {
      const icons = { success: '✓', error: '✗', info: 'ℹ' };
      const el = document.createElement('div');
      el.className = `toast toast-${type}`;
      el.innerHTML = `<span>${icons[type]}</span><span>${msg}</span>`;
      document.getElementById('toastContainer').appendChild(el);
      setTimeout(() => el.remove(), 3500);
    }

    // ═══════════════════════════════════════════════
    // COPY
    // ═══════════════════════════════════════════════
    function copyText(text) {
      navigator.clipboard.writeText(text).then(() => toast('Copied!', 'success'));
    }

    // ═══════════════════════════════════════════════
    // BOOT
    // ═══════════════════════════════════════════════
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape') {
        document.querySelectorAll('.modal-overlay.open').forEach(m => m.classList.remove('open'));
      }
    });

    // Close modals on overlay click
    document.querySelectorAll('.modal-overlay').forEach(overlay => {
      overlay.addEventListener('click', e => {
        if (e.target === overlay) overlay.classList.remove('open');
      });
    });

    // Enter key on login
    document.getElementById('loginPassword')?.addEventListener('keydown', e => {
      if (e.key === 'Enter') doLogin();
    });
  