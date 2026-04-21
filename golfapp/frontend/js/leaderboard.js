/**
 * leaderboard.js — Marcador / Liquidación.
 * Diseño: lista de settlement con cobra/paga + sidebar Medal Pot + Resumen de Mesa.
 */
import { api } from './api.js';
import { showToast, formatCOP, formatVsPar, GAME_LABELS } from './utils.js';

export async function renderLeaderboard(container, roundId) {
  if (!roundId) {
    container.innerHTML = `<div class="card"><div class="empty-state"><div class="empty-icon">🏆</div><p>Inicia una jornada desde <strong>Configurar</strong>.</p></div></div>`;
    return;
  }

  container.innerHTML = `<div class="loading-spinner"><div class="spinner"></div><p>Cargando marcador…</p></div>`;

  let lbData, roundData, settData = null;
  try {
    [lbData, roundData] = await Promise.all([
      api.leaderboard.get(roundId),
      api.rounds.get(roundId),
    ]);
    if (roundData.status === 'completed') {
      settData = await api.settlements.get(roundId).catch(() => null);
    }
  } catch (e) {
    container.innerHTML = `<div class="card"><p style="color:var(--red)">Error: ${e.message}</p></div>`;
    return;
  }

  const lb         = lbData.leaderboard;
  const betConfig  = roundData.bet_config || {};
  const gameTypes  = lbData.game_types || [];
  const isCompleted = roundData.status === 'completed';

  // ── Botones de acción (se muestran arriba en móvil, en sidebar en desktop) ──
  const medalPot = (betConfig.medal || 0) * (roundData.player_count || 0);
  const actionBtns = `
    ${!isCompleted ? `
    <button class="btn btn-teal btn-block" onclick="lbSettle()">
      Terminar &amp; Liquidar
    </button>` : ''}
    <button class="btn btn-outline btn-block btn-sm" style="margin-top:.35rem"
            onclick="renderLeaderboard(document.getElementById('app'), ${roundId})">↻ Actualizar</button>
  `;

  // ── Sidebar derecho ─────────────────────────────────────────────────────────
  const sidebar = `
    ${medalPot > 0 ? `
    <div class="card-teal">
      <div class="card-title card-title-teal">🏅 MEDAL POT</div>
      <div class="medal-pot-amount">$ ${medalPot.toLocaleString('es-CO')}</div>
      <div class="medal-pot-sub">${roundData.holes_completed} HOYO${roundData.holes_completed !== 1 ? 'S' : ''} MEDAL PLAY</div>
      <div style="margin-top:.75rem;opacity:.8;font-size:.75rem">${isCompleted ? '✓ LIQUIDADO' : 'EN JUEGO'}</div>
    </div>` : ''}

    <div class="card-dark">
      <div class="card-title card-title-dark">📋 RESUMEN DE MESA</div>
      <div class="mesa-row">
        <span class="mesa-key">HCP Promedio</span>
        <span class="mesa-val">${avgHcp(roundData.players)}</span>
      </div>
      <div class="mesa-row">
        <span class="mesa-key">Jugadores</span>
        <span class="mesa-val">${roundData.player_count}</span>
      </div>
      <div class="mesa-row">
        <span class="mesa-key">Hoyos</span>
        <span class="mesa-val">${roundData.holes_completed} / 18</span>
      </div>
      <div class="mesa-row">
        <span class="mesa-key">Estado</span>
        <span class="mesa-val accent">${isCompleted ? 'Finalizado' : 'En curso'}</span>
      </div>
      ${gameTypes.map(g => `
      <div class="mesa-row">
        <span class="mesa-key">${GAME_LABELS[g] || g}</span>
        <span class="mesa-val">$ ${((betConfig[g] || 0)/1000).toFixed(0)}K</span>
      </div>`).join('')}
    </div>

    <div class="lb-sidebar-actions">${actionBtns}</div>
  `;

  // ── Contenido principal ─────────────────────────────────────────────────────
  let mainContent = '';

  // Si hay liquidación calculada, mostramos el resumen final
  if (isCompleted && settData?.summary?.length) {
    mainContent = buildSettlementView(settData.summary, gameTypes, lb);
  } else {
    // Round en curso: mostrar leaderboard live
    mainContent = buildLiveView(lb, gameTypes, betConfig, roundData.player_count);
  }

  container.innerHTML = `
    <div class="lb-header" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:.75rem">
      <div class="section-title">MARCADOR</div>
      ${isCompleted ? '<span class="tag tag-teal">FINALIZADO</span>' : '<span style="font-size:.75rem;color:var(--gray-text)">EN VIVO</span>'}
    </div>

    <div class="lb-mobile-actions">${actionBtns}</div>

    <div class="sidebar-layout">
      <div>${mainContent}</div>
      <div>${sidebar}</div>
    </div>
  `;

  window.lbSettle = async function() {
    if (!confirm('¿Confirmas terminar la jornada y calcular la liquidación?')) return;
    try {
      await api.settlements.calculate(roundId);
      showToast('¡Liquidación calculada!', 'success');
      renderLeaderboard(container, roundId);
    } catch(e) { showToast(e.message, 'error'); }
  };
  // Expose for btn onclick
  window.renderLeaderboard = renderLeaderboard;
}

