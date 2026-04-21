/**
 * app.js — Router SPA + estado global + identidad de jugador + admin PIN.
 */
import { renderSetup }       from './setup.js';
import { renderScorecard }   from './scorecard.js';
import { renderLeaderboard } from './leaderboard.js';
import { renderHistory }     from './history.js';
import { showToast, formatDate, GAME_LABELS } from './utils.js';

// ── Estado global ─────────────────────────────────────────────────────────────
const state = {
  currentView:   'setup',
  activeRound:   null,
  currentPlayer: null,   // {id, name, initials}
  isAdmin:       false,
};

const STORAGE_KEY = 'golfapp_active_round_v2';
const PLAYER_KEY  = 'golfapp_player_v3';

function loadPersisted() {
  try { const r = localStorage.getItem(STORAGE_KEY); if (r) state.activeRound   = JSON.parse(r); } catch (_) {}
  try { const p = localStorage.getItem(PLAYER_KEY);  if (p) state.currentPlayer = JSON.parse(p); } catch (_) {}
}
function persist(round) {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(round)); } catch (_) {}
}
function persistPlayer(player) {
  try {
    if (player) localStorage.setItem(PLAYER_KEY, JSON.stringify(player));
    else        localStorage.removeItem(PLAYER_KEY);
  } catch (_) {}
}

// ── Identity bar ──────────────────────────────────────────────────────────────
function renderIdentityBar() {
  const bar    = document.getElementById('identity-bar');
  const avatar = document.getElementById('identity-avatar');
  const name   = document.getElementById('identity-name');
  if (!bar) return;
  if (state.currentPlayer) {
    avatar.textContent = state.currentPlayer.initials;
    name.textContent   = state.currentPlayer.name;
  } else {
    avatar.textContent = '?';
    name.textContent   = 'Toca para identificarte';
  }
}

// ── Identity modal (creado dinámicamente, necesita lista de jugadores) ────────
let _identityOverlay = null;

async function showIdentityModal() {
  if (_identityOverlay) { _identityOverlay.remove(); _identityOverlay = null; }

  const { api } = await import('./api.js');
  let players;
  try { players = await api.players.list(); }
  catch (e) { showToast(`Error: ${e.message}`, 'error'); return; }

  _identityOverlay = document.createElement('div');
  _identityOverlay.className = 'modal-overlay';
  _identityOverlay.style.zIndex = '300';

  // Guardar lista para que el onclick pueda acceder por índice (evita problemas de comillas en HTML)
  window._idPlayers = players;

  const items = players.map((p, idx) => {
    const initials = p.name.split(' ').map(w => w[0]).slice(0, 2).join('');
    return `
      <div class="identity-player-item" onclick="App._selectByIdx(${idx})">
        <div class="id-avatar">${initials}</div>
        <div>
          <div class="id-name">${p.name}</div>
          <div class="id-hdcp">HCP Index: ${p.handicap_index.toFixed(1)}</div>
        </div>
      </div>`;
  }).join('');

  _identityOverlay.innerHTML = `
    <div class="identity-modal" onclick="event.stopPropagation()">
      <div class="modal-handle"></div>
      <div class="modal-title">¿Quién eres?</div>
      <div class="modal-subtitle" style="font-size:1rem;font-weight:800;color:var(--navy);margin-bottom:.2rem">
        Selecciona tu nombre
      </div>
      <div style="font-size:.78rem;color:var(--gray-text);margin-bottom:.5rem">
        Para ver y registrar tu scorecard personal
      </div>
      <div class="identity-player-list">${items}</div>
      ${state.currentPlayer ? `
        <button class="btn btn-outline btn-block" style="margin-top:.75rem"
                onclick="App._closeIdentity()">Cancelar</button>` : ''}
    </div>`;

  _identityOverlay.addEventListener('click', e => {
    if (e.target === _identityOverlay) window.App._closeIdentity();
  });

  document.body.appendChild(_identityOverlay);
}

// ── PIN modal state ───────────────────────────────────────────────────────────
let _pinBuffer   = '';
let _pinCallback = null;

function _updatePinDisplay() {
  for (let i = 1; i <= 4; i++) {
    const el = document.getElementById(`pin-d${i}`);
    if (el) el.classList.toggle('filled', i <= _pinBuffer.length);
  }
}

function _updateMasterBtn() {
  const dot = document.querySelector('.master-dot');
  const lbl = document.getElementById('master-label');
  if (!dot || !lbl) return;
  if (state.isAdmin) {
    dot.style.background  = '#f59e0b';
    dot.style.boxShadow   = '0 0 6px #f59e0b';
    lbl.textContent = 'ADMIN ✓';
  } else {
    dot.style.background  = '';
    dot.style.boxShadow   = '';
    lbl.textContent = 'MASTER MODE';
  }
}

// ── Hole-progress dots ────────────────────────────────────────────────────────
function renderDots(holesPlayed) {
  const prog   = document.getElementById('hole-progress');
  const dotsEl = document.getElementById('hole-dots');
  if (!dotsEl) return;
  if (!state.activeRound || holesPlayed === undefined) { prog.style.display = 'none'; return; }
  prog.style.display = 'block';
  dotsEl.innerHTML = Array.from({length: 18}, (_, i) => {
    const cls = i < holesPlayed ? 'done' : i === holesPlayed ? 'active' : '';
    return `<div class="hole-dot ${cls}"></div>`;
  }).join('');
}
window._updateHoleDots = renderDots;

