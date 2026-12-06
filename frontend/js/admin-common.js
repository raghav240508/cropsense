(function () {
  'use strict';

  function esc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function formatTime(iso) {
    if (!iso) return 'Just now';
    const raw = String(iso).trim();
    const norm = (raw.includes('T') || raw.endsWith('Z')) ? raw : (raw.replace(' ', 'T') + 'Z');
    const d = new Date(norm);
    if (isNaN(d.getTime())) return raw.slice(0, 16).replace('T', ' ');
    return d.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  }

  function showAdminBanner(message, isError = true) {
    const el = document.getElementById('admGlobalBanner');
    if (!el) return;
    el.className = 'adm-toast ' + (isError ? 'err' : 'ok');
    el.style.display = 'block';
    el.textContent = message;
  }

  function redirectToAdminLogin(reason) {
    showAdminBanner(reason || 'Admin session expired. Redirecting to Sign In...', true);
    if (window.CropSenseShared && window.CropSenseShared.clearAuth) {
      window.CropSenseShared.clearAuth();
    }
    const nextPath = window.location.pathname + window.location.search;
    setTimeout(() => {
      window.location.replace('/login?next=' + encodeURIComponent(nextPath));
    }, 350);
  }

  async function adminFetch(url, options = {}) {
    const auth = window.CropSenseShared && window.CropSenseShared.getAuth();
    if (!auth || !auth.token || String(auth.token).startsWith('local-')) {
      redirectToAdminLogin('Admin session missing or expired. Redirecting to Sign In...');
      throw new Error('Admin session required.');
    }
    const headers = Object.assign({ 'Content-Type': 'application/json' }, options.headers || {});
    headers['Authorization'] = 'Bearer ' + auth.token;
    const resp = await fetch(url, Object.assign({ cache: 'no-store' }, options, { headers }));
    const data = await resp.json().catch(() => ({}));
    if (resp.status === 401 || resp.status === 403) {
      redirectToAdminLogin((data.detail || 'Admin session expired') + ' — redirecting to Sign In...');
      throw new Error(data.detail || `HTTP ${resp.status}`);
    }
    if (!resp.ok) {
      const msg = data.detail || `HTTP ${resp.status}`;
      showAdminBanner('Admin API error: ' + msg, true);
      throw new Error(msg);
    }
    return data;
  }

  function mountAdminShell(activeSlug, title, subtitle) {
    if (window.CropSenseShared && window.CropSenseShared.requireAdmin) {
      if (!window.CropSenseShared.requireAdmin()) return false;
    }
    const auth = window.CropSenseShared ? window.CropSenseShared.getAuth() : null;
    const user = (auth && auth.user) || { full_name: 'Raghav Admin', email: 'raghav24@gmail.com' };
    const main = document.querySelector('main.adm-wrap');
    if (!main) return true;

    const navItems = [
      { slug: 'overview', href: '/admin', label: '🛡️ Overview & Advisories' },
      { slug: 'ml', href: '/admin-ml', label: '🧠 ML Model Details' },
      { slug: 'api', href: '/admin-api', label: '⚡ API & Live Condition' },
      { slug: 'crops', href: '/admin-crops', label: '🌾 22-Crop Editor' }
    ];

    const header = document.createElement('section');
    header.className = 'adm-topbar';
    header.innerHTML = `
      <div class="adm-id-block">
        <div class="adm-avatar">${esc(String(user.full_name || 'A').charAt(0).toUpperCase())}</div>
        <div>
          <div class="adm-kicker">CROPSENSE ADMIN SUITE · MYSQL 8.0</div>
          <h1 class="adm-title">${esc(title)}</h1>
          <div class="adm-sub">${esc(subtitle)} · Signed in as ${esc(user.email || 'admin')}</div>
        </div>
      </div>
      <div class="adm-actions">
        <a href="/dashboard" class="adm-btn">Farmer View →</a>
        <button id="admGlobalSignOutBtn" class="adm-btn danger" type="button">Sign Out</button>
      </div>
    `;

    const subnav = document.createElement('nav');
    subnav.className = 'adm-subnav';
    subnav.setAttribute('aria-label', 'Admin workspace pages');
    subnav.innerHTML = navItems.map(it =>
      `<a href="${it.href}" class="adm-tab${it.slug === activeSlug ? ' active' : ''}">${it.label}</a>`
    ).join('');

    const banner = document.createElement('div');
    banner.id = 'admGlobalBanner';
    banner.className = 'adm-toast';
    banner.style.display = 'none';
    banner.style.marginBottom = '14px';

    main.prepend(banner);
    main.prepend(subnav);
    main.prepend(header);

    const signOutBtn = document.getElementById('admGlobalSignOutBtn');
    if (signOutBtn && window.CropSenseShared) {
      signOutBtn.addEventListener('click', window.CropSenseShared.signOut);
    }
    return true;
  }

  window.CropSenseAdmin = {
    esc,
    formatTime,
    showAdminBanner,
    adminFetch,
    mountAdminShell
  };
})();
