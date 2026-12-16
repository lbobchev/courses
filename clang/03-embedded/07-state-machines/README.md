# Event-Driven State Machines in C23: A Table-Driven Engine, Timers, and a Simulated Kettle

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** ISO C23 (`-std=c23`), GCC 14.2

## What you will build

A small framework for event-driven devices and one device that uses it.
The framework has a fixed-size event queue.
It also has a set of software timers that post events when they expire.
It also has a table-driven finite state machine (FSM) engine with guards, transition actions, and entry and exit hooks.
The device is a simulated electric kettle with the states OFF, HEATING, KEEP_WARM, and ERROR.
It reacts to a button, the lid, the water temperature, and two timers (a safety watchdog and a keep-warm limit).
All tests run on a normal computer with simulated time.

## What you will learn

- Model a device as states, events, guards, and actions.
- Implement a transition table and a dispatch function that follow the run-to-completion rule.
- Build a fixed-size event queue and software timers with no dynamic memory.
- Place logic in entry and exit hooks and keep the transition table free of duplicates.
- Test a state machine with simulated time, including error paths and a failed sensor.
- Compare the table-driven style with `switch` and function-pointer styles.

## Before you start

**Prerequisites (skills)**

- You can use `struct`, `enum`, arrays of structs, and function pointers in C.
- You can write a ring buffer or a queue with a head index and a count.
- You can run `gcc` and `make`.
- You know what a timer tick is (a counter that advances in fixed steps).

**Setup**

1. Install `gcc` 14 or newer (or `clang` 19 or newer) and `make`.
2. Run these commands:

   ```
   cd project
   make test      # builds and runs the tests; they fail until you finish the tasks
   make           # builds the demo ./kettle_demo
   make asan
   make clean
   ```

The finished code is in `solution/`. Use the same commands there.

## 1. Finite state machines

1. A finite state machine (FSM) is in exactly one of a finite number of states at one time. It changes state (makes a transition) when an event (an input) occurs.
2. A Moore machine produces output that depends only on the state. In firmware, these are entry actions, for example "heater power is 100 percent while HEATING".
3. A Mealy machine produces output that depends on state and input. In firmware, these are transition actions.
4. Unified Modeling Language (UML) state machines combine both. They use transition actions plus entry and exit actions.
5. A state transition table lists, for each pair (state, event), the next state. Actions and conditions are added as extra columns.
6. Use an FSM in firmware because behavior depends on history. For example: "is the lid open and are we heating?"
7. A flag soup (`bool heating; bool warm; bool error;`) allows impossible combinations.
8. One state variable allows only the states that you list.
9. Draw the machine first (a diagram or a table), then write the code. The code is a copy of the table.
10. Terms used in this module:
    - State: a named situation of the device.
    - Event: something that happened (a button press, a timer expiry).
    - Guard: a condition that must be true for a transition to be taken.
    - Action: code that runs during a transition.
    - Entry and exit hooks: code that runs when a state is entered or left.
    - Internal transition: an event that runs an action but does not leave the state.

Source: https://en.wikipedia.org/wiki/Finite-state_machine (checked: definition, Moore and Mealy machines, transition tables, UML state machines combine transition actions with entry and exit actions).

## 2. The kettle: states and transitions

The device has four states and six events. `EV_NONE` is a reserved zero value that never occurs.

| From state | Event | Guard | Next state | What happens |
|---|---|---|---|---|
| OFF | `EV_BUTTON` | lid closed | HEATING | entry: power 100, start the 300 s watchdog |
| HEATING | `EV_BUTTON` | none | OFF | exit: stop the watchdog. entry of OFF: power 0 |
| HEATING | `EV_LID_OPENED` | none | OFF | same as above |
| HEATING | `EV_TEMP_BOILING` | none | KEEP_WARM | entry: power 20, one beep, start the 600 s keep-warm timer |
| HEATING | `EV_TIMER_WATCHDOG` | none | ERROR | entry: power 0, three beeps |
| KEEP_WARM | `EV_BUTTON` | none | OFF | exit: stop the keep-warm timer |
| KEEP_WARM | `EV_LID_OPENED` | none | OFF | same |
| KEEP_WARM | `EV_TIMER_KEEP_WARM` | none | OFF | same (the timer has already expired) |
| ERROR | `EV_BUTTON` | none | OFF | reset |

