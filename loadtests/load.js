import http from 'k6/http';
import { check, sleep } from 'k6';
import { BASE_URL, thresholds } from '../config.js';

export const options = {
  vus: 50,
  duration: '5m',
  thresholds: {
    ...thresholds,
    http_req_duration: ['p(95)<500', 'p(99)<1500'],
  },
};

let authToken = '';

export function setup() {
  const loginRes = http.post(`${BASE_URL}/auth/login`, JSON.stringify({
    email: 'loadtest@test.com',
    password: 'testpass123',
  }), { headers: { 'Content-Type': 'application/json' } });

  if (loginRes.status === 200) {
    return { token: JSON.parse(loginRes.body).access_token };
  }

  const registerRes = http.post(`${BASE_URL}/auth/register`, JSON.stringify({
    email: 'loadtest@test.com',
    password: 'testpass123',
    full_name: 'Load Test User',
    org_name: 'Load Test Org',
    org_gstin: '27AAAAA0000A1Z5',
  }), { headers: { 'Content-Type': 'application/json' } });

  return { token: JSON.parse(registerRes.body).access_token };
}

export default function (data) {
  const headers = {
    'Authorization': `Bearer ${data.token}`,
    'Content-Type': 'application/json',
  };

  const healthRes = http.get(`${BASE_URL}/health`);
  check(healthRes, { 'health status 200': (r) => r.status === 200 });

  const transactionsRes = http.get(`${BASE_URL}/transactions/`, { headers });
  check(transactionsRes, { 'transactions status 200': (r) => r.status === 200 });

  const summaryRes = http.get(`${BASE_URL}/transactions/summary?month=2024-01`, { headers });
  check(summaryRes, { 'summary status 200': (r) => r.status === 200 });

  const docsRes = http.get(`${BASE_URL}/documents/`, { headers });
  check(docsRes, { 'documents status 200': (r) => r.status === 200 });

  sleep(1);
}
