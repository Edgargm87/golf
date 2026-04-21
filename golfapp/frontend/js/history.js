/**
 * history.js — Historial con stats globales en sidebar.
 */
import { api } from './api.js';
import { formatDate, formatCOP, GAME_LABELS } from './utils.js';

export async function renderHistory(container) {
  container.innerHTML = `<div class="loading-spinner"><div class="spinner"></div><p>Cargando historial…</p></div>`;

  let rounds;
  try { rounds = await api.rounds.list(); }
  catch (e) {
    container.innerHTML = `<div class="card"><p style="color:var(--red)">Error: ${e.message}</p></div>`;
    return;
  }

  const completed  = rounds.filter(r => r.status === 'completed').length;
  const courses    = new Set(rounds.map(r => r.course_name)).size;
  const totalHoles = rounds.reduce((a, r) => a + (r.holes_completed || 0), 0);

  const sidebar = `
    <div class="card">
      <div class="card-title">📈 STATS GLOBALES</div>
      <div class="stats-grid">
        <div class="stat-card">
          <span class="stat-icon">🏌️</span>
          <div class="stat-val">${rounds.length}</div>
          <div class="stat-key">Jornadas</div>
        </div>
        <div class="stat-card">
          <span class="stat-icon">⛳</span>
          <div class="stat-val">${courses}</div>
          <div class="stat-key">Canchas</div>
        </div>
      </div>
      <div class="stats-grid">
        <div class="stat-card">
          <span class="stat-icon">✅</span>
          <div class="stat-val">${completed}</div>
          <div class="stat-key">Terminadas</div>
        </div>
        <div class="stat-card">
          <span class="stat-icon">🎯</span>
          <div class="stat-val">${totalHoles}</div>
          <div class="stat-key">Hoyos totales</div>
        </div>
      </div>
    </div>

    <div class="card-dark">
      <div class="card-title card-title-dark">⚡ IMPACTO DEL JUEGO</div>
      <div class="mesa-row">
        <span class="mesa-key">Hoyos Competidos</span>
        <span class="mesa-val" style="font-size:1.5rem;font-weight:900">${totalHoles}</span>
      </div>
      <div style="margin-top:.75rem;font-size:.72rem;opacity:.5;line-height:1.5">
        Toda tu actividad de golf está guardada en este servidor.
      </div>
    </div>
  `;

  const list = rounds.length
    ? rounds.map((r, i) => `
        <div class="history-item" onclick="showRoundDetail(${r.id}, this.closest('.app-main'))">
          <div class="history-num">${String(i + 1).padStart(2, '0')}</div>
          <div class="history-info">
            <div class="history-course">${r.course_name.split('(')[0].trim()}</div>
            <div class="history-meta2">
              <span>📅 ${formatDate(r.date)}</span>
              <span>👥 ${r.player_count} jugadores</span>
            </div>
            <div style="margin-top:.3rem;display:flex;gap:.35rem;flex-wrap:wrap">
              ${r.game_types.map(g => `<span class="tag tag-teal" style="font-size:.6rem">${GAME_LABELS[g]||g}</span>`).join('')}
            </div>
          </div>
          <div style="display:flex;flex-direction:column;align-items:flex-end;gap:.4rem;flex-shrink:0">
            <span class="history-status ${r.status === 'completed' ? 'status-completed' : 'status-active'}">
              ${r.status === 'completed' ? 'TERMINADO' : 'EN CURSO'}
            </span>
            <span style="font-size:.7rem;color:var(--gray-text)">›</span>
          </div>
        </div>`)
      .join('')
    : `<div class="empty-state"><div class="empty-icon">📅</div><p>No hay jornadas registradas.</p></div>`;

  container.innerHTML = `
    <div class="section-title" style="margin-bottom:1rem">📅 HISTORIAL DE JORNADAS</div>
    <div class="sidebar-layout">
      <div class="card"><div id="history-list">${list}</div></div>
      <div>${sidebar}</div>
    </div>
  `;

  window.showRoundDetail = async (roundId, mainEl) => {
    const target = document.getElementById('history-list');
    if (!target) return;
    target.innerHTML = `<div class="loading-spinner"><div class="spinner"></div></div>`;

    let round, settlements;
    try {
      [round, settlements] = await Promise.all([
        api.rounds.get(roundId),
        api.settlements.get(roundId).catch(() => null),
      ]);
    } catch (e) {
      target.innerHTML = `<p style="color:var(--red)">Error: ${e.message}</p>`; return;
    }

    const settRows = settlements?.summary?.map((s, i) => {
      const isPos = s.total > 0;
      const rankColor = i === 0 ? 'var(--blue-badge)' : i < 2 ? '#60a5fa' : 'var(--gray-light)';
      return `
        <div class="settlement-item ${isPos ? 'positive' : s.total < 0 ? 'negative' : ''}">
          <div class="rank-circle" style="background:${rankColor}">${i + 1}</div>
          <div class="sett-info">
            <div class="sett-name">${s.player_name}</div>
            <div class="sett-sub">RESULTADO FINAL</div>
          </div>
          <div style="flex-shrink:0;text-align:right">
            <div class="sett-amount ${isPos ? 'amount-pos' : s.total < 0 ? 'amount-neg' : 'amount-zero'}">
              ${isPos ? '+' : ''}$ ${Math.abs(s.total).toLocaleString('es-CO')}
            </div>
            <div class="sett-label ${isPos ? 'cobra-label' : s.total < 0 ? 'paga-label' : ''}">
              ${isPos ? 'COBRA' : s.total < 0 ? 'PAGA' : 'PAR'}
            </div>
          </div>
        </div>`;
    }).join('') || '';

    target.innerHTML = `
      <button class="btn btn-outline btn-sm" onclick="renderHistory(document.getElementById('app'))"
              style="margin-bottom:1rem">← Volver</button>

      <div style="margin-bottom:.75rem">
        <div class="section-title" style="font-size:.95rem">${round.course_name}</div>
        <div style="font-size:.78rem;color:var(--gray-text);margin-top:.2rem">
          ${formatDate(round.date)} · ${round.player_count} jugadores
        </div>
        <div style="display:flex;gap:.35rem;flex-wrap:wrap;margin-top:.4rem">
          ${round.game_types.map(g => `<span class="tag tag-teal">${GAME_LABELS[g]||g}</span>`).join('')}
        </div>
      </div>

      ${settRows ? `
        <div style="margin-bottom:1rem">
          <div class="card-title">💰 Liquidación Final</div>
          <div class="settlement-list">${settRows}</div>
        </div>` : `
        <div style="background:var(--teal-light);border-radius:var(--r-sm);padding:.75rem;margin-bottom:1rem;font-size:.82rem;color:var(--teal-dark)">
          Esta jornada no tiene liquidación calculada.
        </div>`}

      <div>
        <div class="card-title">👤 Jugadores</div>
        <div style="display:flex;flex-wrap:wrap;gap:.4rem">
          ${round.players.map(p =>
            `<span class="tag tag-teal">${p.name} (${p.playing_handicap})</span>`
          ).join('')}
        </div>
      </div>
    `;
    window.renderHistory = renderHistory;
  };

  window.renderHistory = renderHistory;
}
