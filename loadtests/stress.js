import http from 'k6/http';
import { check, sleep } from 'k6';
import { BASE_URL, thresholds } from '../config.js';

export const options = {
  stages: [
    { duration: '30s', target: 50 },
    { duration: '1m', target: 100 },
    { duration: '30s', target: 200 },
    { duration: '1m', target: 200 },
    { duration: '30s', target: 0 },
  ],
  thresholds: {
    ...thresholds,
    http_req_duration: ['p(95)<1000', 'p(99)<3000'],
  },
};

export function setup() {
  const registerRes = http.post(`${BASE_URL}/auth/register`, JSON.stringify({
    email: 'stress@test.com',
    password: 'testpass123',
    full_name: 'Stress Test User',
    org_name: 'Stress Test Org',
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

  const docsRes = http.get(`${BASE_URL}/documents/`, { headers });
  check(docsRes, { 'documents status 200': (r) => r.status === 200 });

  sleep(0.5);
}
