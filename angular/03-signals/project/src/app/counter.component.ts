import { Component } from '@angular/core';

@Component({
  selector: 'app-counter',
  template: `
    <h2>Counter</h2>
    <!-- TODO: Display the count value -->
    <p>Count: </p>
    <!-- TODO: Add increment, decrement, and reset buttons -->
    <div class="buttons">
      <button>Increment</button>
      <button>Decrement</button>
      <button>Reset</button>
    </div>

    <!-- TODO: Display computed values -->
    <div class="stats">
      <p>Doubled: </p>
      <p>Squared: </p>
      <p>Is positive: </p>
    </div>
  `,
  styles: [`
    h2 { margin: 1rem 0 0.5rem; }
    .buttons { display: flex; gap: 0.5rem; margin: 0.5rem 0; }
    button { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; background: #1976d2; color: white; }
    .stats p { margin: 0.25rem 0; color: #555; }
  `]
})
export class CounterComponent {
  // TODO: Create signal for count starting at 0

  // TODO: Create computed signal for doubled value

  // TODO: Create computed signal for squared value

  // TODO: Create computed signal for isPositive

  // TODO: Create effect that logs count changes

  // TODO: Add increment method using update

  // TODO: Add decrement method

  // TODO: Add reset method using set
}
