import { Component, computed, signal } from '@angular/core';

@Component({
  selector: 'app-stats',
  template: `
    <h2>Statistics</h2>

    <div class="input-row">
      <input #numInput type="number" placeholder="Enter a number" (keydown.enter)="addNumber(numInput.value); numInput.value = ''" />
      <button (click)="addNumber(numInput.value); numInput.value = ''">Add Number</button>
    </div>

    <div class="numbers">
      <h3>Numbers:</h3>
      @if (numbers().length > 0) {
        <div class="tags">
          @for (num of numbers(); track $index) {
            <span class="tag">{{ num }}</span>
          }
        </div>
      } @else {
        <p class="empty">No numbers added yet.</p>
      }
    </div>

    <div class="computed">
      <h3>Statistics:</h3>
      <p>Count: {{ count() }}</p>
      <p>Sum: {{ sum() }}</p>
      <p>Average: {{ average() }}</p>
      <p>Min: {{ min() }}</p>
      <p>Max: {{ max() }}</p>
    </div>
  `,
  styles: [`
    h2 { margin: 1rem 0 0.5rem; }
    h3 { margin: 0.5rem 0 0.25rem; }
    .input-row { display: flex; gap: 0.5rem; margin: 0.5rem 0; }
    input { padding: 0.5rem; border: 1px solid #ddd; border-radius: 4px; flex: 1; }
    button { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; background: #1976d2; color: white; }
    .tags { display: flex; flex-wrap: wrap; gap: 0.5rem; }
    .tag { background: #e3f2fd; color: #1565c0; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.9rem; }
    .empty { color: #999; font-style: italic; }
    .computed { margin-top: 0.5rem; padding: 0.5rem; background: #f3e5f5; border-radius: 4px; }
    .computed p { margin: 0.15rem 0; }
  `]
})
export class StatsComponent {
  numbers = signal<number[]>([]);

  count = computed(() => this.numbers().length);
  sum = computed(() => this.numbers().reduce((a, b) => a + b, 0));
  average = computed(() => this.numbers().length > 0 ? this.sum() / this.numbers().length : 0);
  min = computed(() => this.numbers().length > 0 ? Math.min(...this.numbers()) : 0);
  max = computed(() => this.numbers().length > 0 ? Math.max(...this.numbers()) : 0);

  addNumber(value: string): void {
    const num = Number(value);
    if (!isNaN(num)) {
      this.numbers.update(n => [...n, num]);
    }
  }
}