1. An event that has no row in the current state is ignored. For example, `EV_LID_OPENED` in ERROR is ignored. This is the default, and it is a feature: the table lists only what matters.
2. A row whose guard returns false does not fire. The dispatcher reports `FSM_GUARD_REJECTED`. Then a test can tell "no row" from "row, but refused".
3. Start timers in entry hooks and stop them in exit hooks. Then every path out of a state cleans up, and a new path cannot forget it. This is the main reason to use hooks.
4. The simulation model: heating at full power adds 1.0 degree Celsius each second (0.1 degree each 100 ms). The temperature is kept in tenths of a degree (`temp_dc`), so that all math is integer. 20.0 C to 100.0 C takes 80 s.
5. A "stuck sensor" fault freezes the temperature. Only the watchdog can then stop the heater. The test sets `sensor_stuck` to prove it.

Source: design of this course (the kettle is an invented device).

## 3. Run to completion

1. The rule: an FSM handles one event completely (guard, exit, action, entry) before it looks at the next event.
2. Consequence: an action must not call `fsm_dispatch` again. It posts a new event to the queue. The main loop dispatches it later. Nested dispatch would run an exit hook while another transition is half done.
3. Another consequence: all state changes happen in one place, the dispatcher. A bug search starts there.
4. In this module, `kettle_step` does this in order: it advances the timers (they post events), it simulates the temperature (it may post `EV_TEMP_BOILING`), and then it pops and dispatches every queued event.
5. Events can arrive from the outside at any time, for example from a button interrupt. The code that posts them must be safe for that.
6. In this module, the queue is not interrupt-safe, and the test posts from the main thread.
7. To post from an interrupt, protect the push and the pop with a critical section. Or use a single-producer single-consumer lock-free queue.
8. A queue that overflows must have a rule. This module drops the new event and counts it (`evq_dropped`). Other designs overwrite the oldest event or reset the machine. Choose on purpose and test the rule.
9. The size of the queue bounds the number of events that can wait. Choose it from the worst case: the number of events that can arrive during the longest handler.

Source: practice; the UML "run-to-completion" rule is described in the UML specification (NOT fetched): https://www.omg.org/spec/UML/ .

## 4. The event queue

1. Use a fixed array, a `head` index, and a `count`. Push at `(head + count) % N`. Pop at `head`. A separate count lets all `N` slots be used, so no slot is wasted.
2. An event is a small struct with an `id` and a 16-bit `data` field. The `data` field holds the timer slot, a sensor value, and so on.
3. Push returns `false` when the queue is full, and it increments `dropped`. Pop returns `false` when the queue is empty. The caller must handle both results.
4. Test wrap-around with several rounds, not only one fill.

```c
bool evq_push(evq_t *q, event_t ev)
{
    if (q->count == EVQ_CAPACITY) {
        q->dropped++;
        return false;
    }
    q->items[(q->head + q->count) % EVQ_CAPACITY] = ev;
    q->count++;
    return true;
}
```

5. `*q = (evq_t){};` clears a struct with the C23 empty initializer.

Source: https://en.cppreference.com/w/c/language/struct_initialization (checked: C23 allows `{}`; before C23 the brace list had to be non-empty).

## 5. Software timers

1. A hardware timer gives one tick, for example 1 ms. A timer service builds many "virtual" timers on top of it. The service is an array of slots, and each slot has `remaining_ms`.
2. `timers_tick(svc, elapsed_ms, queue)` is called from the main loop with the time that passed. A timer whose time is up posts an event with its event id and its slot number in `data`.
3. One-shot timers become inactive after they fire. Periodic timers reload.
4. A periodic timer must not lose events when the loop is late. For example, if `elapsed` is 350 ms and the period is 100 ms, then 3 or 4 periods passed. The code computes `over = elapsed - remaining` and posts `1 + over / period` events. It also sets `remaining = period - over % period`. Check the numbers: period 100, remaining 100, elapsed 450 gives over 350, so 4 events and remaining 50.
5. `timers_start` on a slot that is already running restarts it.
6. Zero duration is rejected (`false`). A timer with zero period would post events forever.
7. Use unsigned arithmetic, and compare differences, not absolute times. A 32-bit millisecond counter wraps after about 49.7 days. The service here uses relative times, so it does not wrap.
8. Slots are static. There is no allocation and no list. Each timer costs a few bytes.
9. A timer expiry becomes an event in the same queue as all other events. Therefore the FSM sees time as an ordinary input.

Source: practice. Behavior tested in `test_timers_oneshot` and `test_timers_periodic`.

## 6. The table-driven engine

