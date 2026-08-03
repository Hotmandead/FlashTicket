import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  vus: 100, // Lesson 2c peak concurrency (reuse for 3e After)
  duration: "5s",
};

const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";
const NUM_USERS = 20;
const TOTAL_TICKETS = 10000;

export function setup() {
  const userIds = [];

  for (let i = 0; i < NUM_USERS; i++) {
    const res = http.post(
      `${BASE_URL}/users`,
      JSON.stringify({ email: `loadtest-${i}@example.com` }),
      { headers: { "Content-Type": "application/json" } },
    );
    check(res, { "user created": (r) => r.status === 201 });
    if (res.status !== 201) {
      throw new Error(`Failed to create user: ${res.status} ${res.body}`);
    }
    userIds.push(res.json().id);
  }

  const eventRes = http.post(
    `${BASE_URL}/events`,
    JSON.stringify({
      name: "k6 ticket drop",
      total_tickets: TOTAL_TICKETS,
    }),
    { headers: { "Content-Type": "application/json" } },
  );
  check(eventRes, { "event created": (r) => r.status === 201 });
  if (eventRes.status !== 201) {
    throw new Error(`Failed to create event: ${eventRes.status} ${eventRes.body}`);
  }

  return { eventId: eventRes.json().id, userIds };
}

export default function (data) {
  const userId = data.userIds[(__VU - 1) % data.userIds.length];

  const res = http.post(
    `${BASE_URL}/events/${data.eventId}/purchase`,
    JSON.stringify({ user_id: userId }),
    { headers: { "Content-Type": "application/json" } },
  );

  check(res, {
    "purchase ok or sold out": (r) => r.status === 201 || r.status === 409,
  });

  sleep(0.1);
}