function avgHcp(players) {
  if (!players?.length) return '—';
  const avg = players.reduce((a, p) => a + (p.playing_handicap || 0), 0) / players.length;
  return avg.toFixed(1);
}

function buildSettlementView(summary, gameTypes, lb) {
  const rows = summary.map((s, i) => {
    const isPos = s.total > 0;
    const isNeg = s.total < 0;
    const rankCls = i === 0 ? '' : i === 1 ? '' : i === 2 ? 'r3' : 'rn';
    const rankColor = i === 0 ? 'var(--blue-badge)' : i === 1 ? '#60a5fa' : i === 2 ? '#8b5cf6' : 'var(--gray-light)';
    return `
      <div class="settlement-item ${isPos ? 'positive' : isNeg ? 'negative' : ''}">
        <div class="rank-circle" style="background:${rankColor}">${i + 1}</div>
        <div class="sett-info">
          <div class="sett-name">${s.player_name}</div>
          <div class="sett-sub">RESULTADO ACUMULADO</div>
        </div>
        <div style="flex-shrink:0;text-align:right">
          <div class="sett-amount ${isPos ? 'amount-pos' : isNeg ? 'amount-neg' : 'amount-zero'}">
            ${isPos ? '+' : ''}$ ${Math.abs(s.total).toLocaleString('es-CO')}
          </div>
          <div class="sett-label ${isPos ? 'cobra-label' : isNeg ? 'paga-label' : ''}">
            ${isPos ? 'COBRA' : isNeg ? 'PAGA' : 'PAR'}
          </div>
        </div>
      </div>`;
  }).join('');

  return `
    <div class="card">
      <div class="card-title">BALANCE FINAL COP</div>
      <div class="settlement-list">${rows}</div>
    </div>
    ${lb ? buildLiveView(lb, gameTypes, {}, 0, true) : ''}
  `;
}

