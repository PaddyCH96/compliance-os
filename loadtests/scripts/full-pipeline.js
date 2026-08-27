import http from 'k6/http';
import { check, sleep } from 'k6';
import { BASE_URL } from '../config.js';

export const options = {
  vus: 10,
  duration: '1m',
};

export function setup() {
  const registerRes = http.post(`${BASE_URL}/auth/register`, JSON.stringify({
    email: 'pipeline@test.com',
    password: 'testpass123',
    full_name: 'Pipeline Test User',
    org_name: 'Pipeline Test Org',
    org_gstin: '27AAAAA0000A1Z5',
  }), { headers: { 'Content-Type': 'application/json' } });

  return { token: JSON.parse(registerRes.body).access_token };
}

export default function (data) {
  const headers = {
    'Authorization': `Bearer ${data.token}`,
  };

  const content = `
    TAX INVOICE - Pipeline Vendor
    GSTIN: 27ABCDE1234F1Z5 | Date: 2024-01-15 | No: PIPE-001
    Total: 5900.00 | GST: 900.00
  `;

  const uploadRes = http.post(`${BASE_URL}/upload/`, {
    file: http.file(content, 'invoice.txt', 'text/plain'),
  }, { headers });

  check(uploadRes, { 'upload status 200': (r) => r.status === 200 });

  if (uploadRes.status === 200) {
    sleep(2);

    const txRes = http.get(`${BASE_URL}/transactions/`, { headers });
    check(txRes, { 'transactions after upload': (r) => r.status === 200 });

    const summaryRes = http.get(`${BASE_URL}/transactions/summary?month=2024-01`, { headers });
    check(summaryRes, { 'summary after upload': (r) => r.status === 200 });
  }

  sleep(1);
}
