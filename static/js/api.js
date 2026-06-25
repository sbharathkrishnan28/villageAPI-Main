async function apiGet(path) {
  const headers = {};
  if (session.apiKey) headers['X-API-Key'] = session.apiKey;
  return fetch(API_BASE + path, { headers });
}

async function apiPost(path, body, auth = true) {
  const headers = { 'Content-Type': 'application/json' };
  if (auth && session.apiKey) headers['X-API-Key'] = session.apiKey;
  return fetch(API_BASE + path, { method: 'POST', headers, body: JSON.stringify(body) });
}

async function apiPut(path, body) {
  const headers = { 'Content-Type': 'application/json' };
  if (session.apiKey) headers['X-API-Key'] = session.apiKey;
  return fetch(API_BASE + path, { method: 'PUT', headers, body: JSON.stringify(body) });
}

async function adminGet(path) {
  return fetch(API_BASE + path, {
    headers: { 'Authorization': 'Bearer ' + session.adminToken }
  });
}

async function adminPatch(path, body) {
  return fetch(API_BASE + path, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + session.adminToken }
  });
}