1. Data: an array of `fsm_transition { state, event, guard, action, next }`, and an array of `fsm_state_hooks { entry, exit }` indexed by state.
2. The dispatcher scans the table for a row with the current state and the event. If the row has a guard and the guard returns false, the dispatcher keeps scanning. Two rows with the same state and event can then model "if A then X else Y". The first matching row wins. Order matters, so put the guarded row first.
3. On a match with `next != state` (an external transition), the engine does the following in order. It runs the exit hook of the old state, runs the action, sets the new state, and runs the entry hook of the new state. This is the UML order.
4. On a match with `next == state` (an internal transition), the engine runs the action only. There is no exit and no entry. This is a choice of this engine. UML also has "external self-transitions" that exit and re-enter. Add a flag if you need both.
5. `fsm_init` runs the entry hook of the initial state with a `nullptr` event. The device then starts in a consistent state (heater off). Hooks must accept a null event.
6. The result tells the caller what happened: `FSM_HANDLED`, `FSM_IGNORED` (no row), or `FSM_GUARD_REJECTED` (row, but guard false).
7. The engine knows nothing about kettles. It takes `void *ctx` and passes it to guards, actions, and hooks. The kettle code casts it back to `kettle_t *`. This is the C way of generic programming without templates.
8. The cost is a linear scan of the table. With 10 to 50 rows, this is fast enough. For large tables, sort by state and keep an index of the first row of each state. Or use a 2-D array `[state][event]`.
9. Keep the table `const`. It is then placed in read-only memory (flash on a microcontroller).
10. Use designated array initializers for the hooks, for example `[ST_OFF] = { .entry = entry_off }`. The order of the lines does not matter. A missing state is zero (no hooks).

```c
static const fsm_state_hooks kettle_hooks[ST_COUNT] = {
    [ST_OFF] = { .entry = entry_off },
    [ST_HEATING] = { .entry = entry_heating, .exit = exit_heating },
    [ST_KEEP_WARM] = { .entry = entry_keep_warm, .exit = exit_keep_warm },
    [ST_ERROR] = { .entry = entry_error },
};

static const fsm_transition kettle_table[] = {
    { ST_OFF,     EV_BUTTON,         guard_lid_closed, nullptr, ST_HEATING },
    { ST_HEATING, EV_BUTTON,         nullptr,          nullptr, ST_OFF },
    { ST_HEATING, EV_TEMP_BOILING,   nullptr,          nullptr, ST_KEEP_WARM },
    /* ... one row for each line of the table in section 2 ... */
};
```

11. The dispatcher:

```c
fsm_result fsm_dispatch(fsm_t *fsm, const event_t *ev)
{
    bool row_seen = false;
    for (size_t i = 0; i < fsm->table_len; i++) {
        const fsm_transition *t = &fsm->table[i];
        if (t->state != fsm->state || t->event != ev->id)
            continue;
        row_seen = true;
        if (t->guard && !t->guard(fsm->ctx, ev))
            continue;
        /* internal transition or exit, action, enter */
        return FSM_HANDLED;
    }
    return row_seen ? FSM_GUARD_REJECTED : FSM_IGNORED;
}
```

Source: design of this course. UML order of exit, action, entry: UML specification (NOT fetched). Designated array initializers were compile-checked with GCC 14.2 (`static_assert(sizeof tbl/sizeof tbl[0] == N)` passed).

## 7. Other ways to write a state machine

1. A nested `switch` looks like this: `switch (state) { case S_OFF: switch (event) { ... } }`. It is simple and fast for 3 to 5 states. It gets hard to read and to check when it grows. The compiler can warn about a missing `case` for an enum (`-Wswitch`). `-Wswitch-enum` also warns about a missing `case` when there is a `default`.
2. State functions use one function per state and a pointer `state_fn current`. The code is `current = current(event)`. This is the State pattern of the Gang of Four (GoF) in C. It groups the code by state, but the transitions are spread over many functions.
3. The table-driven style (this module) stores the transitions as data. It is the easiest style to review, to print, to test for coverage, and to generate from a diagram tool. Actions and guards are small functions.
4. Hierarchical state machines (statecharts) let states nest. A child state inherits the transitions of its parent. This removes repeated rows, for example "LID_OPENED goes to OFF" from both HEATING and KEEP_WARM. It needs a more complex engine. Consider it when the table has many repeated rows.
5. Compare the repeated rows of this module. `EV_LID_OPENED` and `EV_BUTTON` appear in both HEATING and KEEP_WARM. A parent state "ACTIVE" would hold them once.
6. Code generation: tools can write the C table from a diagram. The generated code looks like section 6.
7. A switch gives the compiler more information for optimization. A table gives the programmer more information for review. For safety work, review matters more.

```c
static const char *name(enum kettle_state s)
{
    switch (s) {
    case ST_OFF:       return "OFF";
    case ST_HEATING:   return "HEATING";
    case ST_KEEP_WARM: return "KEEP_WARM";
    case ST_ERROR:     return "ERROR";
    case ST_COUNT:     break;
    }
    return "?";
}
```

