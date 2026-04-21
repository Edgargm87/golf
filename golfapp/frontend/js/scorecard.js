/**
 * scorecard.js — Tabla de 18 hoyos × todos los jugadores.
 * Vista personal: tu fila es editable; otras requieren PIN de admin.
 */
import { api } from './api.js';
import { showToast } from './utils.js';

export async function renderScorecard(container, roundId) {
  if (!roundId) {
    container.innerHTML = `
      <div class="card">
        <div class="empty-state">
          <div class="empty-icon">📊</div>
          <p>Sin jornada activa.<br>Ve a <strong>Configurar</strong> para iniciar una.</p>
        </div>
      </div>`;
    return;
  }

  container.innerHTML = `<div class="loading-spinner"><div class="spinner"></div><p>Cargando scorecard…</p></div>`;

  let roundData, courseData, allScores;
  try {
    [roundData, courseData, allScores] = await Promise.all([
      api.rounds.get(roundId),
      api.rounds.getCourse(roundId),
      api.scores.list(roundId),
    ]);
  } catch (e) {
    container.innerHTML = `<div class="card"><p style="color:var(--red)">Error: ${e.message}</p></div>`;
    return;
  }

  const players   = roundData.players;
  const holePars  = courseData.hole_pars;
  const holeHdcps = courseData.hole_handicaps;
  const betConfig = roundData.bet_config || {};
  // El control de acceso usa el PIN global del admin (siempre activo)
  const hasPIN    = true;

  // Score index: {player_id: {hole: {gross, net, strokes}}}
  const scoreIdx = {};
  for (const s of allScores) {
    if (!scoreIdx[s.player_id]) scoreIdx[s.player_id] = {};
    scoreIdx[s.player_id][s.hole] = { gross: s.gross_score, net: s.net_score, strokes: s.strokes_received };
  }

  // Actualizar hole-progress dots en el header
  const maxHole = Math.max(0, ...players.flatMap(p =>
    Object.keys(scoreIdx[p.id] || {}).map(Number)
  ));
  window._updateHoleDots?.(maxHole);

  // Exponer función de refresco para el callback del PIN
  window._scRefresh = () => {
    container.innerHTML = renderTable();
    attachModalHandlers();
    requestAnimationFrame(scrollToActiveHole);
  };

  // ── Helpers ────────────────────────────────────────────────────────────────
  function abbrevName(full) {
    const parts = full.trim().split(' ').filter(Boolean);
    if (parts.length === 1) return full;
    // "Alejandro Vargas García" → "A. Vargas"
    return `${parts[0][0]}. ${parts[1]}`;
  }

  function scoreBoxClass(gross, net, par) {
    if (gross === undefined) return 'empty';
    const diff = net - par;
    if (diff <= -2) return 'eagle';
    if (diff === -1) return 'birdie';
    if (diff === 1)  return 'bogey';
    if (diff >= 2)   return 'double';
    return 'filled';
  }

  function playerGrossTotal(pid) {
    return Object.values(scoreIdx[pid] || {}).reduce((a, s) => a + (s.gross || 0), 0);
  }
  function playerNetTotal(pid) {
    return Object.values(scoreIdx[pid] || {}).reduce((a, s) => a + (s.net || 0), 0);
  }
  function holesPlayed(pid) {
    return Object.keys(scoreIdx[pid] || {}).length;
  }

  // ── My Progress strip ──────────────────────────────────────────────────────
  function renderMyProgress(myId) {
    if (!myId) return '';
    const me = players.find(p => p.id === myId);
    if (!me) return '';
    const gross = playerGrossTotal(myId);
    const net   = playerNetTotal(myId);
    const played = holesPlayed(myId);
    const coursePar = holePars.reduce((a, p) => a + p, 0);
    const netDiff = net - coursePar;
    const diffStr = netDiff === 0 ? 'PAR' : netDiff > 0 ? `+${netDiff}` : `${netDiff}`;
    const diffColor = netDiff < 0 ? 'var(--teal-dark)' : netDiff > 0 ? 'var(--red)' : 'var(--gray-text)';

    const dots = Array.from({length: 18}, (_, i) => {
      const h = i + 1;
      const s = scoreIdx[myId]?.[h];
      if (!s) return `<div class="sc-my-dot"></div>`;
      const cls = scoreBoxClass(s.gross, s.net, holePars[i] || 4);
      return `<div class="sc-my-dot ${cls === 'filled' ? 'done' : cls}"></div>`;
    }).join('');

    return `
      <div class="sc-my-progress">
        <div class="sc-my-progress-left">
          <div class="sc-my-label">Mis scores · ${played}/18 hoyos</div>
          <div style="display:flex;align-items:baseline;gap:.5rem">
            <div class="sc-my-total">${gross || '—'}</div>
            ${played ? `<div style="font-size:.75rem;font-weight:700;color:${diffColor}">${diffStr} NET</div>` : ''}
          </div>
          <div style="font-size:.65rem;color:var(--teal-dark);margin-top:.1rem">
            HCP ${me.playing_handicap} · NET ${net || '—'}
          </div>
        </div>
        <div class="sc-my-holes">${dots}</div>
      </div>`;
  }

  // ── Render table ───────────────────────────────────────────────────────────
  function renderTable() {
    const myId    = window.App?.currentPlayer?.()?.id ?? null;
    const isAdmin = window.App?.isAdmin?.() ?? false;
    const holes   = Array.from({length: 18}, (_, i) => i + 1);

    // Header
    const thCols = holes.map(h => `
      <th class="sc-hole-header">
        <div class="sc-hole-num">H${h}</div>
        <div class="sc-hole-par">P${holePars[h-1] || 4}</div>
      </th>`).join('');

    // Player rows
    const playerRows = players.map(p => {
      const pid     = p.id;
      const isMine  = pid === myId;
      const canEdit = !hasPIN || isMine || isAdmin;

      const rowCls     = isMine ? 'sc-row-mine' : '';
      const nameColCls = `sc-name-col${isMine ? ' mine-col' : ''}`;

      const cells = holes.map(h => {
        const s   = scoreIdx[pid]?.[h];
        const par = holePars[h - 1] || 4;
        const cls = scoreBoxClass(s?.gross, s?.net, par);

        let boxCls    = `score-box ${cls}`;
        let cellClick = '';

        if (canEdit) {
          cellClick = `onclick="openScoreModal(${pid}, ${h}, ${par}, ${holeHdcps[h-1]}, ${p.playing_handicap})"`;
        } else if (!myId) {
          boxCls   += ' locked-cell';
          cellClick = `onclick="App.promptIdentity()"`;
        } else {
          boxCls   += ' locked-cell';
          cellClick = `onclick="App.showPinModal(() => window._scRefresh?.())"`;
        }

        // NET solo en mi fila
        const netLabel = (isMine && s) ? `<div class="sc-net">NET ${s.net}</div>` : '';

        return `
          <td class="sc-cell" ${cellClick}>
            <div class="${boxCls}">${s?.gross ?? ''}</div>
            ${netLabel}
          </td>`;
      }).join('');

      const gross = playerGrossTotal(pid);
      const net   = playerNetTotal(pid);

      // Nombre abreviado + badge YO
      const displayName = isMine
        ? `<span style="font-weight:900;font-size:.82rem;flex-shrink:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${abbrevName(p.name)}</span>
           <span style="font-size:.5rem;background:var(--teal);color:white;border-radius:999px;padding:.08rem .35rem;margin-left:.25rem;flex-shrink:0;white-space:nowrap">YO</span>`
        : `<span style="font-weight:700;font-size:.8rem;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${abbrevName(p.name)}</span>`;

      return `
        <tr class="${rowCls}">
          <td class="${nameColCls}" style="padding-top:.4rem;padding-bottom:.4rem">
            <div style="display:flex;align-items:center;overflow:hidden;line-height:1.2">${displayName}</div>
            <div style="font-size:.6rem;color:var(--gray-text);margin-top:.1rem">${p.playing_handicap} hcp</div>
          </td>
          ${cells}
          <td class="sc-total-col">
            <div style="font-size:.85rem">${gross || '—'}</div>
            ${net ? `<div style="font-size:.55rem;color:var(--gray-text)">N:${net}</div>` : ''}
          </td>
        </tr>`;
    }).join('');

    // PAR/INDEX bar
    const parCells = holes.map(h => `<td>${holePars[h-1]||4}/${holeHdcps[h-1]||h}</td>`).join('');

    // Apuestas footer
    const bets = [];
    if (betConfig.skins)       bets.push({ color: '#fbbf24', label: 'FIG',   val: betConfig.skins });
    if (betConfig.altas_bajas) bets.push({ color: '#60a5fa', label: 'BAJAS', val: betConfig.altas_bajas });
    if (betConfig.medal)       bets.push({ color: '#34d399', label: 'MED',   val: betConfig.medal });
    if (betConfig.copenhague)  bets.push({ color: '#a78bfa', label: 'COP',   val: betConfig.copenhague });
    const betItems = bets.map(b =>
      `<span class="sc-bet-item">
        <span class="sc-bet-dot" style="background:${b.color}"></span>
        ${b.label} $${(b.val/1000).toFixed(0)}K
      </span>`
    ).join('');

    // Badge de modo
    const modeBadge = isAdmin
      ? `<span class="tag" style="font-size:.58rem;background:var(--gold);color:white;border:none">ADMIN</span>`
      : myId
        ? `<span class="tag" style="font-size:.58rem;color:var(--teal-dark);border-color:var(--teal-light)">PERSONAL</span>`
        : '';

    return `
      <div style="margin-bottom:.5rem;display:flex;justify-content:space-between;align-items:center">
        <div>
          <div class="section-title" style="font-size:.9rem">SCORECARD</div>
          <div style="font-size:.7rem;color:var(--gray-text)">${roundData.course_name}</div>
        </div>
        <div style="display:flex;gap:.4rem;align-items:center">${modeBadge}</div>
      </div>

      ${!myId ? `
        <div style="background:var(--teal-light);border-radius:var(--r-sm);padding:.6rem .9rem;margin-bottom:.65rem;
                    display:flex;align-items:center;justify-content:space-between;gap:.5rem">
          <span style="font-size:.8rem;color:var(--teal-dark);font-weight:600">
            Identifícate para ver tu scorecard
          </span>
          <button class="btn btn-teal btn-sm" onclick="App.promptIdentity()">¿Quién soy?</button>
        </div>` : renderMyProgress(myId)}

      <div class="card" style="padding:0;overflow:hidden">
        <div class="sc-wrapper" id="sc-wrapper">
          <table class="sc-table">
            <thead>
              <tr>
                <th class="sc-hole-header sc-name-col header-row"
                    style="text-align:left;padding-left:.5rem!important;font-size:.6rem">JUGADOR</th>
                ${thCols}
                <th class="sc-hole-header" style="width:46px;font-size:.6rem">TOT</th>
              </tr>
            </thead>
            <tbody>
              ${playerRows}
              <tr class="sc-par-row">
                <td class="sc-name-col dark-col" style="text-align:left!important;font-size:.55rem">PAR/IDX</td>
                ${parCells}
                <td>${holePars.reduce((a, p) => a + p, 0)}</td>
              </tr>
            </tbody>
          </table>
        </div>

        ${bets.length ? `
          <div class="sc-footer">
            <div style="display:flex;gap:.6rem;flex-wrap:wrap">${betItems}</div>
            <button class="btn btn-dark btn-sm" onclick="scTerminar()">Terminar</button>
          </div>` : ''}
      </div>
    `;
  }

  function scrollToActiveHole() {
    const myId = window.App?.currentPlayer?.()?.id ?? null;
    const wrapper = document.getElementById('sc-wrapper');
    if (!wrapper || !myId) return;
    const myScores = scoreIdx[myId] || {};
    // Primer hoyo sin score
    const nextHole = Array.from({length: 18}, (_, i) => i + 1).find(h => !myScores[h]);
    if (!nextHole || nextHole <= 3) return;
    // Nombre col ~100px, cada celda ~52px en desktop / ~46px mobile
    const cellW = window.innerWidth < 480 ? 46 : 52;
    const nameW = window.innerWidth < 480 ? 88 : 110;
    wrapper.scrollLeft = nameW + (nextHole - 3) * cellW;
  }

  container.innerHTML = renderTable();
  requestAnimationFrame(scrollToActiveHole);

  // ── Score modal handlers ────────────────────────────────────────────────────
  let _modal = { pid: null, hole: null, par: 4, score: 4 };

  function attachModalHandlers() {
    window.openScoreModal = function(pid, hole, par, hdcpIndex, playingHdcp) {
      const p = players.find(x => x.id === pid);
      const existing = scoreIdx[pid]?.[hole]?.gross;

      _modal = { pid, hole, par, score: existing || par };
      document.getElementById('modal-title').textContent =
        `HOYO ${hole} — PAR ${par}`;
      document.getElementById('modal-subtitle').textContent = p?.name || '';
      document.getElementById('modal-score').textContent = _modal.score;
      updateModalVsPar();
      document.getElementById('score-modal').style.display = 'flex';
    };
  }

  attachModalHandlers();

  function updateModalVsPar() {
    const diff   = _modal.score - _modal.par;
    const labels = { '-2': 'Eagle 🦅', '-1': 'Birdie 🐦', '0': 'Par', '1': 'Bogey', '2': 'Doble Bogey' };
    const lbl    = diff <= -2 ? 'Eagle 🦅' : labels[diff] ?? `+${diff}`;
    const color  = diff < 0 ? 'var(--teal-dark)' : diff > 0 ? 'var(--red)' : 'var(--gray-text)';
    document.getElementById('modal-vs-par').innerHTML =
      `<span style="color:${color};font-weight:700">${lbl}</span>`;
  }

  window.closeScoreModal = function(e) {
    if (e.target.id === 'score-modal') document.getElementById('score-modal').style.display = 'none';
  };
  window.modalInc = function() {
    if (_modal.score < 15) { _modal.score++; document.getElementById('modal-score').textContent = _modal.score; updateModalVsPar(); }
  };
  window.modalDec = function() {
    if (_modal.score > 1)  { _modal.score--; document.getElementById('modal-score').textContent = _modal.score; updateModalVsPar(); }
  };
  window.modalSave = async function() {
    try {
      const res = await api.scores.submit(roundId, [{
        player_id: _modal.pid, hole: _modal.hole, gross_score: _modal.score,
      }]);
      const saved = res.saved[0];
      if (!scoreIdx[_modal.pid]) scoreIdx[_modal.pid] = {};
      scoreIdx[_modal.pid][_modal.hole] = {
        gross: saved.gross_score, net: saved.net_score, strokes: saved.strokes_received,
      };
      document.getElementById('score-modal').style.display = 'none';
      showToast(`Hoyo ${_modal.hole} guardado ✓`, 'success');

      container.innerHTML = renderTable();
      attachModalHandlers();
      requestAnimationFrame(scrollToActiveHole);

      const maxH = Math.max(0, ...players.flatMap(p => Object.keys(scoreIdx[p.id] || {}).map(Number)));
      window._updateHoleDots?.(maxH);
    } catch(e) {
      showToast(`Error: ${e.message}`, 'error');
    }
  };

  window.scTerminar = async function() {
    if (!confirm('¿Terminar jornada y calcular liquidación?')) return;
    try {
      await api.settlements.calculate(roundId);
      showToast('¡Jornada terminada!', 'success');
      window.App.navigate('leaderboard');
    } catch(e) { showToast(e.message, 'error'); }
  };
}
