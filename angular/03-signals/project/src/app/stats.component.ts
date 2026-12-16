import { Component, signal } from '@angular/core';

@Component({
  selector: 'app-stats',
  template: `
    <h2>Statistics</h2>
    <!-- TODO: Add input for new numbers -->
    <div class="input-row">
      <input #numInput type="number" placeholder="Enter a number" />
      <button>Add Number</button>
    </div>

    <!-- TODO: Display the number list -->
    <div class="numbers">
      <h3>Numbers:</h3>
      <!-- TODO: Use @for to render all numbers -->
    </div>

    <!-- TODO: Display computed statistics -->
    <div class="computed">
      <p>Count: </p>
      <p>Sum: </p>
      <p>Average: </p>
      <p>Min: </p>
      <p>Max: </p>
    </div>
  `,
  styles: [`
    h2 { margin: 1rem 0 0.5rem; }
    .input-row { display: flex; gap: 0.5rem; margin: 0.5rem 0; }
    input { padding: 0.5rem; border: 1px solid #ddd; border-radius: 4px; }
    button { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; background: #1976d2; color: white; }
    .numbers { margin: 1rem 0; }
    .computed p { margin: 0.25rem 0; }
  `]
})
export class StatsComponent {
  // TODO: Create signal for number array

  // TODO: Create computed signals for count, sum, average, min, max

  // TODO: Add addNumber() method
}