Leave out `default` in a `switch` over an enum. Then GCC warns when you add a state and forget a case.

Source: https://en.wikipedia.org/wiki/Finite-state_machine (checked: UML state machines nest states). Design patterns: Gamma, Helm, Johnson, Vlissides, "Design Patterns", Addison-Wesley, 1994, chapter on State (NOT fetched). `-Wswitch` in `-Wall` and `-Wswitch-enum`: GCC manual (NOT fetched; `-Wswitch-enum` compiled cleanly on the test code).

## 8. C23 language features that help

1. `constexpr` is for timeouts, limits, and sizes. For example: `constexpr uint32_t WATCHDOG_MS = 300'000;`. The digit separator `'` improves readability.
2. `enum kettle_state { ST_OFF, ..., ST_COUNT };` The last enumerator is the count. Use it for array sizes.
3. `[[fallthrough]];` marks an intended fall through in a `switch`. It must be followed by a `case` or `default` label in the same `switch`. It silences `-Wimplicit-fallthrough` and does not change behavior.
4. `unreachable()` (header `<stddef.h>`, C23) tells the compiler that a path never runs. If the path does run, the behavior is undefined. Use it only after you checked all enumerators. In a driver for real hardware, prefer a safe fallback, for example `return "?";`.
5. `nullptr` is for the optional guard and action.
6. `bool` is a keyword.
7. An empty initializer `{}` zero-initializes a struct.
8. `static_assert` checks that a table has an entry for every state: `static_assert(sizeof kettle_hooks / sizeof kettle_hooks[0] == ST_COUNT);`.

Source: https://en.cppreference.com/w/c/language/attributes/fallthrough (checked: placement rule and effect on warnings). https://en.cppreference.com/w/c/program/unreachable (checked: header `<stddef.h>`, C23, undefined behavior if reached). Digit separators, `constexpr`, `nullptr`: compile-checked with GCC 14.2.

## 9. Testing state machines

1. Test the engine with a tiny machine of your own: 3 states and a log of hook calls. The test then does not depend on kettle details. The module does this. The log must read exit, action, entry for an external transition.
2. Test each kind of result: handled, ignored, guard rejected, internal transition, and initial entry hook.
3. Test the device by scenario. Cover the normal path (heat, boil, keep warm, off), each interruption (lid, button), each failure (stuck sensor), and the recovery.
4. Check state, outputs, and timers after each step. A leaked timer is a common bug. After a transition, the timers of the old state must be stopped.
5. Test in simulated time. The tests call `kettle_step(&k, 100)` many times. There is no real clock and no sleeping. 80 seconds of device time run in microseconds.
6. Coverage target: each row of the table is taken at least once, and each guard is true once and false once.
7. Property tests are not in this module. They feed random events and check invariants, such as "power is 0 whenever the state is OFF or ERROR".
8. Run `make asan` to catch index errors in the tables.

Source: practice; tests of this module use points 1 to 6.

## 10. Pitfalls

1. Calling `fsm_dispatch` from inside an action breaks run to completion. Post an event instead.
2. Starting a timer in an action but stopping it nowhere is a bug. Put start and stop in entry and exit hooks.
3. The same event can come twice. The transition must be safe when repeated.
4. A queue that is too small drops events silently. Count drops, and test the case.
5. Mixing the rule "unknown events are ignored" with the rule "unknown events are errors" causes confusion. Choose one and write it down.
6. Putting the same condition in many guards is a mistake. Compute it once, in one function.
7. Using flags next to the state variable is a mistake. If you need a flag that changes behavior, it is probably a new state.
8. Row order with guards matters. The guarded row must come before the unguarded row for the same state and event.
9. Zero as a valid event id is a mistake. This module reserves `EV_NONE` as 0, so that a zeroed event does not trigger a transition by accident.

Source: practice.

## Coming from another language

- Python: libraries such as `transitions` use the same model. Here the table is a constant array.
- Rust: an `enum` for the state and a `match` on `(state, event)` is the compile-checked version of the same machine.

## Project tasks

Each task has a number. Task n matches the marker `TODO(n)` in the code.

