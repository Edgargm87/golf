/**
 * api.js — capa de comunicación con el backend FastAPI.
 * Todas las llamadas fetch pasan por aquí.
 */

const BASE = '/api';

async function req(method, path, body = null) {
  const opts = { method, headers: { 'Content-Type': 'application/json' } };
  if (body !== null) opts.body = JSON.stringify(body);
  const res = await fetch(`${BASE}${path}`, opts);
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try { detail = (await res.json()).detail || detail; } catch (_) {}
    throw new Error(detail);
  }
  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  players: {
    list:    ()         => req('GET',   '/players'),
    create:  (data)     => req('POST',  '/players', data),
    update:  (id, data) => req('PATCH', `/players/${id}`, data),
    get:     (id)       => req('GET',   `/players/${id}`),
    history: (id)       => req('GET',   `/players/${id}/history`),
  },

  courses: {
    list: ()   => req('GET', '/courses'),
    get:  (id) => req('GET', `/courses/${id}`),
  },

  rounds: {
    list:              (status)      => req('GET',   `/rounds${status ? `?status=${status}` : ''}`),
    create:            (data)        => req('POST',  '/rounds', data),
    get:               (id)          => req('GET',   `/rounds/${id}`),
    setStatus:         (id, status)  => req('PATCH', `/rounds/${id}/status?status=${status}`),
    getCourse:         (id)          => req('GET',   `/rounds/${id}/courses`),
    verifyPin:         (id, pin)     => req('POST',  `/rounds/${id}/verify-pin`, { pin }),
    checkPlayerActive: (playerId)    => req('GET',   `/rounds/player-check/${playerId}`),
  },

  scores: {
    list:       (roundId)            => req('GET',    `/rounds/${roundId}/scores`),
    byPlayer:   (roundId, playerId)  => req('GET',    `/rounds/${roundId}/scores/${playerId}`),
    submit:     (roundId, scores)    => req('POST',   `/rounds/${roundId}/scores`, { scores }),
    delete:     (roundId, pid, hole) => req('DELETE', `/rounds/${roundId}/scores/${pid}/${hole}`),
  },

  leaderboard: {
    get: (roundId) => req('GET', `/rounds/${roundId}/leaderboard`),
  },

  settlements: {
    calculate: (roundId) => req('POST', `/rounds/${roundId}/settlements/calculate`),
    get:       (roundId) => req('GET',  `/rounds/${roundId}/settlements`),
  },

  settings: {
    verifyAdminPin: (pin)                  => req('POST', '/settings/verify-admin-pin', { pin }),
    setAdminPin:    (current_pin, new_pin) => req('POST', '/settings/set-admin-pin', { current_pin, new_pin }),
  },
};
