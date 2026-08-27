import http from 'k6/http';
import { check, sleep } from 'k6';
import { BASE_URL } from '../config.js';

export const options = {
  vus: 5,
  duration: '30s',
};

export default function () {
  const res = http.get(`${BASE_URL}/health`);
  check(res, {
    'health status is 200': (r) => r.status === 200,
    'health has version': (r) => JSON.parse(r.body).version === '3.0.0',
  });
  sleep(1);
}