function buildLiveView(lb, gameTypes, betConfig, nPlayers, compact = false) {
  let html = '';

  // Medal
  if (lb.medal?.length) {
    const rows = lb.medal.map((p, i) => {
      const isPos = p.vs_par_net < 0;
      const rankColor = i === 0 ? 'var(--blue-badge)' : i === 1 ? '#60a5fa' : i === 2 ? '#8b5cf6' : 'var(--gray-light)';
      const vpStr = formatVsPar(p.vs_par_net);
      return `
        <div class="settlement-item">
          <div class="rank-circle" style="background:${rankColor}">${i + 1}</div>
          <div class="sett-info">
            <div class="sett-name">${p.name}</div>
            <div class="sett-sub">Bruto: ${p.gross_total || '—'} · Neto: ${p.net_total || '—'} · ${p.holes_played} hoyos</div>
          </div>
          <div style="flex-shrink:0;text-align:right">
            <div class="sett-amount ${isPos ? 'amount-pos' : p.vs_par_net > 0 ? 'amount-neg' : 'amount-zero'}">
              ${vpStr}
            </div>
            <div class="sett-label">VS PAR</div>
          </div>
        </div>`;
    }).join('');
    html += `<div class="card"><div class="card-title">🏅 MEDAL — Neto</div><div class="settlement-list">${rows}</div></div>`;
  }

  // Skins
  if (lb.skins?.ranking?.length) {
    const rows = lb.skins.ranking.map((r, i) => {
      const val = (r.skins_won * (betConfig.skins || 0) * nPlayers);
      const rankColor = i === 0 ? 'var(--blue-badge)' : i === 1 ? '#60a5fa' : 'var(--gray-light)';
      return `
        <div class="settlement-item">
          <div class="rank-circle" style="background:${rankColor}">${i + 1}</div>
          <div class="sett-info">
            <div class="sett-name">${r.player_name}</div>
            <div class="sett-sub">${r.skins_won} figura${r.skins_won !== 1 ? 's' : ''} ganada${r.skins_won !== 1 ? 's' : ''}</div>
          </div>
          ${val ? `<div class="sett-amount amount-pos">+$ ${val.toLocaleString('es-CO')}</div>` : ''}
        </div>`;
    }).join('');

    // Hole grid
    const holeGrid = Array.from({length:18}, (_,i)=>i+1).map(h => {
      const hd = lb.skins.holes.find(x => x.hole === h);
      let cls = 'empty', inner = `<div style="font-size:.65rem;color:var(--gray-text);font-weight:600">${h}</div><div style="font-size:.7rem;color:var(--gray-light)">—</div>`;
      if (hd?.winner_name) {
        cls = 'won';
        const firstName = hd.winner_name.split(' ')[0];
        inner = `<div style="font-size:.65rem;color:var(--teal-dark);font-weight:700;line-height:1">${h}</div><div style="font-size:.65rem;font-weight:800;color:var(--teal-dark);overflow:hidden;white-space:nowrap;text-overflow:ellipsis;max-width:100%;padding:0 2px">${firstName}</div>`;
      } else if (hd?.tied?.length) {
        cls = 'tied';
        inner = `<div style="font-size:.65rem;font-weight:600;line-height:1">${h}</div><div style="font-size:.75rem;font-weight:700">↕</div>`;
      }
      return `<div style="aspect-ratio:1;border-radius:8px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.1rem;overflow:hidden;border:1.5px solid var(--border);background:${cls==='won'?'var(--teal-light)':cls==='tied'?'#fef3c7':'var(--bg)'}">${inner}</div>`;
    }).join('');

    html += `
      <div class="card">
        <div class="card-title">🎯 FIGURAS (SKINS)</div>
        <div class="settlement-list" style="margin-bottom:.75rem">${rows}</div>
        <div style="display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:.35rem">${holeGrid}</div>
      </div>`;
  }

  // Altas y Bajas
  if (lb.altas_bajas?.length) {
    const rows = lb.altas_bajas.map((p, i) => {
      const rankColor = i === 0 ? 'var(--blue-badge)' : i === 1 ? '#60a5fa' : i === 2 ? '#8b5cf6' : 'var(--gray-light)';
      const hoyos = p.holes_played === 1 ? '1 hoyo' : `${p.holes_played} hoyos`;
      return `
        <div class="settlement-item">
          <div class="rank-circle" style="background:${rankColor}">${i + 1}</div>
          <div class="sett-info">
            <div class="sett-name">${p.player_name}</div>
            <div class="sett-sub">${hoyos} jugados</div>
          </div>
          <div style="flex-shrink:0;display:flex;gap:.35rem;align-items:center">
            <div style="text-align:center;background:#e0f2fe;border-radius:8px;padding:.3rem .5rem;min-width:40px">
              <div style="font-size:1.15rem;font-weight:900;color:#0369a1;line-height:1">${p.bajas}</div>
              <div style="font-size:.5rem;font-weight:700;color:#0369a1;letter-spacing:.02em;margin-top:.15rem">BAJAS</div>
            </div>
            <div style="text-align:center;background:#fee2e2;border-radius:8px;padding:.3rem .5rem;min-width:40px">
              <div style="font-size:1.15rem;font-weight:900;color:#dc2626;line-height:1">${p.altas}</div>
              <div style="font-size:.5rem;font-weight:700;color:#dc2626;letter-spacing:.02em;margin-top:.15rem">ALTAS</div>
            </div>
          </div>
        </div>`;
    }).join('');
    html += `<div class="card"><div class="card-title">↕️ ALTAS & BAJAS</div><div class="settlement-list">${rows}</div></div>`;
  }

  // Copenhague
  if (lb.copenhague) {
    const c = lb.copenhague;
    const aWins = c.holes_won_a > c.holes_won_b;
    const bWins = c.holes_won_b > c.holes_won_a;
    html += `
      <div class="card">
        <div class="card-title">🤝 COPENHAGUE</div>
        <div style="display:flex;gap:.75rem;align-items:center">
          <div style="flex:1;min-width:0;padding:.75rem .5rem;border-radius:var(--r-sm);
                      border:2px solid ${aWins?'var(--teal)':'var(--border)'};text-align:center">
            <div style="font-weight:900;font-size:1.6rem;color:var(--teal)">${c.holes_won_a}</div>
            <div style="font-size:.65rem;font-weight:700;color:var(--gray-text);text-transform:uppercase">Equipo A</div>
            <div style="font-size:.6rem;color:var(--gray-text);margin-top:.2rem;
                        white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${c.team_a.join(', ')}</div>
          </div>
          <div style="flex-shrink:0;text-align:center;color:var(--gray-text);font-size:.7rem;font-weight:700;padding:0 .25rem">
            <div>${c.holes_tied}</div>
            <div style="font-size:.55rem;text-transform:uppercase">emp</div>
          </div>
          <div style="flex:1;min-width:0;padding:.75rem .5rem;border-radius:var(--r-sm);
                      border:2px solid ${bWins?'var(--red)':'var(--border)'};text-align:center">
            <div style="font-weight:900;font-size:1.6rem;color:var(--red)">${c.holes_won_b}</div>
            <div style="font-size:.65rem;font-weight:700;color:var(--gray-text);text-transform:uppercase">Equipo B</div>
            <div style="font-size:.6rem;color:var(--gray-text);margin-top:.2rem;
                        white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${c.team_b.join(', ')}</div>
          </div>
        </div>
      </div>`;
  }

  if (!html) return `<div class="card"><div class="empty-state"><div class="empty-icon">📊</div><p>Sin scores aún. Entra scores en el Scorecard.</p></div></div>`;
  return html;
}
