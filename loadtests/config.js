export const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

export const thresholds = {
  http_req_duration: ['p(95)<500', 'p(99)<1500'],
  http_req_failed: ['rate<0.01'],
  http_reqs: ['rate>50'],
};

export const options = {
  thresholds,
};
