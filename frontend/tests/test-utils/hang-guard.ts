// How long a frontend test, hook or spawned process runs before it counts as hung.
//
// It is a guard against hangs, not a speed budget: a test's time on the wall grows with how busy
// the machine is, so a limit near a test's usual time fails tests whose code is right whenever a
// second suite runs beside them. Speed is judged by the scale benchmark (cranepm-answers-at-once).
// Sized from the slowest unit test, about 3.3 s on an idle machine, times the worst slowdown seen
// under load, about 29 times (the generated-types test, 0.34 s idle, 9.9 s on 2026-11-27).
export const HANG_GUARD_MS = 120_000;