1. **Event queue.** Goal: implement `evq_push` and `evq_pop` in `evq.c`. Tests: order, capacity 8, `dropped` counter after two failed pushes, wrap-around over five rounds.
2. **Software timers.** Goal: implement `timers_start`, `timers_stop`, `timers_active`, and `timers_tick` in `swtimer.c`. Tests: one-shot timers fire once at the exact tick and become inactive. Periodic timers fire again and catch up after a long tick. Stopped timers do not fire. A bad slot or a zero duration is rejected.
3. **Dispatcher.** Goal: implement `fsm_dispatch` in `fsm.c` as in section 6. Tests: guard true and false, ignored events, internal transition (no hooks), hook order exit then action then entry.
4. **Transition table.** Goal: write the nine rows of the table of section 2 in `kettle.c`. Replace the placeholder row. Tests: the kettle scenarios reach the right states.
5. **Hooks and guard.** Goal: implement `guard_lid_closed` and the entry and exit hooks (power, beeps, timers). Tests: power values, beep counts (1 after boiling, 3 after an error), and watchdog and keep-warm timers that start and stop at the right times.
6. **The main step.** Goal: implement `kettle_step` (timers, temperature, event loop). Tests: 80 s of heating reaches KEEP_WARM with 100.0 C, keep warm ends after 600 s, a stuck sensor ends in ERROR after 300 s, and eight queued button events are all handled.

## Run the tests

```
cd solution && make test
```

Expected result for `solution/`: `210 passed, 0 failed`. The unchanged starter in `project/` gives `48 passed, 162 failed` and a non-zero exit code.

## Common mistakes

- Dispatch an event inside an action.
- Forget to stop the watchdog in the exit hook of HEATING. The device then goes to ERROR later from the OFF state. The table ignores the event, but the timer slot is wasted and the queue can fill.
- Update the temperature before the timers, or after the dispatch. The order of events then changes between runs.
- Compare `elapsed_ms < remaining` with the wrong operator, and miss the exact tick.
- Use `next == state` and expect exit and entry hooks to run.
- Index the hooks array with a state number that is not smaller than `ST_COUNT`.

## Going further

- Add a state `ST_DESCALE` that you enter with a long button press. The long press is an event from a timer that starts on `EV_BUTTON`. The state blinks a light with a periodic timer.
- Add a `fsm_validate` function that checks the table at start-up. It checks that every state and event number is in range, and that no row is hidden by an earlier unguarded row.
- Add a trace hook to the engine that prints each transition. Use it in `main.c`.
- Add a parent state to the engine so that `LID_OPENED` is written once.

## Verification status

Run on 2026-12-14 with GCC 14.2.0 (Debian, glibc 2.41):

- `solution/`: `make test` gave `210 passed, 0 failed`. `make asan` gave `210 passed, 0 failed`. `./kettle_demo` printed the state changes `HEATING` at 0 ms and `KEEP_WARM` at 80000 ms with power 20 percent, 100.0 C, 1 beep.
- `project/`: `make` builds with 0 warnings. `make test` gave `48 passed, 162 failed`, exit code 2.
- A small test program with `unreachable()`, `[[fallthrough]]`, designated array initializers, and `-Wswitch-enum` compiled and ran with GCC 14.2.
- clang 19: NOT RUN for this module.

## Sources

The "checked" label means the fact was read in that source or run with GCC 14.2. "NOT fetched" means the source was not read.

- https://en.wikipedia.org/wiki/Finite-state_machine : checked: FSM definitions, Moore and Mealy machines, transition tables, UML state machines combine transition actions with entry and exit actions, UML state machines nest states. Used in sections 1 and 7.
- https://en.cppreference.com/w/c/language/struct_initialization : checked: C23 allows the empty initializer `{}`. Before C23 the brace list had to be non-empty. Used in section 4.
- https://en.cppreference.com/w/c/language/attributes/fallthrough : checked: placement rule and effect of `[[fallthrough]]` on warnings. Used in section 8.
- https://en.cppreference.com/w/c/program/unreachable : checked: `unreachable()` is in header `<stddef.h>`, is C23, and gives undefined behavior if reached. Used in section 8.
- https://www.omg.org/spec/UML/ : NOT fetched. Cited for the UML run-to-completion rule (section 3) and the UML order of exit, action, and entry (section 6).
- Gamma, Helm, Johnson, Vlissides, "Design Patterns", Addison-Wesley, 1994, chapter on State: NOT fetched. Cited for the State pattern (section 7).
- GCC manual, options `-Wswitch` (in `-Wall`) and `-Wswitch-enum`: NOT fetched. `-Wswitch-enum` compiled cleanly on the test code (section 7).
- Design of this course: the kettle is an invented device (sections 2 and 6).
- Practice: sections 3, 5, 9, and 10. Behavior of the timer tests in section 5 was tested in `test_timers_oneshot` and `test_timers_periodic`.
- Not checked against a source: the UML run-to-completion text, the GoF State pattern chapter, `-Wswitch` and `-Wswitch-enum` details, and the kettle behavior (invented).

Content without a source is the author's own design.
