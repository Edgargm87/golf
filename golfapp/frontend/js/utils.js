/**
 * utils.js — helpers globales, accesibles desde todos los módulos.
 * No importa nada de otros módulos de la app.
 */

/** Formatea un número como COP (pesos colombianos). */
export function formatCOP(amount) {
  const abs = Math.abs(amount);
  const formatted = new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(abs);
  return amount < 0 ? `−${formatted}` : formatted;
}

/** Etiqueta de score vs par: "Eagle", "Birdie", "Par", "Bogey", etc. */
export function scoreLabel(net, par) {
  const diff = net - par;
  if (diff <= -2) return { text: 'Eagle', cls: 'eagle' };
  if (diff === -1) return { text: 'Birdie', cls: 'birdie' };
  if (diff === 0)  return { text: 'Par', cls: 'par' };
  if (diff === 1)  return { text: 'Bogey', cls: 'bogey' };
  return { text: `+${diff}`, cls: 'double' };
}

/** Formatea un diferencial vs par: "-2", "E", "+3". */
export function formatVsPar(diff) {
  if (diff === 0) return 'E';
  return diff > 0 ? `+${diff}` : `${diff}`;
}

/** Clase CSS para colorear un monto. */
export function amountClass(amount) {
  if (amount > 0) return 'amount-positive';
  if (amount < 0) return 'amount-negative';
  return 'amount-zero';
}

/** Muestra un toast de notificación. */
export function showToast(msg, type = '') {
  const container = document.getElementById('toast-container');
  if (!container) return;
  const el = document.createElement('div');
  el.className = `toast${type ? ' ' + type : ''}`;
  el.textContent = msg;
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = '0';
    el.style.transition = 'opacity .3s';
    setTimeout(() => el.remove(), 300);
  }, 3000);
}

/** Formatea "2026-04-21" → "21 abr 2026". */
export function formatDate(isoDate) {
  if (!isoDate) return '—';
  const [y, m, d] = isoDate.split('-');
  const months = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'];
  return `${parseInt(d)} ${months[parseInt(m) - 1]} ${y}`;
}

/** Genera HTML de un spinner de carga. */
export function spinnerHTML() {
  return `<div class="loading-spinner"><div class="spinner"></div><p>Cargando…</p></div>`;
}

/** Genera HTML de estado vacío. */
export function emptyStateHTML(icon, msg) {
  return `<div class="empty-state"><div class="empty-icon">${icon}</div><p>${msg}</p></div>`;
}

/** Genera puntos de golpes recibidos. */
export function strokeDots(n) {
  return Array(n).fill('<span class="stroke-dot"></span>').join('');
}

/** Nombres amigables para tipos de juego. */
export const GAME_LABELS = {
  medal:       '🏅 Medal',
  skins:       '🎯 Figuras',
  copenhague:  '🤝 Copenhague',
  altas_bajas: '↕️ Altas & Bajas',
};
