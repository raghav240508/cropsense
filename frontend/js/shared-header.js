(function () {
  'use strict';

  const HEADER_TR = {
    en: { home: 'Home', crop: 'Crop Recommendation', ai: 'AI Crop Search', health: 'API Health', login: 'Login', dashboard: 'Dashboard' },
    te: { home: 'హోమ్', crop: 'పంట సిఫార్సు', ai: 'AI పంట శోధన', health: 'API స్థితి', login: 'లాగిన్', dashboard: 'డ్యాష్‌బోర్డ్' },
    hi: { home: 'होम', crop: 'फ़सल सिफ़ारिश', ai: 'AI फ़सल खोज', health: 'API स्वास्थ्य', login: 'लॉगिन', dashboard: 'डैशबोर्ड' }
  };

  const DEFAULT_FIELDS = {
    N: 90,
    P: 42,
    K: 43,
    ph: 6.5,
    temperature: 20.88,
    humidity: 82,
    rainfall: 202.94,
    crop: 'rice',
    confidence: 0.9
  };

  function getAuth() {
    try {
      const raw = localStorage.getItem('cs_auth_session');
      return raw ? JSON.parse(raw) : null;
    } catch (e) {
      return null;
    }
  }

  function isAuthenticated() {
    const auth = getAuth();
    return Boolean(auth && auth.user && (auth.user.email || auth.user.full_name));
  }

  function isAdmin() {
    const auth = getAuth();
    const role = auth && auth.user ? String(auth.user.role || '').toLowerCase() : '';
    const email = auth && auth.user ? String(auth.user.email || '').trim().toLowerCase() : '';
    return Boolean(isAuthenticated() && role === 'admin' && email === 'raghav24@gmail.com');
  }

  function requireAdmin(targetUrl) {
    if (!isAuthenticated()) {
      const nextPath = targetUrl || (window.location.pathname + window.location.search);
      document.documentElement.style.visibility = 'hidden';
      window.location.replace(loginRedirectUrl(nextPath));
      return false;
    }
    if (!isAdmin()) {
      document.documentElement.style.visibility = 'hidden';
      window.location.replace('/dashboard');
      return false;
    }
    return true;
  }

  function setAuth(session) {
    try {
      localStorage.setItem('cs_auth_session', JSON.stringify(session));
    } catch (e) {}
    syncAuthUi();
  }

  function clearAuth() {
    try {
      localStorage.removeItem('cs_auth_session');
      localStorage.removeItem('cs_field_state');
    } catch (e) {}
    syncAuthUi();
  }

  function currentUserEmail() {
    const auth = getAuth();
    return auth && auth.user && auth.user.email ? String(auth.user.email).trim().toLowerCase() : '';
  }

  function fieldStateStorageKey() {
    const em = currentUserEmail();
    return em ? `cs_field_state::${em}` : 'cs_field_state::guest';
  }

  function loginRedirectUrl(target) {
    if (!target || target === '/login' || target === '/login.html') return '/login';
    return '/login?next=' + encodeURIComponent(target);
  }

  function requireAuth(targetUrl) {
    if (isAuthenticated()) return true;
    const nextPath = targetUrl || (window.location.pathname + window.location.search);
    document.documentElement.style.visibility = 'hidden';
    window.location.replace(loginRedirectUrl(nextPath));
    return false;
  }

  function getLang() {
    try {
      return localStorage.getItem('cs_lang') || 'en';
    } catch (e) {
      return 'en';
    }
  }

  function setLang(code) {
    const valid = ['en', 'te', 'hi'].includes(code) ? code : 'en';
    try {
      localStorage.setItem('cs_lang', valid);
    } catch (e) {}
    document.documentElement.lang = valid;
    const gSel = document.getElementById('globalLangSelect');
    const mSel = document.getElementById('mobileLangSelect');
    if (gSel && gSel.value !== valid) gSel.value = valid;
    if (mSel && mSel.value !== valid) mSel.value = valid;
    applyHeaderLang(valid);
    if (window.CropSenseI18n && window.CropSenseI18n.apply) {
      window.CropSenseI18n.apply(valid);
    }
    try {
      window.dispatchEvent(new CustomEvent('cs:langchange', { detail: { lang: valid } }));
    } catch (e) {}
    return valid;
  }

  function getFieldState() {
    try {
      const raw = localStorage.getItem(fieldStateStorageKey());
      if (!raw) return { ...DEFAULT_FIELDS };
      return { ...DEFAULT_FIELDS, ...JSON.parse(raw) };
    } catch (e) {
      return { ...DEFAULT_FIELDS };
    }
  }

  function saveFieldState(patch) {
    const next = { ...getFieldState(), ...(patch || {}) };
    try {
      localStorage.setItem(fieldStateStorageKey(), JSON.stringify(next));
    } catch (e) {}
    return next;
  }

  function logUserInput(entry) {
    try {
      const email = currentUserEmail();
      if (!email) return;
      const raw = localStorage.getItem('cs_user_activity_v1');
      const items = raw ? JSON.parse(raw) : [];
      items.unshift({
        id: Date.now() + '-' + Math.random().toString(36).slice(2, 6),
        kind: (entry && entry.kind) || 'input',
        title: (entry && entry.title) || 'User Input',
        detail: (entry && entry.detail) || '',
        crop: (entry && entry.crop) || '',
        fields: (entry && entry.fields) || null,
        user_email: email,
        created_at: new Date().toISOString()
      });
      localStorage.setItem('cs_user_activity_v1', JSON.stringify(items.slice(0, 120)));
    } catch (e) {}
  }

  function getUserActivity(userEmail) {
    try {
      const targetEmail = String(userEmail || currentUserEmail() || '').trim().toLowerCase();
      if (!targetEmail) return [];
      const raw = localStorage.getItem('cs_user_activity_v1');
      const items = raw ? JSON.parse(raw) : [];
      return items.filter(it => it && it.user_email && String(it.user_email).trim().toLowerCase() === targetEmail);
    } catch (e) {
      return [];
    }
  }

  function logLocalPrediction(payload) {
    try {
      const email = currentUserEmail();
      if (!email) return;
      const raw = localStorage.getItem('cs_mysql_db_v1');
      const db = raw ? JSON.parse(raw) : { users: [], predictions: [], crop_statuses: [], teams: [] };
      db.predictions = db.predictions || [];
      db.predictions.unshift({
        user_email: email,
        nitrogen: Math.round(Number(payload.N) || 0),
        phosphorus: Math.round(Number(payload.P) || 0),
        potassium: Math.round(Number(payload.K) || 0),
        soil_ph: Number(payload.ph || 6.5).toFixed(1),
        rainfall: Math.round(Number(payload.rainfall) || 0),
        temperature: Number(payload.temperature || 20.88),
        humidity: Number(payload.humidity || 82),
        predicted_crop: payload.crop || 'rice',
        confidence_score: payload.confidence || 0.9,
        created_at: new Date().toISOString()
      });
      localStorage.setItem('cs_mysql_db_v1', JSON.stringify(db));
    } catch (e) {}
  }

  function getLocalPredictions(userEmail) {
    try {
      const targetEmail = String(userEmail || currentUserEmail() || '').trim().toLowerCase();
      if (!targetEmail) return [];
      const raw = localStorage.getItem('cs_mysql_db_v1');
      const db = raw ? JSON.parse(raw) : {};
      return (db.predictions || []).filter(p => p && p.user_email && String(p.user_email).trim().toLowerCase() === targetEmail);
    } catch (e) {
      return [];
    }
  }

  function detectActivePage() {
    const p = (window.location.pathname || '/').toLowerCase();
    if (p.includes('admin')) return 'admin';
    if (p.includes('api-health')) return 'health';
    if (p.includes('crop-recommendation')) return 'crop';
    if (p.includes('ai-crop-search')) return 'ai';
    if (p.includes('dashboard')) return 'dashboard';
    if (p.includes('login')) return 'login';
    return 'home';
  }

  function loginHref() {
    return isAuthenticated() ? '/dashboard' : '/login';
  }

  function guardedHref(targetPath) {
    return isAuthenticated() ? targetPath : loginRedirectUrl(targetPath);
  }

  function mountHeader() {
    const active = document.body.dataset.page || detectActivePage();
    if (active === 'admin') {
      if (!requireAdmin()) return;
    } else if (active === 'crop' || active === 'ai' || active === 'dashboard') {
      if (!requireAuth()) return;
    }
    if (document.getElementById('topHud')) return;

    const lHref = loginHref();
    const cropHref = guardedHref('/crop-recommendation');
    const aiHref = guardedHref('/ai-crop-search');
    const isAccountTab = active === 'login' || active === 'dashboard' || active === 'admin';

    const header = document.createElement('header');
    header.id = 'topHud';
    header.innerHTML = `
      <a href="/" id="brandHomeBtn" class="hud-brand" aria-label="CropSense Home">
        <span class="hud-dot"></span>
        <span>CropSense</span>
      </a>
      <nav aria-label="Primary navigation">
        <ul id="navLinks">
          <li><a href="/" class="nav-link-btn${active === 'home' ? ' active' : ''}" id="navHomeBtn">Home</a></li>
          <li><a href="${cropHref}" data-target="/crop-recommendation" class="nav-link-btn${active === 'crop' ? ' active' : ''}" id="navCropRecBtn">Crop Recommendation</a></li>
          <li><a href="${aiHref}" data-target="/ai-crop-search" class="nav-link-btn${active === 'ai' ? ' active' : ''}" id="navAiAgentBtn">AI Crop Search</a></li>
          <li><a href="/api-health" class="nav-link-btn${active === 'health' ? ' active' : ''}" id="navHealthBtn">API Health</a></li>
          <li><a href="${lHref}" class="nav-link-btn${isAccountTab ? ' active' : ''}" id="navLoginBtn"><span class="hud-auth-dot" id="navLoginDot"></span><span id="navLoginText">Login</span></a></li>
        </ul>
      </nav>
      <div class="hud-actions">
        <select id="globalLangSelect" class="hud-lang-select" aria-label="Select Website Language" data-no-i18n="1">
          <option value="en">🌐 English</option>
          <option value="te">🌐 తెలుగు</option>
          <option value="hi">🌐 हिन्दी</option>
        </select>
        <button id="mobileMenuBtn" type="button" aria-label="Open navigation menu" aria-expanded="false">☰</button>
      </div>
    `;

    const drawer = document.createElement('div');
    drawer.id = 'mobileDrawer';
    drawer.setAttribute('aria-label', 'Mobile navigation');
    drawer.innerHTML = `
      <a href="/" class="nav-link-btn${active === 'home' ? ' active' : ''}" id="mobileHomeBtn">Home</a>
      <a href="${cropHref}" data-target="/crop-recommendation" class="nav-link-btn${active === 'crop' ? ' active' : ''}" id="mobileCropRecBtn">Crop Recommendation</a>
      <a href="${aiHref}" data-target="/ai-crop-search" class="nav-link-btn${active === 'ai' ? ' active' : ''}" id="mobileAiAgentBtn">AI Crop Search</a>
      <a href="/api-health" class="nav-link-btn${active === 'health' ? ' active' : ''}" id="mobileHealthBtn">API Health</a>
      <a href="${lHref}" class="nav-link-btn${isAccountTab ? ' active' : ''}" id="mobileLoginBtn"><span class="hud-auth-dot" id="mobileLoginDot"></span><span id="mobileLoginText">Login</span></a>
      <div class="hud-mobile-lang-row">
        <select id="mobileLangSelect" class="hud-lang-select" style="width:100%" aria-label="Select Website Language" data-no-i18n="1">
          <option value="en">🌐 English</option>
          <option value="te">🌐 తెలుగు</option>
          <option value="hi">🌐 हिन्दी</option>
        </select>
      </div>
    `;

    document.body.prepend(drawer);
    document.body.prepend(header);

    const curLang = getLang();
    const gSel = document.getElementById('globalLangSelect');
    const mSel = document.getElementById('mobileLangSelect');
    if (gSel) {
      gSel.value = curLang;
      gSel.addEventListener('change', (e) => setLang(e.target.value));
    }
    if (mSel) {
      mSel.value = curLang;
      mSel.addEventListener('change', (e) => {
        setLang(e.target.value);
        drawer.classList.remove('open');
      });
    }

    const mobileMenuBtn = document.getElementById('mobileMenuBtn');
    if (mobileMenuBtn) {
      mobileMenuBtn.addEventListener('click', () => {
        const isOpen = drawer.classList.toggle('open');
        mobileMenuBtn.setAttribute('aria-expanded', String(isOpen));
      });
    }

    ['navCropRecBtn', 'mobileCropRecBtn', 'navAiAgentBtn', 'mobileAiAgentBtn'].forEach((id) => {
      const linkEl = document.getElementById(id);
      if (!linkEl) return;
      linkEl.addEventListener('click', (e) => {
        if (!isAuthenticated()) {
          e.preventDefault();
          window.location.href = loginRedirectUrl(linkEl.dataset.target || '/crop-recommendation');
        }
      });
    });

    syncAuthUi();
    applyHeaderLang(curLang);
    if (window.CropSenseI18n) {
      const applyNow = () => {
        window.CropSenseI18n.apply(getLang());
        window.CropSenseI18n.startObserver();
      };
      if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', applyNow);
      } else {
        applyNow();
      }
    }
  }

  function syncAuthUi() {
    const auth = getAuth();
    const authed = isAuthenticated();
    const navDot = document.getElementById('navLoginDot');
    const mobDot = document.getElementById('mobileLoginDot');
    const navBtn = document.getElementById('navLoginBtn');
    const mobBtn = document.getElementById('mobileLoginBtn');
    const navCrop = document.getElementById('navCropRecBtn');
    const mobCrop = document.getElementById('mobileCropRecBtn');
    const navAi = document.getElementById('navAiAgentBtn');
    const mobAi = document.getElementById('mobileAiAgentBtn');
    const href = authed ? '/dashboard' : '/login';
    const name = authed ? (auth.user.full_name || auth.user.email) : '';

    if (navDot) navDot.classList.toggle('online', authed);
    if (mobDot) mobDot.classList.toggle('online', authed);
    if (navBtn) {
      navBtn.setAttribute('href', href);
      navBtn.title = name ? `Signed in as ${name} (Open Dashboard)` : 'Open Login';
    }
    if (mobBtn) {
      mobBtn.setAttribute('href', href);
      mobBtn.title = name ? `Signed in as ${name} (Open Dashboard)` : 'Open Login';
    }
    if (navCrop) navCrop.setAttribute('href', guardedHref('/crop-recommendation'));
    if (mobCrop) mobCrop.setAttribute('href', guardedHref('/crop-recommendation'));
    if (navAi) navAi.setAttribute('href', guardedHref('/ai-crop-search'));
    if (mobAi) mobAi.setAttribute('href', guardedHref('/ai-crop-search'));
    applyHeaderLang(getLang());
  }

  function applyHeaderLang(code) {
    const tr = HEADER_TR[code] || HEADER_TR.en;
    const authed = isAuthenticated();
    const set = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    };
    set('navHomeBtn', tr.home);
    set('mobileHomeBtn', tr.home);
    set('navCropRecBtn', tr.crop);
    set('mobileCropRecBtn', tr.crop);
    set('navAiAgentBtn', tr.ai);
    set('mobileAiAgentBtn', tr.ai);
    set('navHealthBtn', tr.health);
    set('mobileHealthBtn', tr.health);
    const accountLabel = authed ? tr.dashboard : tr.login;
    set('navLoginText', accountLabel);
    set('mobileLoginText', accountLabel);
  }

  function signOut() {
    clearAuth();
    window.location.href = '/login';
  }

  window.CropSenseShared = {
    getAuth,
    isAuthenticated,
    isAdmin,
    setAuth,
    clearAuth,
    requireAuth,
    requireAdmin,
    loginRedirectUrl,
    getLang,
    setLang,
    getFieldState,
    saveFieldState,
    logUserInput,
    getUserActivity,
    logLocalPrediction,
    getLocalPredictions,
    applyHeaderLang,
    t: (txt) => (window.CropSenseI18n ? window.CropSenseI18n.t(txt) : txt),
    translateCrop: (name) => (window.CropSenseI18n ? window.CropSenseI18n.translateCrop(name, getLang()) : name),
    syncAuthUi,
    signOut
  };
  window.getCropSenseAuth = getAuth;
  window.logCropPredictionToDb = logLocalPrediction;
  window.signOutCropSense = signOut;

  if (document.body) {
    mountHeader();
  } else {
    document.addEventListener('DOMContentLoaded', mountHeader);
  }
})();
