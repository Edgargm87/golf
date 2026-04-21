/**
 * setup.js — Configurar jornada.
 * Incluye: agregar jugadores, advertencia de jugadores en ronda activa, cambio de PIN.
 */
import { api } from './api.js';
import { showToast, GAME_LABELS, formatDate } from './utils.js';

export async function renderSetup(container) {
  container.innerHTML = `<div class="loading-spinner"><div class="spinner"></div><p>Cargando…</p></div>`;

  let players = [], courses = [], activeRounds = [];
  try {
    [players, courses, activeRounds] = await Promise.all([
      api.players.list(),
      api.courses.list(),
      api.rounds.list('active'),
    ]);
  } catch (e) {
    container.innerHTML = `<div class="card"><p style="color:var(--red)">Error: ${e.message}</p></div>`;
    return;
  }

  const isAdmin = window.App?.isAdmin?.() ?? false;

  // Rondas activas en curso
  const activeHTML = activeRounds.map(r => `
    <div class="history-item" style="margin-bottom:.75rem">
      <div class="history-num">${r.holes_completed || 0}</div>
      <div class="history-info">
        <div class="history-course">${r.course_name}</div>
        <div class="history-meta2">
          <span>📅 ${formatDate(r.date)}</span>
          <span>👥 ${r.player_count} jugadores</span>
        </div>
      </div>
      <button class="btn btn-teal btn-sm" style="flex-shrink:0" onclick="App.resumeRound(${r.id})">Continuar →</button>
    </div>
  `).join('');

  const coursesOpts = courses.map(c =>
    `<option value="${c.id}">${c.name}</option>`
  ).join('');

  const playerItems = players.map(p => {
    const initials = p.name.split(' ').map(w => w[0]).slice(0, 2).join('');
    return `
      <div class="player-chip-setup" data-id="${p.id}" data-hdcp="${p.handicap_index}"
           onclick="spTogglePlayer(this)">
        <div class="pcs-avatar" id="pav-${p.id}">${initials}</div>
        <div>
          <div class="pcs-name">${p.name}</div>
          <div class="pcs-hdcp">HCP ${p.handicap_index.toFixed(1)}</div>
        </div>
      </div>`;
  }).join('');

  // Sección agregar jugador (siempre visible — cualquiera puede registrar un nuevo jugador)
  const addPlayerSection = `
    <div class="card" style="margin-top:.85rem">
      <div class="card-title">➕ AGREGAR JUGADOR</div>
      <div class="form-group">
        <label class="form-label">Nombre completo</label>
        <input type="text" class="form-control" id="new-player-name"
               placeholder="Ej: Juan García" maxlength="80" />
      </div>
      <div class="form-group">
        <label class="form-label">HCP Index</label>
        <input type="number" class="form-control" id="new-player-hdcp"
               value="18.0" min="-10" max="54" step="0.1" />
      </div>
      <button class="btn btn-teal btn-block" id="add-player-btn" onclick="spAddPlayer()">
        Agregar Jugador
      </button>
    </div>`;

  // Sección cambiar PIN (solo admin)
  const changePinSection = isAdmin ? `
    <div class="card">
      <div class="card-title">🔒 CAMBIAR PIN ADMIN</div>
      <div class="form-group">
        <label class="form-label">PIN actual</label>
        <input type="password" inputmode="numeric" class="form-control" id="pin-current"
               placeholder="PIN actual" maxlength="20" autocomplete="off" />
      </div>
      <div class="form-group">
        <label class="form-label">Nuevo PIN</label>
        <input type="password" inputmode="numeric" class="form-control" id="pin-new"
               placeholder="Nuevo PIN" maxlength="20" autocomplete="new-password" />
      </div>
      <button class="btn btn-dark btn-block" onclick="spChangePin()">Guardar nuevo PIN</button>
    </div>` : '';

  container.innerHTML = `
    ${activeRounds.length ? `
      <div class="card" style="margin-bottom:1rem">
        <div class="card-title">⚡ Jornadas activas</div>
        ${activeHTML}
      </div>` : ''}

    <div class="two-col" style="align-items:start">
      <!-- Columna izquierda: jugadores -->
      <div>
        <div class="card">
          <div class="card-title">
            👤 JUGADORES
            <span id="player-count-badge"
                  style="margin-left:.25rem;background:var(--teal);color:white;border-radius:999px;padding:.1rem .5rem;font-size:.65rem">
              0/${players.length}
            </span>
          </div>
          <div class="player-grid-setup" id="player-grid">${playerItems}</div>
        </div>
        ${addPlayerSection}
      </div>

      <!-- Columna derecha: ajustes -->
      <div>
        <div class="card">
          <div class="card-title">⛳ AJUSTES DE CANCHA</div>

          <div class="form-group">
            <label class="form-label">Seleccionar cancha</label>
            <select class="form-control" id="course-select">${coursesOpts}</select>
          </div>

          <div class="form-group">
            <label class="form-label">Fecha</label>
            <input type="date" class="form-control" id="round-date"
                   value="${new Date().toISOString().slice(0,10)}" />
          </div>

          <div class="form-group">
            <label class="form-label">Tee</label>
            <div class="pill-group">
              <div class="pill" data-tee="N" onclick="spSetTee(this)">N</div>
              <div class="pill" data-tee="A" onclick="spSetTee(this)">A</div>
              <div class="pill active" data-tee="B" onclick="spSetTee(this)">B</div>
            </div>
          </div>

          <div class="form-group">
            <label class="form-label">Handicap %</label>
            <div class="pill-group">
              <div class="pill" data-hdcp="70" onclick="spSetHdcp(this)">70%</div>
              <div class="pill active" data-hdcp="80" onclick="spSetHdcp(this)">80%</div>
              <div class="pill" data-hdcp="100" onclick="spSetHdcp(this)">100%</div>
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-title">💲 VALORES APUESTAS (COP)</div>

          <div class="form-group">
            <label class="form-label">Altas &amp; Bajas (apuesta x hoyo)</label>
            <input type="number" class="form-control" id="bet-altas_bajas" value="10000" min="0" step="1000" />
          </div>

          <div class="two-col" style="gap:.75rem">
            <div class="form-group">
              <label class="form-label">COP/Punto</label>
              <input type="number" class="form-control" id="bet-skins" value="2000" min="0" step="500" />
            </div>
            <div class="form-group" style="display:flex;align-items:center;padding-top:1.4rem">
              <label class="check-row" onclick="spToggleMedal()">
                <div class="check-box checked" id="medal-check"></div>
                <span>ACTIVAR MEDAL</span>
              </label>
            </div>
          </div>

          <div class="form-group" id="copenhague-bet-group" style="display:none">
            <label class="form-label">Copenhague (por hoyo)</label>
            <input type="number" class="form-control" id="bet-copenhague" value="10000" min="0" step="1000" />
          </div>

          <div class="form-group">
            <label class="form-label">Tipos de juego</label>
            <div class="pill-group" style="flex-wrap:wrap;gap:.4rem">
              <div class="pill active" data-game="altas_bajas" onclick="spToggleGame(this)">Altas &amp; Bajas</div>
              <div class="pill active" data-game="skins"       onclick="spToggleGame(this)">Figuras</div>
              <div class="pill active" data-game="medal"       onclick="spToggleGame(this)">Medal</div>
              <div class="pill"        data-game="copenhague"  onclick="spToggleGame(this)">Copenhague</div>
            </div>
          </div>
        </div>

        <div id="team-section" style="display:none" class="card">
          <div class="card-title">🤝 EQUIPOS COPENHAGUE</div>
          <p style="font-size:.78rem;color:var(--gray-text);margin-bottom:.75rem">
            Click = Equipo A (teal) · Doble click = Equipo B (rojo)
          </p>
          <div class="player-grid-setup" id="team-grid"></div>
        </div>

        ${changePinSection}

        <button class="btn btn-dark btn-block" id="start-btn" onclick="spStartRound()"
                style="border-radius:999px;padding:.9rem;font-size:.95rem;letter-spacing:.08em">
          EMPEZAR JORNADA
        </button>
      </div>
    </div>
  `;

  // ── Estado local ──────────────────────────────────────────────────────────
  let selectedHdcp = 80;
  let medalActive  = true;
  const playerActiveStatus = {};  // pid → bool, cache de estado activo

  window.spSetTee = el => {
    document.querySelectorAll('[data-tee]').forEach(p => p.classList.remove('active'));
    el.classList.add('active');
  };

  window.spSetHdcp = el => {
    document.querySelectorAll('[data-hdcp]').forEach(p => p.classList.remove('active'));
    el.classList.add('active');
    selectedHdcp = parseInt(el.dataset.hdcp);
  };

  window.spToggleGame = el => {
    el.classList.toggle('active');
    const hasCop = [...document.querySelectorAll('[data-game].active')].some(p => p.dataset.game === 'copenhague');
    document.getElementById('copenhague-bet-group').style.display = hasCop ? '' : 'none';
    document.getElementById('team-section').style.display = hasCop ? '' : 'none';
    if (hasCop) spUpdateTeamGrid();
  };

  window.spToggleMedal = () => {
    medalActive = !medalActive;
    document.getElementById('medal-check').classList.toggle('checked', medalActive);
  };

  window.spTogglePlayer = async el => {
    const pid = parseInt(el.dataset.id);

    // Chequear si está en ronda activa (solo la primera vez)
    if (!playerActiveStatus.hasOwnProperty(pid)) {
      try {
        const status = await api.rounds.checkPlayerActive(pid);
        playerActiveStatus[pid] = status.has_active;
        if (status.has_active) {
          el.classList.add('has-active');
          const av = document.getElementById(`pav-${pid}`);
          if (av) av.style.background = 'var(--gold)';
          if (!el.querySelector('.active-badge')) {
            const badge = document.createElement('div');
            badge.className = 'active-badge';
            badge.textContent = 'EN CURSO';
            el.appendChild(badge);
          }
          const hdcpEl = el.querySelector('.pcs-hdcp');
          if (hdcpEl && !el.querySelector('.pcs-warn')) {
            const warn = document.createElement('div');
            warn.className = 'pcs-warn';
            warn.textContent = 'Ya en ronda activa';
            hdcpEl.after(warn);
          }
        }
      } catch (_) { playerActiveStatus[pid] = false; }
    }

    el.classList.toggle('selected');
    const count = document.querySelectorAll('#player-grid .player-chip-setup.selected').length;
    document.getElementById('player-count-badge').textContent = `${count}/${players.length}`;
    const hasCop = [...document.querySelectorAll('[data-game].active')].some(p => p.dataset.game === 'copenhague');
    if (hasCop) spUpdateTeamGrid();
  };

  function spUpdateTeamGrid() {
    const selected = [...document.querySelectorAll('#player-grid .player-chip-setup.selected')];
    const grid = document.getElementById('team-grid');
    if (!grid) return;
    grid.innerHTML = selected.map(el => {
      const pid      = el.dataset.id;
      const name     = el.querySelector('.pcs-name').textContent;
      const initials = name.split(' ').map(w => w[0]).slice(0, 2).join('');
      return `
        <div class="player-chip-setup" data-id="${pid}" data-team="" onclick="spCycleTeam(this)">
          <div class="pcs-avatar" id="tav-${pid}">${initials}</div>
          <div>
            <div class="pcs-name">${name}</div>
            <div class="pcs-team" id="tl-${pid}" style="color:var(--gray-text)">Sin equipo</div>
          </div>
        </div>`;
    }).join('');
  }
  window.spUpdateTeamGrid = spUpdateTeamGrid;

  window.spCycleTeam = el => {
    const cur  = el.dataset.team;
    const next = cur === '' ? 'A' : cur === 'A' ? 'B' : '';
    el.dataset.team = next;
    const pid  = el.dataset.id;
    const av   = document.getElementById(`tav-${pid}`);
    const lbl  = document.getElementById(`tl-${pid}`);
    el.classList.remove('selected');
    if (next === 'A') {
      el.style.borderColor = 'var(--teal)';
      el.style.background  = 'var(--teal-light)';
      if (av) { av.style.background = 'var(--teal)'; av.style.color = 'white'; }
      if (lbl) { lbl.textContent = 'Equipo A'; lbl.style.color = 'var(--teal-dark)'; }
    } else if (next === 'B') {
      el.style.borderColor = 'var(--red)';
      el.style.background  = 'var(--red-light)';
      if (av) { av.style.background = 'var(--red)'; av.style.color = 'white'; }
      if (lbl) { lbl.textContent = 'Equipo B'; lbl.style.color = 'var(--red)'; }
    } else {
      el.style.borderColor = '';
      el.style.background  = '';
      if (av) { av.style.background = ''; av.style.color = ''; }
      if (lbl) { lbl.textContent = 'Sin equipo'; lbl.style.color = 'var(--gray-text)'; }
    }
  };

  // ── Agregar jugador ────────────────────────────────────────────────────────
  window.spAddPlayer = async () => {
    const nameEl = document.getElementById('new-player-name');
    const hdcpEl = document.getElementById('new-player-hdcp');
    const name   = nameEl?.value.trim() || '';
    const hdcp   = parseFloat(hdcpEl?.value);

    if (name.length < 2) { showToast('El nombre debe tener al menos 2 caracteres', 'error'); return; }
    if (isNaN(hdcp) || hdcp < -10 || hdcp > 54) { showToast('HCP inválido (−10 a 54)', 'error'); return; }

    const btn = document.getElementById('add-player-btn');
    if (btn) { btn.disabled = true; btn.textContent = 'Guardando…'; }

    try {
      const p = await api.players.create({ name, handicap_index: hdcp });
      showToast(`¡${p.name} agregado!`, 'success');
      // Recargar setup para que aparezca en la lista
      renderSetup(container);
    } catch (e) {
      showToast(`Error: ${e.message}`, 'error');
      if (btn) { btn.disabled = false; btn.textContent = 'Agregar Jugador'; }
    }
  };

  // ── Cambiar PIN admin ──────────────────────────────────────────────────────
  window.spChangePin = async () => {
    const current = document.getElementById('pin-current')?.value || '';
    const newPin  = document.getElementById('pin-new')?.value.trim() || '';
    if (!newPin) { showToast('El nuevo PIN no puede estar vacío', 'error'); return; }
    try {
      await api.settings.setAdminPin(current, newPin);
      showToast('PIN actualizado correctamente', 'success');
      document.getElementById('pin-current').value = '';
      document.getElementById('pin-new').value = '';
    } catch (e) {
      showToast(`Error: ${e.message}`, 'error');
    }
  };

  // ── Crear jornada ──────────────────────────────────────────────────────────
  window.spStartRound = async () => {
    const date      = document.getElementById('round-date').value;
    const courseId  = parseInt(document.getElementById('course-select').value);
    const gameTypes = [...document.querySelectorAll('[data-game].active')].map(p => p.dataset.game);
    const playerIds = [...document.querySelectorAll('#player-grid .player-chip-setup.selected')]
                        .map(el => parseInt(el.dataset.id));

    if (!date)                { showToast('Selecciona una fecha', 'error'); return; }
    if (!gameTypes.length)    { showToast('Selecciona al menos un juego', 'error'); return; }
    if (playerIds.length < 2) { showToast('Selecciona al menos 2 jugadores', 'error'); return; }

    const betConfig = {
      altas_bajas: parseFloat(document.getElementById('bet-altas_bajas')?.value) || 0,
      skins:       parseFloat(document.getElementById('bet-skins')?.value) || 0,
      medal:       medalActive ? 50000 : 0,
      copenhague:  parseFloat(document.getElementById('bet-copenhague')?.value) || 0,
    };

    let teamAssignments = null;
    if (gameTypes.includes('copenhague')) {
      const chips = [...document.querySelectorAll('#team-grid .player-chip-setup')];
      teamAssignments = chips
        .filter(c => c.dataset.team === 'A' || c.dataset.team === 'B')
        .map(c => ({ player_id: parseInt(c.dataset.id), team: c.dataset.team }));
      if (teamAssignments.length < playerIds.length) {
        showToast('Asigna equipo a todos los jugadores', 'error'); return;
      }
    }

    const btn = document.getElementById('start-btn');
    btn.disabled = true; btn.textContent = 'CREANDO JORNADA…';

    try {
      const round = await api.rounds.create({
        date, course_id: courseId, game_types: gameTypes,
        player_ids: playerIds, bet_config: betConfig,
        team_assignments: teamAssignments,
      });
      showToast('¡Jornada creada!', 'success');
      window.App.setRound(round);
      window.App.navigate('scorecard');
    } catch (e) {
      showToast(`Error: ${e.message}`, 'error');
      btn.disabled = false; btn.textContent = 'EMPEZAR JORNADA';
    }
  };
}
