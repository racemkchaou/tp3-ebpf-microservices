import http from 'k6/http';
import { check } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const MODE = __ENV.MODE || 'constant';
const RATE = parseInt(__ENV.RATE || '50');
const DURATION = __ENV.DURATION || '3m';

const scenarios = {
  // Debit constant (Parties 3 et scenario 1 de la Partie 4)
  constant: {
    executor: 'constant-arrival-rate',
    rate: RATE,
    timeUnit: '1s',
    duration: DURATION,
    preAllocatedVUs: 50,
    maxVUs: 500,
  },
  // Montee progressive jusqu'a 150 RPS (scenario 2 de la Partie 4)
  ramp: {
    executor: 'ramping-arrival-rate',
    startRate: 20,
    timeUnit: '1s',
    preAllocatedVUs: 150,
    maxVUs: 400,
    stages: [
      { target: 50, duration: '1m' },
      { target: 75, duration: '1m' },
      { target: 100, duration: '1m' },
      { target: 125, duration: '1m' },
      { target: 150, duration: '1m' },
    ],
  },
};

export const options = {
  scenarios: { charge: scenarios[MODE] },
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
};

export default function () {
  const payload = JSON.stringify({ item: 'laptop', quantity: 2 });
  const res = http.post(`${BASE_URL}/order`, payload, {
    headers: { 'Content-Type': 'application/json' },
    timeout: '2s',
  });
  check(res, { 'statut 200': (r) => r.status === 200 });
}