// ── API pública (window.App) ───────────────────────────────────────────────────
window.App = {
  navigate(view) { state.currentView = view; route(view); },

  setRound(round) {
    state.activeRound = round;
    state.isAdmin     = false;
    persist(round);
    updateBanner();
    renderDots(round.holes_completed || 0);
  },

  clearRound() {
    state.activeRound = null;
    state.isAdmin     = false;
    localStorage.removeItem(STORAGE_KEY);
    updateBanner();
    renderDots(undefined);
    route('setup');
  },

  resumeRound(roundId) {
    import('./api.js').then(({ api }) => {
      api.rounds.get(roundId).then(round => {
        window.App.setRound(round);
        window.App.navigate('scorecard');
      }).catch(e => showToast(`Error: ${e.message}`, 'error'));
    });
  },

  toggleMaster() {
    if (state.isAdmin) {
      state.isAdmin = false;
      _updateMasterBtn();
      showToast('Modo administrador desactivado', 'error');
    } else {
      window.App.showPinModal(() => _updateMasterBtn());
    }
  },

  // ── Identity ────────────────────────────────────────────────────
  currentPlayer() { return state.currentPlayer; },
  isAdmin()       { return state.isAdmin; },

  setIdentity(id, name, initials) {
    state.currentPlayer = { id, name, initials };
    state.isAdmin       = false;
    persistPlayer(state.currentPlayer);
    renderIdentityBar();
  },

  promptIdentity() { showIdentityModal(); },

  _selectByIdx(idx) {
    const p = window._idPlayers?.[idx];
    if (!p) return;
    const initials = p.name.split(' ').map(w => w[0]).slice(0, 2).join('');
    window.App._selectPlayer(p.id, p.name, initials);
  },

  _selectPlayer(id, name, initials) {
    window.App.setIdentity(id, name, initials);
    window.App._closeIdentity();
    showToast(`¡Bienvenido, ${name}!`, 'success');
    if (state.currentView === 'scorecard') route('scorecard');
  },

  _closeIdentity() {
    if (_identityOverlay) { _identityOverlay.remove(); _identityOverlay = null; }
  },

  // ── PIN modal (PIN global de administrador) ──────────────────────
  showPinModal(onSuccess) {
    _pinCallback = onSuccess;
    _pinBuffer   = '';
    _updatePinDisplay();
    document.getElementById('pin-modal').style.display = 'flex';
  },

  _pinKey(digit) {
    if (_pinBuffer.length >= 20) return;
    _pinBuffer += digit;
    _updatePinDisplay();
    if (_pinBuffer.length === 4) setTimeout(() => window.App._pinSubmit(), 150);
  },

  _pinDel() {
    _pinBuffer = _pinBuffer.slice(0, -1);
    _updatePinDisplay();
  },

  _pinCancel() {
    document.getElementById('pin-modal').style.display = 'none';
    _pinBuffer = ''; _pinCallback = null;
  },

  _pinOverlayClick(e) {
    if (e.target.id === 'pin-modal') window.App._pinCancel();
  },

  async _pinSubmit() {
    if (!_pinBuffer) return;
    const { api } = await import('./api.js');
    try {
      const res = await api.settings.verifyAdminPin(_pinBuffer);
      if (res.valid) {
        state.isAdmin = true;
        document.getElementById('pin-modal').style.display = 'none';
        showToast('Modo administrador activado', 'success');
        const cb = _pinCallback;
        _pinBuffer = ''; _pinCallback = null;
        _updatePinDisplay();
        if (cb) cb();
      } else {
        showToast('PIN incorrecto', 'error');
        _pinBuffer = '';
        _updatePinDisplay();
      }
    } catch (e) {
      showToast(`Error: ${e.message}`, 'error');
    }
  },
};

// ── Banner ────────────────────────────────────────────────────────────────────
function updateBanner() {
  const banner = document.getElementById('round-banner');
  const text   = document.getElementById('round-banner-text');
  if (!banner) return;
  if (state.activeRound) {
    const r = state.activeRound;
    const games = (r.game_types || []).map(g => GAME_LABELS[g] || g).join(' · ');
    text.textContent = `${r.course_name || 'Jornada activa'} — ${formatDate(r.date)} — ${games}`;
    banner.style.display = 'flex';
  } else {
    banner.style.display = 'none';
  }
}

// ── Router ────────────────────────────────────────────────────────────────────
const VIEWS = { setup: renderSetup, scorecard: renderScorecard, leaderboard: renderLeaderboard, history: renderHistory };

function route(forceView) {
  const hash = forceView || location.hash.replace('#', '') || 'setup';
  const view = VIEWS[hash] ? hash : 'setup';
  state.currentView = view;

  document.querySelectorAll('.nav-item').forEach(el => {
    el.classList.toggle('active', el.dataset.view === view);
  });

  if (location.hash !== `#${view}`) history.replaceState(null, '', `#${view}`);

  const main    = document.getElementById('app');
  const roundId = state.activeRound?.id ?? null;
  VIEWS[view](main, roundId);
}

// ── Init ──────────────────────────────────────────────────────────────────────
loadPersisted();
updateBanner();
renderIdentityBar();
if (state.activeRound) renderDots(state.activeRound.holes_completed || 0);

window.addEventListener('popstate', () => route());
route();
